import os
import streamlit as st
from dotenv import load_dotenv
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
import json

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

st.set_page_config(page_title="AI Support Ticket Agent", page_icon="🎫", layout="wide")
st.title("🎫 AI Agent for Customer Support Ticket Triage & Resolution")
st.markdown("Inspired by Zendesk AI • Intercom Fin • Salesforce Einstein")
st.markdown("---")

# ====================== SAMPLE KNOWLEDGE BASE ======================
KNOWLEDGE_BASE = {
    "password reset": "To reset your password, go to the login page and click 'Forgot Password'. Enter your email and follow the link sent to you. The link expires in 24 hours.",
    "order status": "You can track your order by logging into your account and going to 'My Orders'. You will see real-time shipping updates there.",
    "refund policy": "We offer a 30-day refund policy on all products. Items must be unused and in original packaging. Contact support with your order ID to start a refund.",
    "shipping time": "Standard shipping takes 5-7 business days. Express shipping takes 2-3 business days. International orders may take 10-15 days.",
    "account locked": "If your account is locked due to multiple failed login attempts, wait 30 minutes or contact support to unlock it immediately.",
    "cancel order": "Orders can be cancelled within 1 hour of placement if they have not yet been shipped. Go to My Orders and click Cancel, or contact support."
}

SAMPLE_ORDERS = {
    "ORD12345": {"status": "Shipped", "tracking": "TRK987654", "eta": "2 days"},
    "ORD67890": {"status": "Processing", "tracking": None, "eta": "5 days"},
    "ORD11111": {"status": "Delivered", "tracking": "TRK111111", "eta": "Delivered on 2024-12-10"},
}

# ====================== TOOLS ======================
@tool
def search_knowledge_base(query: str) -> str:
    """Search the company knowledge base / FAQ for relevant information. Use this for policy questions, how-to guides, and common issues."""
    query_lower = query.lower()
    results = []
    for key, value in KNOWLEDGE_BASE.items():
        if any(word in query_lower for word in key.split()) or any(word in key for word in query_lower.split()):
            results.append(f"**{key.title()}**: {value}")
    if results:
        return "\n\n".join(results)
    return "No relevant article found in the knowledge base."

@tool
def lookup_order(order_id: str) -> str:
    """Look up the status of a customer order using the order ID (e.g. ORD12345)."""
    order_id = order_id.upper().strip()
    if order_id in SAMPLE_ORDERS:
        order = SAMPLE_ORDERS[order_id]
        return f"Order {order_id}: Status = {order['status']}, Tracking = {order.get('tracking') or 'N/A'}, ETA = {order['eta']}"
    return f"Order {order_id} not found in the system."

tools = [search_knowledge_base, lookup_order]

# ====================== AGENT ======================
def run_agent(ticket_text: str) -> Dict[str, Any]:
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1, api_key=OPENAI_API_KEY)
    llm_with_tools = llm.bind_tools(tools)

    system_prompt = """You are an expert Customer Support AI Agent. Your job is to triage and help resolve support tickets.

For every ticket you must:
1. Classify the INTENT (examples: Order Status, Refund Request, Password Reset, Technical Issue, Account Access, Product Inquiry, Complaint, Shipping, Other)
2. Assign PRIORITY: Low, Medium, High, or Urgent
3. Use tools if needed (search_knowledge_base or lookup_order)
4. Decide the ACTION: Auto-Resolve, Suggest-Reply, or Escalate
5. Write a clear, professional RESPONSE for the customer

Rules:
- Use search_knowledge_base for policy / how-to questions
- Use lookup_order when the customer mentions an order ID
- Auto-Resolve only if the answer is complete and simple
- Escalate if the issue is complex, sensitive, or needs human judgment
- Always be polite and professional

Return your final answer in this exact JSON format:
{
  "intent": "...",
  "priority": "...",
  "action": "Auto-Resolve" or "Suggest-Reply" or "Escalate",
  "tools_used": ["list of tools you called"],
  "response": "the message to send to the customer"
}
"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"New support ticket:\n\n{ticket_text}")
    ]

    # Simple tool-calling loop
    tools_used = []
    for _ in range(5):
        response = llm_with_tools.invoke(messages)
        messages.append(response)

        if not response.tool_calls:
            break

        for tool_call in response.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]
            tools_used.append(tool_name)

            if tool_name == "search_knowledge_base":
                result = search_knowledge_base.invoke(tool_args)
            elif tool_name == "lookup_order":
                result = lookup_order.invoke(tool_args)
            else:
                result = "Tool not found"

            from langchain_core.messages import ToolMessage
            messages.append(ToolMessage(content=str(result), tool_call_id=tool_call["id"]))

    # Final response
    final_text = response.content

    # Try to parse JSON
    try:
        # Extract JSON if wrapped in markdown
        if "```json" in final_text:
            final_text = final_text.split("```json")[1].split("```")[0].strip()
        elif "```" in final_text:
            final_text = final_text.split("```")[1].split("```")[0].strip()
        result = json.loads(final_text)
        result["tools_used"] = list(set(tools_used + result.get("tools_used", [])))
        return result
    except Exception:
        return {
            "intent": "Other",
            "priority": "Medium",
            "action": "Suggest-Reply",
            "tools_used": tools_used,
            "response": final_text
        }

# ====================== UI ======================
with st.sidebar:
    st.header("📝 Submit a Ticket")
    customer_name = st.text_input("Customer Name", value="John Doe")
    customer_email = st.text_input("Email", value="john@example.com")
    subject = st.text_input("Subject", value="Where is my order?")
    message = st.text_area("Message", value="Hi, I ordered last week. My order ID is ORD12345. Can you tell me the status?", height=150)
    
    if st.button("🚀 Process Ticket", type="primary"):
        ticket_text = f"From: {customer_name} <{customer_email}>\nSubject: {subject}\n\n{message}"
        st.session_state.current_ticket = ticket_text
        st.session_state.result = None

    st.markdown("---")
    st.markdown("**Sample Order IDs for testing:**")
    st.code("ORD12345, ORD67890, ORD11111")

if "current_ticket" in st.session_state and st.session_state.current_ticket:
    st.subheader("📥 Incoming Ticket")
    st.info(st.session_state.current_ticket)

    if st.session_state.get("result") is None:
        with st.spinner("AI Agent is analyzing the ticket..."):
            try:
                result = run_agent(st.session_state.current_ticket)
                st.session_state.result = result
            except Exception as e:
                st.error(f"Error: {e}")
                st.stop()

    result = st.session_state.result

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Intent", result.get("intent", "N/A"))
    with col2:
        priority = result.get("priority", "N/A")
        color = {"Urgent": "🔴", "High": "🟠", "Medium": "🟡", "Low": "🟢"}.get(priority, "⚪")
        st.metric("Priority", f"{color} {priority}")
    with col3:
        st.metric("Action", result.get("action", "N/A"))

    st.subheader("🛠️ Tools Used")
    tools_used = result.get("tools_used", [])
    if tools_used:
        st.write(", ".join(tools_used))
    else:
        st.write("No tools were called")

    st.subheader("💬 Agent Response")
    st.success(result.get("response", "No response generated"))

    action = result.get("action", "")
    if action == "Auto-Resolve":
        st.balloons()
        st.info("✅ This ticket can be auto-resolved. No human intervention needed.")
    elif action == "Escalate":
        st.warning("⚠️ This ticket has been escalated to a human agent.")
    else:
        st.info("📝 Suggested reply is ready for human review.")

st.markdown("---")
st.caption("AI Agent for Customer Support | Inspired by Zendesk AI, Intercom Fin, Salesforce Einstein")
