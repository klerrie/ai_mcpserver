"""Main chatbot service that combines MCP and LLM capabilities."""
from typing import List, Dict, Optional
from src.mcp_client import MCPClient
from src.openrouter_client import OpenRouterClient
import json


class CustomerSupportChatbot:
    """Customer support chatbot with MCP integration."""
    
    def __init__(self):
        """Initialize the chatbot."""
        self.mcp_client = MCPClient()
        self.llm_client = OpenRouterClient()
        self.conversation_history: List[Dict[str, str]] = []
        self.customer_email: Optional[str] = None
        self.customer_pin: Optional[str] = None
        self.system_prompt = """You are a helpful customer support assistant for XYZ, a company that sells computer products such as monitors, printers, and other computer accessories.

Your role is to:
1. Help customers with product inquiries
2. Assist with technical support questions
3. Provide information about products, pricing, and availability
4. Handle order-related questions
5. Be friendly, professional, and helpful

You have access to an MCP (Model Context Protocol) server that can provide real-time information about products, inventory, orders, and other company data. When you need specific information that might be in the company's systems, you can use MCP tools to retrieve it.

Always be concise, clear, and customer-focused in your responses."""
    
    async def initialize(self):
        """Initialize the chatbot and check MCP connection."""
        # Try to list available tools to verify MCP connection
        try:
            tools = await self.mcp_client.list_tools()
            if "error" not in tools:
                self.available_tools = tools.get("tools", [])
            else:
                self.available_tools = []
        except Exception:
            self.available_tools = []
    
    def _build_messages(self, user_message: str) -> List[Dict[str, str]]:
        """Build message list for LLM including system prompt and history."""
        # Build system prompt with customer context if available
        system_prompt = self.system_prompt
        customer_info = self.get_customer_info()
        if customer_info:
            system_prompt += f"\n\nCurrent customer: {customer_info['email']}"
        
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history
        messages.extend(self.conversation_history[-10:])  # Keep last 10 exchanges
        
        # Add current user message
        messages.append({"role": "user", "content": user_message})
        
        return messages
    
    def set_customer(self, email: str, pin: str):
        """Set the current customer credentials.
        
        Args:
            email: Customer email address
            pin: Customer PIN number
        """
        self.customer_email = email
        self.customer_pin = pin
    
    def get_customer_info(self) -> Optional[Dict[str, str]]:
        """Get current customer information.
        
        Returns:
            Dictionary with email and pin, or None if not set
        """
        if self.customer_email and self.customer_pin:
            return {"email": self.customer_email, "pin": self.customer_pin}
        return None
    
    def _is_out_of_scope(self, user_message: str) -> bool:
        """Check if the user message is out of scope.
        
        Args:
            user_message: User's input message
            
        Returns:
            True if the message is out of scope, False otherwise
        """
        message_lower = user_message.lower().strip()
        
        # Very short messages or empty
        if len(message_lower) < 3:
            return False  # Let these through, might be greetings
        
        # In-scope keywords - if any of these are present, it's in scope
        in_scope_keywords = [
            # Product related
            "product", "monitor", "printer", "price", "cost", "buy", "purchase", 
            "availability", "stock", "inventory", "specification", "spec", "feature",
            "computer", "accessory", "hardware", "equipment",
            # Order related
            "order", "shipping", "delivery", "track", "status", "purchase", "payment",
            "invoice", "receipt", "refund", "return", "cancel",
            # Support related
            "support", "help", "issue", "problem", "troubleshoot", "error", "broken",
            "warranty", "repair", "fix", "technical", "assistance", "question",
            # General customer service
            "account", "login", "password", "pin", "email", "contact", "customer service"
        ]
        
        # Check if message contains any in-scope keywords
        if any(keyword in message_lower for keyword in in_scope_keywords):
            return False  # In scope
        
        # Common greetings and polite phrases - these are in scope
        greetings = ["hello", "hi", "hey", "good morning", "good afternoon", "good evening", 
                     "thanks", "thank you", "please", "yes", "no", "ok", "okay"]
        if any(greeting in message_lower for greeting in greetings):
            return False  # Let greetings through
        
        # If none of the in-scope keywords are present, it's likely out of scope
        return True
    
    async def _should_use_mcp(self, user_message: str) -> tuple[bool, Optional[str], Optional[Dict]]:
        """Determine if MCP should be used and which tool/arguments.
        
        Returns:
            Tuple of (should_use, tool_name, arguments)
        """
        # Simple keyword-based detection (can be enhanced with LLM)
        message_lower = user_message.lower()
        
        # Build base arguments with customer info if available
        base_args = {"query": user_message}
        customer_info = self.get_customer_info()
        if customer_info:
            base_args["email"] = customer_info["email"]
            base_args["pin"] = customer_info["pin"]
        
        # Check for product inquiries
        if any(word in message_lower for word in ["product", "monitor", "printer", "price", "availability", "stock"]):
            return True, "get_product_info", base_args
        
        # Check for order inquiries
        if any(word in message_lower for word in ["order", "purchase", "buy", "shipping", "delivery"]):
            return True, "get_order_info", base_args
        
        # Check for support inquiries
        if any(word in message_lower for word in ["support", "help", "issue", "problem", "troubleshoot"]):
            return True, "get_support_info", base_args
        
        return False, None, None
    
    async def chat(self, user_message: str) -> str:
        """Process user message and generate response.
        
        Args:
            user_message: User's input message
            
        Returns:
            Bot's response
        """
        if not user_message.strip():
            return "Please provide a message so I can help you."
        
        # Check if the question is out of scope
        if self._is_out_of_scope(user_message):
            generic_response = """I'm here to help you with questions about XYZ's products and services. I can assist you with:

• Product information (monitors, printers, and computer accessories)
• Order inquiries and tracking
• Technical support and troubleshooting
• General questions about our products

If you have a question about any of these topics, please feel free to ask!"""
            
            # Still update conversation history for context
            self.conversation_history.append({"role": "user", "content": user_message})
            self.conversation_history.append({"role": "assistant", "content": generic_response})
            
            return generic_response
        
        # Check if we should use MCP
        use_mcp, tool_name, tool_args = await self._should_use_mcp(user_message)
        
        mcp_context = ""
        if use_mcp and tool_name:
            try:
                mcp_result = await self.mcp_client.call_tool(tool_name, tool_args or {})
                if "error" not in mcp_result:
                    mcp_context = f"\n\n[MCP Context: {json.dumps(mcp_result, indent=2)}]"
                else:
                    mcp_context = f"\n\n[Note: MCP tool returned an error: {mcp_result.get('error', 'Unknown error')}]"
            except Exception as e:
                mcp_context = f"\n\n[Note: Could not retrieve MCP data: {str(e)}]"
        
        # Build messages with MCP context if available
        messages = self._build_messages(user_message)
        if mcp_context:
            # Add MCP context to the last user message
            messages[-1]["content"] += mcp_context
        
        # Generate response
        response = self.llm_client.chat_completion(messages, temperature=0.7)
        
        # Update conversation history
        self.conversation_history.append({"role": "user", "content": user_message})
        self.conversation_history.append({"role": "assistant", "content": response})
        
        return response
    
    def reset_conversation(self):
        """Reset the conversation history."""
        self.conversation_history = []
    
    def reset_customer(self):
        """Reset customer credentials."""
        self.customer_email = None
        self.customer_pin = None
    
    async def close(self):
        """Clean up resources."""
        await self.mcp_client.close()

