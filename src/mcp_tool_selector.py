"""LLM-based MCP tool selection service."""
from typing import List, Dict, Optional, Tuple
from src.openrouter_client import OpenRouterClient
import json


class MCPToolSelector:
    """Uses LLM to intelligently select MCP tools based on user queries."""
    
    def __init__(self, llm_client: OpenRouterClient):
        """Initialize tool selector.
        
        Args:
            llm_client: OpenRouter client for LLM calls
        """
        self.llm_client = llm_client
    
    async def select_tool(
        self, 
        user_query: str, 
        available_tools: List[Dict],
        customer_info: Optional[Dict] = None
    ) -> Tuple[Optional[str], Optional[Dict]]:
        """Select the best MCP tool for a user query using LLM.
        
        Args:
            user_query: User's query
            available_tools: List of available MCP tools with their descriptions
            customer_info: Optional customer information (email, pin)
            
        Returns:
            Tuple of (tool_name, tool_arguments) or (None, None) if no tool needed
        """
        if not available_tools:
            return None, None
        
        # Build tool descriptions for LLM
        tool_descriptions = []
        for tool in available_tools:
            name = tool.get('name', '')
            description = tool.get('description', 'No description available')
            input_schema = tool.get('inputSchema', {})
            tool_descriptions.append(f"- {name}: {description}")
        
        tools_text = "\n".join(tool_descriptions)
        
        # Build prompt for tool selection
        system_prompt = """You are a tool selection assistant. Your job is to determine if a user query requires calling an MCP (Model Context Protocol) tool, and if so, which tool and with what arguments.

Available MCP Tools:
{tools}

Instructions:
1. Analyze the user query carefully
2. Determine if any MCP tool can help answer the query
3. If yes, select the most appropriate tool and provide its arguments
4. If no tool is needed, respond with "NONE"
5. Always include the user's query in the arguments if the tool accepts a "query" parameter
6. Include customer email and PIN if provided and the tool accepts them

Respond ONLY with a JSON object in this format:
{{
    "use_tool": true/false,
    "tool_name": "tool_name_here" or null,
    "arguments": {{"arg1": "value1", "arg2": "value2"}} or null
}}"""

        user_prompt = f"""User Query: {user_query}

{customer_info and f"Customer Email: {customer_info.get('email', 'N/A')}\nCustomer PIN: {customer_info.get('pin', 'N/A')}" or ""}

Which tool should be called, if any? Provide your response as JSON only."""

        messages = [
            {"role": "system", "content": system_prompt.format(tools=tools_text)},
            {"role": "user", "content": user_prompt}
        ]
        
        try:
            response = self.llm_client.chat_completion(
                messages=messages,
                temperature=0.3,  # Lower temperature for more consistent tool selection
                max_tokens=200
            )
            
            # Parse JSON response
            response = response.strip()
            # Remove markdown code blocks if present
            if response.startswith("```"):
                response = response.split("```")[1]
                if response.startswith("json"):
                    response = response[4:]
            response = response.strip()
            
            result = json.loads(response)
            
            if result.get("use_tool") and result.get("tool_name"):
                tool_name = result["tool_name"]
                arguments = result.get("arguments", {})
                
                # Ensure query is in arguments
                if "query" not in arguments:
                    arguments["query"] = user_query
                
                # Add customer info if available
                if customer_info:
                    if "email" not in arguments:
                        arguments["email"] = customer_info.get("email", "")
                    if "pin" not in arguments:
                        arguments["pin"] = customer_info.get("pin", "")
                
                return tool_name, arguments
            
            return None, None
            
        except json.JSONDecodeError as e:
            print(f"Error parsing tool selection JSON: {e}")
            print(f"Response was: {response}")
            return None, None
        except Exception as e:
            print(f"Error in tool selection: {e}")
            return None, None

