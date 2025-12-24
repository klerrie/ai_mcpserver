"""Main application entry point with Gradio UI."""
import gradio as gr
import asyncio
import socket
import json
import os
from typing import Optional
from src.chatbot import CustomerSupportChatbot
from src.config import Config


# Global chatbot instance
chatbot: Optional[CustomerSupportChatbot] = None


def load_test_customers():
    """Load test customers from JSON file."""
    try:
        test_file = os.path.join(os.path.dirname(__file__), "test_customers.json")
        if os.path.exists(test_file):
            with open(test_file, 'r') as f:
                data = json.load(f)
                return data.get("customers", [])
    except Exception as e:
        print(f"Error loading test customers: {e}")
    return []


async def initialize_chatbot():
    """Initialize the chatbot."""
    global chatbot
    chatbot = CustomerSupportChatbot()
    await chatbot.initialize()


def chat_interface(message: str, history: list) -> tuple[str, list]:
    """Gradio chat interface function.
    
    Args:
        message: User's message
        history: Conversation history (list of [user, bot] pairs)
        
    Returns:
        Tuple of (empty string, updated history)
    """
    if chatbot is None:
        return "", history + [[message, "Chatbot is not initialized. Please refresh the page."]]
    
    # Run async chat function
    response = asyncio.run(chatbot.chat(message))
    
    # Update history
    history.append([message, response])
    
    return "", history


def create_ui():
    """Create and return Gradio interface."""
    # Validate configuration
    is_valid, error_msg = Config.validate()
    if not is_valid:
        with gr.Blocks(title="Configuration Error") as error_interface:
            gr.Markdown(
                f"""
                # ❌ Configuration Error
                
                **{error_msg}**
                
                Please set the required environment variables in your `.env` file:
                - `OPENROUTER_API_KEY`
                - `MCP_SERVER_URL`
                
                See `README_ENV_SETUP.md` for detailed instructions.
                """
            )
        return error_interface
    
    # Initialize chatbot
    try:
        asyncio.run(initialize_chatbot())
    except Exception as e:
        print(f"Error initializing chatbot: {e}")
        import traceback
        traceback.print_exc()
        # Continue anyway - the UI will show an error message if chatbot is None
    
    # Load test customers (for reference, but not used in UI)
    test_customers = load_test_customers()
    print(f"Loaded {len(test_customers)} test customers for reference")
    
    # Create chat interface
    with gr.Blocks(title="XYZ Customer Support Chatbot") as demo:
        gr.Markdown(
            """
            # 🛒 XYZ Customer Support Chatbot
            
            Welcome! I'm here to help you with:
            - Product inquiries (monitors, printers, etc.)
            - Technical support
            - Order information
            - General questions about our products
            """
        )
        
        # Customer Authentication Section - Required before chatting
        gr.Markdown("---")
        gr.Markdown("### 🔐 Customer Authentication (Required)")
        gr.Markdown("**Please enter your email and PIN to continue. You must authenticate before starting a conversation.**")
        
        with gr.Row():
            manual_email = gr.Textbox(
                label="Email",
                placeholder="Enter your email address",
                interactive=True,
                scale=2
            )
            manual_pin = gr.Textbox(
                label="PIN",
                placeholder="Enter your PIN",
                type="password",
                interactive=True,
                scale=1,
                info="PIN will be hidden while typing"
            )
        with gr.Row():
            set_customer_btn = gr.Button("Authenticate", variant="primary", scale=1)
            logout_btn = gr.Button("Logout", variant="secondary", scale=1, visible=False)
        
        customer_status = gr.Markdown("**Status:** ⚠️ Authentication required - Please enter your email and PIN above")
        
        gr.Markdown("---")
        
        # Chat Interface - Initially disabled
        chatbot_ui = gr.Chatbot(
            label="Conversation",
            height=500,
            show_label=True,
            container=True,
            value=[]  # Initialize with empty list
        )
        
        with gr.Row():
            msg_input = gr.Textbox(
                label="Your Message",
                placeholder="Please authenticate first to start chatting...",
                scale=4,
                show_label=False,
                interactive=False
            )
            submit_btn = gr.Button("Send", variant="primary", scale=1, interactive=False)
        
        with gr.Row():
            clear_btn = gr.Button("Clear Conversation", variant="secondary", interactive=False)
        
        def set_customer_manual(email, pin):
            """Set customer from manual entry and enable chat interface."""
            if chatbot is None:
                return (
                    "**Status:** ⚠️ Chatbot not initialized",
                    gr.update(interactive=False, placeholder="Chatbot not initialized..."),
                    gr.update(interactive=False),
                    gr.update(interactive=False),
                    gr.update(visible=False)
                )
            
            if not email or not pin:
                return (
                    "**Status:** ⚠️ Please enter both email and PIN",
                    gr.update(interactive=False, placeholder="Please authenticate first to start chatting..."),
                    gr.update(interactive=False),
                    gr.update(interactive=False),
                    gr.update(visible=False)
                )
            
            # Set customer credentials
            chatbot.set_customer(email.strip(), pin.strip())
            
            # Enable chat interface - return exactly 5 values matching the 5 outputs
            status_msg = f"**Status:** ✅ Authenticated as {email.strip()}"
            msg_input_update = gr.update(interactive=True, placeholder="Type your message here...")
            submit_btn_update = gr.update(interactive=True)
            clear_btn_update = gr.update(interactive=True)
            logout_btn_update = gr.update(visible=True)
            
            return (
                status_msg,
                msg_input_update,
                submit_btn_update,
                clear_btn_update,
                logout_btn_update
            )
        
        def logout_customer(history):
            """Logout customer and disable chat interface."""
            if chatbot:
                chatbot.reset_customer()
                chatbot.reset_conversation()
            return (
                "**Status:** ⚠️ Authentication required - Please enter your email and PIN above",
                gr.update(interactive=False, placeholder="Please authenticate first to start chatting..."),
                gr.update(interactive=False),
                gr.update(interactive=False),
                gr.update(visible=False),
                "",  # Clear email
                "",  # Clear PIN
                []   # Clear conversation history
            )
        
        def user_message(user_msg, history):
            """Add user message to history."""
            if history is None:
                history = []
            # Ensure history is a list of lists (tuples are also acceptable)
            if not isinstance(history, list):
                history = []
            # Ensure each item in history is a list/tuple with 2 elements
            cleaned_history = []
            for item in history:
                if isinstance(item, (list, tuple)) and len(item) >= 2:
                    cleaned_history.append([str(item[0]) if item[0] is not None else "", 
                                           str(item[1]) if item[1] is not None else ""])
            # Add new user message
            cleaned_history.append([str(user_msg) if user_msg else "", None])
            return "", cleaned_history
        
        def bot_response(history):
            """Generate bot response from history."""
            # Validate and clean history format
            if history is None or not isinstance(history, list):
                return []
            
            if len(history) == 0:
                return []
            
            # Ensure history is in correct format: list of [user_msg, bot_msg] pairs
            cleaned_history = []
            for item in history:
                if isinstance(item, (list, tuple)) and len(item) >= 2:
                    user_part = str(item[0]) if item[0] is not None else ""
                    bot_part = item[1]  # This might be None, we'll set it below
                    cleaned_history.append([user_part, bot_part])
                else:
                    # Skip invalid entries
                    continue
            
            if len(cleaned_history) == 0:
                return []
            
            # Get the last message (should have None as bot response)
            last_msg = cleaned_history[-1]
            if len(last_msg) < 2 or last_msg[1] is not None:
                # If bot response already exists, return as is
                return cleaned_history
            
            user_msg = last_msg[0] if last_msg[0] else ""
            
            if chatbot is None:
                cleaned_history[-1][1] = "Chatbot is not initialized."
                return cleaned_history
            
            # Check if customer is authenticated
            customer_info = chatbot.get_customer_info()
            if not customer_info:
                cleaned_history[-1][1] = "⚠️ Please authenticate first by entering your email and PIN above before asking questions."
                return cleaned_history
            
            # Process the message
            if user_msg and user_msg.strip():
                try:
                    response = asyncio.run(chatbot.chat(user_msg))
                    cleaned_history[-1][1] = str(response) if response else "I'm sorry, I didn't get a response."
                except Exception as e:
                    cleaned_history[-1][1] = f"Error: {str(e)}"
            else:
                cleaned_history[-1][1] = "Please provide a message so I can help you."
            
            return cleaned_history
        
        def clear_conversation():
            if chatbot:
                chatbot.reset_conversation()
            return []
        
        # Customer authentication handlers
        set_customer_btn.click(
            set_customer_manual,
            inputs=[manual_email, manual_pin],
            outputs=[
                customer_status,
                msg_input,
                submit_btn,
                clear_btn,
                logout_btn
            ]
        )
        
        logout_btn.click(
            logout_customer,
            inputs=[chatbot_ui],
            outputs=[
                customer_status,
                msg_input,
                submit_btn,
                clear_btn,
                logout_btn,
                manual_email,
                manual_pin,
                chatbot_ui
            ]
        )
        
        # Chat handlers
        msg_input.submit(user_message, [msg_input, chatbot_ui], [msg_input, chatbot_ui], queue=False).then(
            bot_response, chatbot_ui, chatbot_ui
        )
        submit_btn.click(user_message, [msg_input, chatbot_ui], [msg_input, chatbot_ui], queue=False).then(
            bot_response, chatbot_ui, chatbot_ui
        )
        clear_btn.click(clear_conversation, None, chatbot_ui, queue=False)
    
    return demo


def find_available_port(start_port: int = 7860, max_attempts: int = 10) -> int:
    """Find an available port starting from start_port.
    
    Args:
        start_port: The port to start checking from
        max_attempts: Maximum number of ports to check
        
    Returns:
        An available port number
        
    Raises:
        OSError: If no available port is found
    """
    for port in range(start_port, start_port + max_attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(('0.0.0.0', port))
                return port
            except OSError:
                continue
    raise OSError(f"Could not find an available port in range {start_port}-{start_port + max_attempts - 1}")


if __name__ == "__main__":
    try:
        demo = create_ui()
        port = find_available_port(7860)
        print(f"Starting server on port {port}")
        print(f"Opening browser at http://localhost:{port}")
        demo.launch(
            server_name="0.0.0.0", 
            server_port=port, 
            share=False, 
            theme=gr.themes.Soft(),
            inbrowser=True
        )
    except Exception as e:
        print(f"Error starting application: {e}")
        import traceback
        traceback.print_exc()
