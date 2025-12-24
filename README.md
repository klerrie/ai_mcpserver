# XYZ Customer Support Chatbot

A professional customer support chatbot prototype for XYZ company, built with Python, Gradio, and integrated with MCP (Model Context Protocol) server and OpenRouter (OpenAI) API.

## Features

- 🤖 **Intelligent Chatbot**: Powered by OpenAI models via OpenRouter
- 🔌 **MCP Integration**: Seamless connection to MCP server for real-time data access
- 💬 **Interactive UI**: Clean and modern Gradio-based user interface
- ☁️ **Cloud Ready**: Deployable to HuggingFace Spaces
- 🏗️ **Clean Architecture**: Well-structured, maintainable codebase

## Project Structure

```
ai_mcpserver/
├── src/
│   ├── __init__.py
│   ├── config.py          # Configuration management
│   ├── mcp_client.py      # MCP server client
│   ├── openrouter_client.py  # OpenRouter/OpenAI client
│   └── chatbot.py         # Main chatbot logic
├── app.py                 # Gradio UI and main entry point
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── .gitignore           # Git ignore rules
└── README.md            # This file
```

## Setup Instructions

### Local Development

1. **Clone the repository** (if applicable) or navigate to the project directory:
   ```bash
   cd ai_mcpserver
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Create `.env` file**:
   Create a `.env` file in the root directory with the following content:
   ```
   OPENROUTER_API_KEY=your_openrouter_api_key_here
   MCP_SERVER_URL=https://vipxxxxxxxxxxxx.com/mcp
   OPENROUTER_MODEL=openai/gpt-4-turbo-preview
   ```
   
   See `README_ENV_SETUP.md` for detailed instructions on obtaining these values.

5. **Run the application**:
   ```bash
   python app.py
   ```

6. **Access the UI**: Open your browser and navigate to `http://localhost:7860`

### HuggingFace Spaces Deployment

1. **Create a new Space** on HuggingFace:
   - Go to https://huggingface.co/spaces
   - Click "Create new Space"
   - Select "Gradio" as the SDK
   - Choose a name and visibility

2. **Upload your code**:
   - Clone your HuggingFace Space repository
   - Copy all project files to the repository
   - Commit and push

3. **Set Environment Variables**:
   - Go to your Space settings
   - Navigate to "Variables and secrets"
   - Add the following secrets:
     - `OPENROUTER_API_KEY`: Your OpenRouter API key
     - `MCP_SERVER_URL`: Your MCP server URL
     - `OPENROUTER_MODEL`: (Optional) Model name, defaults to `openai/gpt-4-turbo-preview`

4. **Deploy**: HuggingFace will automatically build and deploy your Space

## Configuration

### Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `OPENROUTER_API_KEY` | Your OpenRouter API key | Yes | - |
| `MCP_SERVER_URL` | MCP server endpoint URL | Yes | - |
| `OPENROUTER_MODEL` | Model to use via OpenRouter | No | `openai/gpt-4-turbo-preview` |

### MCP Server Integration

The chatbot automatically detects when to use MCP tools based on user queries:
- **Product inquiries**: Uses `get_product_info` tool
- **Order inquiries**: Uses `get_order_info` tool
- **Support inquiries**: Uses `get_support_info` tool

The MCP client uses Streamable HTTP protocol and follows the JSON-RPC 2.0 format.

## Usage

1. Start the application (see Setup Instructions)
2. Type your message in the input box
3. Click "Send" or press Enter
4. The chatbot will respond using LLM and MCP tools when appropriate
5. Use "Clear Conversation" to reset the chat history

## Known Issues and Limitations

### Current Issues

1. **MCP Tool Detection**: The current implementation uses simple keyword-based detection to determine when to call MCP tools. This may not always accurately identify when MCP data is needed. 
   - **Workaround**: The system will still function without MCP, but may miss opportunities to fetch real-time data.
   - **Future Improvement**: Implement LLM-based tool selection for more intelligent MCP usage.

2. **MCP Tool Names**: The code assumes specific tool names (`get_product_info`, `get_order_info`, `get_support_info`). If your MCP server uses different tool names, you'll need to update the `_should_use_mcp` method in `src/chatbot.py`.
   - **Workaround**: Check your MCP server's available tools using the `list_tools` method and update the tool names accordingly.

3. **Error Handling**: MCP connection errors are handled gracefully, but error messages may not always be user-friendly.
   - **Workaround**: Errors are logged in the response, and the chatbot continues to function using LLM-only mode.

4. **Conversation History**: The conversation history is stored in memory and will be lost on server restart.
   - **Workaround**: Use "Clear Conversation" button to reset if needed.
   - **Future Improvement**: Implement persistent storage for conversation history.

5. **Async/Sync Mixing**: The Gradio interface requires synchronous functions, so we use `asyncio.run()` which may cause issues in some deployment scenarios.
   - **Workaround**: This works for most cases, but if you encounter issues, consider using a fully async Gradio setup.

6. **MCP Server Compatibility**: The MCP client assumes the server follows the Streamable HTTP protocol with JSON-RPC 2.0 format. If your MCP server uses a different protocol, you'll need to modify `src/mcp_client.py`.
   - **Workaround**: Check your MCP server documentation and adjust the request format accordingly.

### Testing Recommendations

- Test MCP connectivity before deployment
- Verify OpenRouter API key has sufficient credits
- Test with various query types (product, order, support)
- Monitor error logs in production

## Development

### Code Structure

- **`src/config.py`**: Centralized configuration management
- **`src/mcp_client.py`**: Handles all MCP server communication
- **`src/openrouter_client.py`**: Manages LLM API calls
- **`src/chatbot.py`**: Core chatbot logic that orchestrates MCP and LLM
- **`app.py`**: Gradio UI and application entry point

### Extending the Chatbot

To add new MCP tools:
1. Update `_should_use_mcp` method in `src/chatbot.py` to detect when to use the new tool
2. Add the tool call in the `chat` method
3. Update the system prompt if needed

## License

This is a prototype project for demonstration purposes.

## Support

For issues or questions:
1. Check the "Known Issues" section above
2. Verify your environment variables are set correctly
3. Check MCP server connectivity
4. Review error messages in the application logs

