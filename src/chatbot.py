"""Main chatbot service that combines MCP and LLM capabilities."""
from typing import List, Dict, Optional
from src.mcp_client import MCPClient
from src.openrouter_client import OpenRouterClient
from src.rag_service import RAGService
from src.mcp_tool_selector import MCPToolSelector
import json


class CustomerSupportChatbot:
    """Customer support chatbot with MCP integration."""
    
    def __init__(self):
        """Initialize the chatbot."""
        self.mcp_client = MCPClient()
        self.llm_client = OpenRouterClient()
        self.rag_service = RAGService()
        self.tool_selector = MCPToolSelector(self.llm_client)
        self.conversation_history: List[Dict[str, str]] = []
        self.customer_email: Optional[str] = None
        self.customer_pin: Optional[str] = None
        self.available_tools: List[Dict] = []
        self.system_prompt = """You are a helpful and knowledgeable AI assistant. You can answer questions on a wide variety of topics.

Your capabilities include:
1. Answering general knowledge questions
2. Helping with customer support inquiries (products, orders, technical support)
3. Providing information about XYZ company and its products
4. Assisting with any questions the user may have

You have access to:
- A knowledge base (RAG database) with general and company-specific information
- MCP (Model Context Protocol) tools that can retrieve real-time data from company systems
- Your own knowledge and reasoning abilities

When answering questions:
- Use the provided context from the knowledge base and MCP tools when available
- If you have relevant information from your training, you can use that as well
- Be helpful, accurate, and concise
- If you don't know something, say so honestly
- Always be friendly and professional

You can answer questions on ANY topic, not just company-related ones."""
    
    async def initialize(self):
        """Initialize the chatbot and check MCP connection."""
        # Try to list available tools to verify MCP connection
        try:
            tools = await self.mcp_client.list_tools()
            if "error" not in tools:
                self.available_tools = tools.get("tools", [])
                print(f"✓ MCP connection successful. Found {len(self.available_tools)} tools.")
            else:
                self.available_tools = []
                print(f"⚠ MCP connection issue: {tools.get('error', 'Unknown error')}")
        except Exception as e:
            self.available_tools = []
            print(f"⚠ Could not connect to MCP server: {e}")
        
        # Initialize RAG service (already done in __init__, but verify)
        if self.rag_service.collection:
            print(f"✓ RAG database initialized with {self.rag_service.collection.count()} documents.")
        else:
            print("⚠ RAG database not available - continuing without RAG functionality")
    
    def _build_messages(self, user_message: str, rag_context: str = "", mcp_context: str = "") -> List[Dict[str, str]]:
        """Build message list for LLM including system prompt, RAG context, MCP context, and history."""
        # Build system prompt with customer context if available
        system_prompt = self.system_prompt
        customer_info = self.get_customer_info()
        if customer_info:
            system_prompt += f"\n\nCurrent customer: {customer_info['email']}"
        
        # Add context sections if available
        if rag_context:
            system_prompt += f"\n\n[Relevant Knowledge from Database]:\n{rag_context}"
        
        if mcp_context:
            system_prompt += f"\n\n[MCP Tool Results]:\n{mcp_context}"
        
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
        
        NOTE: This method is kept for backward compatibility but now always returns False
        to allow answering any query. The system can now handle any question using
        RAG and general knowledge.
        
        Args:
            user_message: User's input message
            
        Returns:
            False (always allows the query through)
        """
        # Allow all queries - the system can now handle any question
        return False
    
    async def _should_use_mcp(self, user_message: str) -> tuple[bool, Optional[str], Optional[Dict]]:
        """Determine if MCP should be used and which tool/arguments using LLM-based selection.
        
        Returns:
            Tuple of (should_use, tool_name, arguments)
        """
        if not self.available_tools:
            return False, None, None
        
        # Use LLM-based tool selector
        customer_info = self.get_customer_info()
        tool_name, tool_args = await self.tool_selector.select_tool(
            user_query=user_message,
            available_tools=self.available_tools,
            customer_info=customer_info
        )
        
        if tool_name and tool_args:
            return True, tool_name, tool_args
        
        return False, None, None
    
    async def chat(self, user_message: str) -> str:
        """Process user message and generate response using RAG, MCP, and LLM.
        
        Args:
            user_message: User's input message
            
        Returns:
            Bot's response
        """
        if not user_message.strip():
            return "Please provide a message so I can help you."
        
        # Step 1: Retrieve relevant context from RAG database
        rag_context = ""
        try:
            rag_context = self.rag_service.get_relevant_context(user_message, max_results=3)
        except Exception as e:
            print(f"Warning: RAG retrieval failed: {e}")
            rag_context = ""
        
        # Step 2: Check if we should use MCP tools (using LLM-based selection)
        use_mcp, tool_name, tool_args = await self._should_use_mcp(user_message)
        
        mcp_context = ""
        if use_mcp and tool_name:
            try:
                mcp_result = await self.mcp_client.call_tool(tool_name, tool_args or {})
                if "error" not in mcp_result:
                    # Format MCP result nicely
                    if isinstance(mcp_result, dict):
                        mcp_context = json.dumps(mcp_result, indent=2)
                    else:
                        mcp_context = str(mcp_result)
                else:
                    mcp_context = f"[MCP Error: {mcp_result.get('error', 'Unknown error')}]"
            except Exception as e:
                mcp_context = f"[MCP Error: Could not retrieve data - {str(e)}]"
        
        # Step 3: Build messages with all context (RAG + MCP)
        messages = self._build_messages(
            user_message, 
            rag_context=rag_context,
            mcp_context=mcp_context
        )
        
        # Step 4: Generate response using LLM
        response = self.llm_client.chat_completion(messages, temperature=0.7)
        
        # Step 5: Update conversation history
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

