# Testing Guide

This guide will help you test the Customer Support Chatbot application with the provided test customer data.

## Prerequisites

1. Make sure your `.env` file is configured with:
   - `OPENROUTER_API_KEY`
   - `MCP_SERVER_URL`

2. Verify setup:
   ```bash
   python verify_setup.py
   ```

## Starting the Application

1. **Start the server:**
   ```bash
   python app.py
   ```

2. The application will:
   - Automatically open in your browser
   - Display the port number in the console (default: 7860)
   - Show the chatbot interface

## Testing Steps

### Step 1: Select a Test Customer

**Look for the "🔐 Customer Selection (Required)" section at the top of the page** (it's in an expandable accordion that should be open by default).

1. **Using the dropdown:**
   - In the Customer Selection section, find the "Select Test Customer" dropdown
   - Choose any test customer (e.g., "donaldgarcia@example.net (PIN: 7912)")
   - The status will automatically update to show the selected customer

2. **OR manually enter credentials:**
   - Scroll down in the Customer Selection section
   - Enter email: `donaldgarcia@example.net`
   - Enter PIN: `7912`
   - Click "Set Customer" button
   - Verify the status shows "Customer set - [email]"

**Note:** If you don't see the Customer Selection section:
- Make sure you've restarted the app after the latest changes
- Try refreshing your browser (Ctrl+F5 or Cmd+Shift+R)
- Check the console output when starting the app - it should show "Loaded X test customers"
- The section should appear right below the welcome message

### Step 2: Test Product Inquiries

Try asking questions about products:

- "What monitors do you have available?"
- "Show me printer prices"
- "What products are in stock?"
- "Tell me about your computer accessories"

**Expected behavior:**
- The chatbot should call the `get_product_info` MCP tool
- Customer email and PIN should be included in the request
- You should receive product information from the MCP server

### Step 3: Test Order Inquiries

Try asking about orders:

- "What are my recent orders?"
- "Show me my order history"
- "When will my order be delivered?"
- "What did I purchase last month?"

**Expected behavior:**
- The chatbot should call the `get_order_info` MCP tool
- Customer email and PIN should be included in the request
- You should receive order information specific to the selected customer

### Step 4: Test Support Inquiries

Try asking for support:

- "I need help with my monitor"
- "I'm having a problem with my order"
- "Can you help me troubleshoot?"
- "I need technical support"

**Expected behavior:**
- The chatbot should call the `get_support_info` MCP tool
- Customer email and PIN should be included in the request
- You should receive support information

### Step 5: Test Without Customer

1. Select "None (No customer selected)" from the dropdown
2. Ask a general question: "What products do you sell?"
3. Verify the chatbot still responds (but without customer-specific data)

### Step 6: Switch Between Customers

1. Select one customer (e.g., donaldgarcia@example.net)
2. Ask about orders
3. Switch to another customer (e.g., michellejames@example.com)
4. Ask about orders again
5. Verify you get different results for different customers

## Test Customers Available

| Email | PIN |
|-------|-----|
| donaldgarcia@example.net | 7912 |
| michellejames@example.com | 1520 |
| laurahenderson@example.org | 1488 |
| spenceamanda@example.org | 2535 |
| glee@example.net | 4582 |
| williamsthomas@example.net | 4811 |
| justin78@example.net | 9279 |
| jason31@example.com | 1434 |
| samuel81@example.com | 4257 |
| williamleon@example.net | 9928 |

## Verifying MCP Integration

To verify that customer credentials are being sent to the MCP server:

1. Check the browser's developer console (F12) for network requests
2. Look for requests to your MCP server URL
3. Verify the request payload includes:
   - `email`: Customer email address
   - `pin`: Customer PIN number
   - `query`: Your question

## Troubleshooting

### Chatbot not responding
- Check that a customer is selected
- Verify the MCP server is accessible
- Check the console for error messages

### Customer not being set
- Make sure you click "Set Customer" after manual entry
- Verify the status message updates
- Try selecting from the dropdown instead

### MCP errors
- Verify your MCP_SERVER_URL in `.env` is correct
- Check that the MCP server is running and accessible
- Review error messages in the chatbot responses

## Quick Test Checklist

- [ ] Application starts without errors
- [ ] Browser opens automatically
- [ ] Can select a test customer from dropdown
- [ ] Can manually enter customer credentials
- [ ] Customer status updates correctly
- [ ] Product inquiries work
- [ ] Order inquiries work
- [ ] Support inquiries work
- [ ] Can switch between customers
- [ ] Can clear conversation
- [ ] Works without customer selected

## Example Test Conversation

```
1. Select customer: donaldgarcia@example.net (PIN: 7912)
2. Ask: "What are my recent orders?"
3. Verify: Response includes order information
4. Ask: "What monitors do you have?"
5. Verify: Response includes product information
6. Switch to: michellejames@example.com (PIN: 1520)
7. Ask: "Show me my orders"
8. Verify: Different orders shown (if MCP server returns customer-specific data)
```

