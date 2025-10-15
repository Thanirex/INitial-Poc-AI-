"""Streamlit UI for AI Companion demo."""
import streamlit as st
import asyncio
from datetime import datetime
import config
from models import SessionState
from graph import CompanionGraph
from session_manager import SessionManager


# Page configuration
st.set_page_config(
    page_title="AI Companion",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for accessibility with high contrast readable colors
st.markdown("""
<style>
    /* Main app background */
    .main {
        background-color: #ffffff;
    }

    /* Larger text for readability */
    .stTextInput input {
        font-size: 20px !important;
        padding: 15px !important;
        border: 2px solid #4a5568 !important;
        background-color: #ffffff !important;
        color: #1a202c !important;
    }

    .stButton button {
        font-size: 20px !important;
        padding: 15px 30px !important;
        height: auto !important;
        background-color: #2563eb !important;
        color: #ffffff !important;
        border: none !important;
        font-weight: 600 !important;
    }

    .stButton button:hover {
        background-color: #1d4ed8 !important;
    }

    /* Chat message styling with better contrast */
    .chat-message {
        font-size: 20px;
        line-height: 1.8;
        padding: 18px;
        margin: 12px 0;
        border-radius: 12px;
        border: 2px solid;
        color: #1a202c;
        font-weight: 500;
    }

    .user-message {
        background-color: #dbeafe;
        border-color: #3b82f6;
        margin-left: 15%;
        color: #1e40af;
    }

    .assistant-message {
        background-color: #f3f4f6;
        border-color: #6b7280;
        margin-right: 15%;
        color: #1f2937;
    }

    /* Disclaimer styling with better visibility */
    .disclaimer {
        background-color: #fef3c7;
        border: 3px solid #f59e0b;
        padding: 20px;
        border-radius: 12px;
        font-size: 18px;
        margin: 20px 0;
        color: #78350f;
        font-weight: 600;
    }

    /* Title with better contrast */
    h1 {
        font-size: 40px !important;
        color: #1e3a8a !important;
        font-weight: 700 !important;
    }

    /* Subtitle */
    .main > div > div > div > div > p {
        font-size: 18px;
        color: #4b5563;
    }

    /* Instructions with better contrast */
    .instructions {
        font-size: 19px;
        background-color: #d1fae5;
        border: 2px solid #059669;
        padding: 18px;
        border-radius: 12px;
        margin: 15px 0;
        color: #064e3b;
        font-weight: 500;
    }

    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: #f9fafb;
    }

    [data-testid="stSidebar"] h2 {
        color: #1f2937;
        font-weight: 700;
    }

    /* Info boxes in sidebar */
    .stAlert {
        background-color: #e0f2fe;
        border: 2px solid #0284c7;
        color: #075985;
    }

    /* Horizontal divider */
    hr {
        border-color: #d1d5db !important;
        border-width: 2px !important;
    }

    /* Strong emphasis text */
    strong {
        font-weight: 700;
        color: #1f2937;
    }

    /* Code elements */
    code {
        background-color: #fef3c7;
        color: #92400e;
        padding: 2px 6px;
        border-radius: 4px;
        font-size: 17px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session():
    """Initialize Streamlit session state."""
    if 'session_manager' not in st.session_state:
        st.session_state.session_manager = SessionManager()

    if 'graph' not in st.session_state:
        try:
            config.validate_config()
            st.session_state.graph = CompanionGraph(
                groq_api_key=config.GROQ_API_KEY,
                model=config.GROQ_MODEL
            )
        except ValueError as e:
            st.error(f"Configuration error: {e}")
            st.info("Please set GROQ_API_KEY in your .env file")
            st.stop()

    if 'current_session' not in st.session_state:
        st.session_state.current_session = st.session_state.session_manager.create_session()

    if 'waiting_for_ace_response' not in st.session_state:
        st.session_state.waiting_for_ace_response = False

    if 'last_ace_question' not in st.session_state:
        st.session_state.last_ace_question = None

    if 'last_ace_domain' not in st.session_state:
        st.session_state.last_ace_domain = None


def display_disclaimer():
    """Display the legal disclaimer."""
    st.markdown(f"""
    <div class="disclaimer">
        <strong>⚠️ IMPORTANT DISCLAIMER</strong><br><br>
        This system is NOT a medical device and does NOT diagnose dementia or any medical condition.
        The insights provided are for informational purposes only and should not be considered medical advice.
        If you have concerns about cognitive health, please consult a qualified healthcare professional.
    </div>
    """, unsafe_allow_html=True)


def display_instructions():
    """Display usage instructions."""
    st.markdown("""
    <div class="instructions">
        <strong>How to use:</strong><br>
        • Chat naturally with the companion<br>
        • Type your messages in the input box below<br>
        • To see cognitive insights, type <code>/results</code><br>
        • Click "New Conversation" in the sidebar to start fresh
    </div>
    """, unsafe_allow_html=True)


def display_chat_history(session: SessionState):
    """Display chat messages."""
    for msg in session.messages:
        if msg.role == "user":
            st.markdown(f"""
            <div class="chat-message user-message">
                <strong>You:</strong> {msg.content}
            </div>
            """, unsafe_allow_html=True)
        elif msg.role == "assistant":
            agent_label = {
                "reasoning": "Companion",
                "ace_iii": "Companion",
                "evaluation": "Insights"
            }.get(msg.agent_type, "Companion")

            st.markdown(f"""
            <div class="chat-message assistant-message">
                <strong>{agent_label}:</strong> {msg.content}
            </div>
            """, unsafe_allow_html=True)


async def process_user_input(user_input: str):
    """Process user input through the system."""
    session = st.session_state.current_session
    graph = st.session_state.graph

    # Check if we're waiting for an ACE-III response
    if st.session_state.waiting_for_ace_response:
        # Process ACE response
        response = await graph.process_ace_response(
            session,
            user_input,
            st.session_state.last_ace_question,
            st.session_state.last_ace_domain
        )

        # Reset ACE waiting state
        st.session_state.waiting_for_ace_response = False
        st.session_state.last_ace_question = None
        st.session_state.last_ace_domain = None

    else:
        # Normal message processing
        response, ace_domain = await graph.process_message(session, user_input)

        # Check if the response is an ACE-III question
        if ace_domain:
            st.session_state.waiting_for_ace_response = True
            st.session_state.last_ace_question = response
            st.session_state.last_ace_domain = ace_domain

    # Save session
    st.session_state.session_manager.save_session(session)


def main():
    """Main application."""
    initialize_session()

    # Header
    st.title("💬 AI Companion")
    st.markdown("*A friendly companion for meaningful conversations*")

    # Display disclaimer
    display_disclaimer()

    # Sidebar
    with st.sidebar:
        st.header("Model Selection")

        # Model selector
        current_model = st.session_state.graph.llm.model_name if 'graph' in st.session_state else config.GROQ_MODEL
        selected_model = st.selectbox(
            "Choose Groq Model:",
            options=list(config.AVAILABLE_GROQ_MODELS.keys()),
            index=list(config.AVAILABLE_GROQ_MODELS.keys()).index(current_model) if current_model in config.AVAILABLE_GROQ_MODELS else 0,
            format_func=lambda x: config.AVAILABLE_GROQ_MODELS[x],
            help="Different models may perform better for context awareness"
        )

        # Recreate graph if model changed
        if selected_model != current_model:
            st.session_state.graph = CompanionGraph(
                groq_api_key=config.GROQ_API_KEY,
                model=selected_model
            )
            st.success(f"Switched to {config.AVAILABLE_GROQ_MODELS[selected_model]}")

        st.markdown("---")
        st.header("Session Info")

        session = st.session_state.current_session
        st.info(f"""
        **Session ID:** {session.session_id[:8]}...

        **Stats:**
        - Messages: {len(session.messages)}
        - Screening items: {session.ace_items_asked}/{config.MAX_ACE_ITEMS_PER_SESSION}
        """)

        if st.button("🔄 New Conversation", use_container_width=True):
            st.session_state.current_session = st.session_state.session_manager.create_session()
            st.session_state.waiting_for_ace_response = False
            st.rerun()

        if st.button("📊 View All Sessions", use_container_width=True):
            st.session_state.show_sessions = not st.session_state.get('show_sessions', False)
            st.rerun()

        # Show session list if toggled
        if st.session_state.get('show_sessions', False):
            st.subheader("All Sessions")
            sessions = st.session_state.session_manager.list_sessions()

            for sess_id in sessions[-5:]:  # Show last 5
                summary = st.session_state.session_manager.get_session_summary(sess_id)
                if summary:
                    st.text(f"{sess_id[:8]}... ({summary['message_count']} msgs)")

    # Display instructions
    display_instructions()

    # Chat history
    session = st.session_state.current_session
    display_chat_history(session)

    # Input area
    st.markdown("---")

    col1, col2 = st.columns([6, 1])

    with col1:
        user_input = st.text_input(
            "Your message:",
            key="user_input",
            placeholder="Type your message here... (or /results for insights)",
            label_visibility="collapsed"
        )

    with col2:
        send_button = st.button("Send", use_container_width=True, type="primary")

    # Process input
    if send_button and user_input:
        with st.spinner("Thinking..."):
            asyncio.run(process_user_input(user_input))

        # Clear input and rerun
        st.rerun()

    # Greeting for new sessions
    if len(session.messages) == 0:
        st.markdown("""
        <div class="chat-message assistant-message">
            <strong>Companion:</strong> Hello! I'm here to chat with you.
            How has your day been going?
        </div>
        """, unsafe_allow_html=True)

        # Add greeting to session
        session.add_message("assistant", "Hello! I'm here to chat with you. How has your day been going?", agent_type="reasoning")
        st.session_state.session_manager.save_session(session)


if __name__ == "__main__":
    main()
