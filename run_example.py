"""Example script demonstrating programmatic usage of the AI Companion."""
import asyncio
from config import GROQ_API_KEY, GROQ_MODEL
from models import SessionState
from graph import CompanionGraph
from session_manager import SessionManager


async def run_example_conversation():
    """Run an example conversation demonstrating the system."""
    print("=" * 60)
    print("AI Companion - Example Conversation")
    print("=" * 60)
    print("\nInitializing system...")

    # Initialize components
    try:
        graph = CompanionGraph(groq_api_key=GROQ_API_KEY, model=GROQ_MODEL)
        session_mgr = SessionManager()
        session = session_mgr.create_session()
        print(f"✓ System initialized (Session ID: {session.session_id[:8]}...)\n")
    except Exception as e:
        print(f"✗ Error initializing: {e}")
        print("\nMake sure:")
        print("  1. GROQ_API_KEY is set in .env file")
        print("  2. All dependencies are installed: pip install -r requirements.txt")
        return

    # Example conversation
    conversation = [
        "Hello! How are you?",
        "I'm doing well, thank you. I went for a walk today but I keep forgetting which paths I take.",
        "It's a nice park near my house.",
    ]

    print("Starting conversation...\n")
    print("-" * 60)

    for i, user_message in enumerate(conversation, 1):
        print(f"\nYou: {user_message}")

        try:
            # Process message through the graph
            response = await graph.process_message(session, user_message)

            # Display response
            agent_type = session.messages[-1].agent_type if session.messages else "reasoning"
            print(f"Companion: {response}")

            if agent_type == "ace_iii":
                print("  [Note: This was an ACE-III screening question, naturally woven into conversation]")

        except Exception as e:
            print(f"✗ Error: {e}")
            break

    # Save session
    session_mgr.save_session(session)

    print("\n" + "-" * 60)
    print("\nSession Summary:")
    print(f"  - Total messages: {len(session.messages)}")
    print(f"  - ACE items asked: {session.ace_items_asked}/{GROQ_MODEL}")
    print(f"  - Session saved to: session_logs/{session.session_id}.json")

    if session.ace_responses:
        print(f"\n  ACE Domains covered:")
        for resp in session.ace_responses:
            print(f"    • {resp.domain}")

    print("\n" + "=" * 60)
    print("Example complete!")
    print("\nTo view cognitive insights, the user would type: /results")
    print("To continue this conversation, run the Streamlit UI: streamlit run app.py")
    print("=" * 60)


def main():
    """Main entry point."""
    print("\n⚠️  DISCLAIMER: This is a demonstration system, not a medical device.\n")

    try:
        asyncio.run(run_example_conversation())
    except KeyboardInterrupt:
        print("\n\nConversation interrupted by user.")
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
