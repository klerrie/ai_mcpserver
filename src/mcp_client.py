"""MCP (Model Context Protocol) client for Streamable HTTP communication."""
import httpx
from typing import Dict, Any, Optional
import json
from src.config import Config


class MCPClient:
    """Client for communicating with MCP server via Streamable HTTP."""
    
    def __init__(self, base_url: str = None):
        """Initialize MCP client.
        
        Args:
            base_url: MCP server URL. If None, uses Config.MCP_SERVER_URL
        """
        self.base_url = base_url or Config.MCP_SERVER_URL.rstrip('/')
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call an MCP tool.
        
        Args:
            tool_name: Name of the tool to call
            arguments: Arguments for the tool
            
        Returns:
            Tool response as dictionary
        """
        try:
            # MCP Streamable HTTP format
            payload = {
                "jsonrpc": "2.0",
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments
                },
                "id": 1
            }
            
            response = await self.client.post(
                f"{self.base_url}/tools/call",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            result = response.json()
            
            # Handle MCP response format
            if "result" in result:
                return result["result"]
            elif "error" in result:
                return {"error": result["error"]}
            return result
            
        except httpx.HTTPError as e:
            return {"error": f"HTTP error: {str(e)}"}
        except Exception as e:
            return {"error": f"Error calling MCP tool: {str(e)}"}
    
    async def list_tools(self) -> Dict[str, Any]:
        """List available MCP tools.
        
        Returns:
            Dictionary containing available tools
        """
        try:
            payload = {
                "jsonrpc": "2.0",
                "method": "tools/list",
                "params": {},
                "id": 1
            }
            
            response = await self.client.post(
                f"{self.base_url}/tools/list",
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            result = response.json()
            
            if "result" in result:
                return result["result"]
            return result
            
        except httpx.HTTPError as e:
            return {"error": f"HTTP error: {str(e)}"}
        except Exception as e:
            return {"error": f"Error listing MCP tools: {str(e)}"}
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

