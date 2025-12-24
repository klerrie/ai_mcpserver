"""Configuration management for the chatbot application."""
import os
from dotenv import load_dotenv
from typing import Optional

# Load environment variables
load_dotenv()


class Config:
    """Application configuration."""
    
    # OpenRouter Configuration
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_MODEL: str = os.getenv("OPENROUTER_MODEL", "openai/gpt-4-turbo-preview")
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    
    # MCP Server Configuration
    MCP_SERVER_URL: str = os.getenv("MCP_SERVER_URL", "")
    
    @classmethod
    def validate(cls) -> tuple[bool, Optional[str]]:
        """Validate that required configuration is present."""
        if not cls.OPENROUTER_API_KEY:
            return False, "OPENROUTER_API_KEY is not set in environment variables"
        if not cls.MCP_SERVER_URL:
            return False, "MCP_SERVER_URL is not set in environment variables"
        return True, None

