"""Script to verify the setup and configuration."""
import os
import sys
from dotenv import load_dotenv
from src.config import Config

# Fix encoding for Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

def verify_setup():
    """Verify that the setup is correct."""
    print("Verifying setup...\n")
    
    # Load environment variables
    load_dotenv()
    
    # Check configuration
    is_valid, error_msg = Config.validate()
    
    if not is_valid:
        print(f"[X] Configuration Error: {error_msg}\n")
        print("Please create a .env file with the required variables.")
        print("See README_ENV_SETUP.md for instructions.\n")
        return False
    
    print("[OK] Configuration is valid")
    print(f"   - OpenRouter API Key: {'*' * 20}...{Config.OPENROUTER_API_KEY[-4:]}")
    print(f"   - MCP Server URL: {Config.MCP_SERVER_URL}")
    print(f"   - Model: {Config.OPENROUTER_MODEL}\n")
    
    # Check Python version
    python_version = sys.version_info
    if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 9):
        print(f"[!] Warning: Python 3.9+ recommended. Current: {python_version.major}.{python_version.minor}")
    else:
        print(f"[OK] Python version: {python_version.major}.{python_version.minor}.{python_version.micro}")
    
    # Check if required packages are installed
    print("\nChecking dependencies...")
    # Map package names to their import names
    required_packages = {
        'fastapi': 'fastapi',
        'gradio': 'gradio',
        'openai': 'openai',
        'httpx': 'httpx',
        'python-dotenv': 'dotenv',
        'pydantic': 'pydantic'
    }
    
    missing_packages = []
    for package_name, import_name in required_packages.items():
        try:
            __import__(import_name)
            print(f"   [OK] {package_name}")
        except ImportError:
            print(f"   [X] {package_name} (not installed)")
            missing_packages.append(package_name)
    
    if missing_packages:
        print(f"\n[X] Missing packages: {', '.join(missing_packages)}")
        print("Run: pip install -r requirements.txt\n")
        return False
    
    print("\n[OK] All dependencies are installed")
    print("\nSetup verification complete! You can now run: python app.py\n")
    return True

if __name__ == "__main__":
    success = verify_setup()
    sys.exit(0 if success else 1)

