"""Session management and persistence."""
import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional
from models import SessionState, ACEResponse, Message
import config


class SessionManager:
    """Manages conversation sessions with logging and persistence."""

    def __init__(self, log_dir: Path = None):
        """Initialize session manager."""
        self.log_dir = log_dir or config.SESSION_LOG_DIR
        self.log_dir.mkdir(exist_ok=True)

    def create_session(self, session_id: Optional[str] = None) -> SessionState:
        """Create a new session."""
        if not session_id:
            session_id = str(uuid.uuid4())

        session = SessionState(session_id=session_id)
        self._save_session(session)
        return session

    def load_session(self, session_id: str) -> Optional[SessionState]:
        """Load an existing session."""
        session_file = self.log_dir / f"{session_id}.json"

        if not session_file.exists():
            return None

        try:
            with open(session_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Reconstruct session from JSON
            session = SessionState(
                session_id=data["session_id"],
                ace_items_asked=data.get("ace_items_asked", 0),
                current_agent=data.get("current_agent", "reasoning"),
                registration_words_given=data.get("registration_words_given", False),
                registration_words=data.get("registration_words", []),
                name_address_given=data.get("name_address_given", False),
                name_address_data=data.get("name_address_data", {}),
                fluency_task_active=data.get("fluency_task_active", False),
                trigger_count=data.get("trigger_count", 0)
            )

            # Restore messages
            for msg_data in data.get("messages", []):
                session.messages.append(Message(
                    role=msg_data["role"],
                    content=msg_data["content"],
                    timestamp=datetime.fromisoformat(msg_data["timestamp"]),
                    agent_type=msg_data.get("agent_type")
                ))

            # Restore ACE responses
            for ace_data in data.get("ace_responses", []):
                session.ace_responses.append(ACEResponse(
                    domain=ace_data["domain"],
                    question=ace_data["question"],
                    raw_response=ace_data["raw_response"],
                    timestamp=datetime.fromisoformat(ace_data["timestamp"]),
                    context_snippet=ace_data["context_snippet"],
                    flag=ace_data.get("flag"),
                    metadata=ace_data.get("metadata", {})
                ))

            # Restore timestamps
            if data.get("last_screening_date"):
                session.last_screening_date = datetime.fromisoformat(data["last_screening_date"])
            if data.get("registration_given_at_turn"):
                session.registration_given_at_turn = data["registration_given_at_turn"]
            if data.get("name_address_given_at_turn"):
                session.name_address_given_at_turn = data["name_address_given_at_turn"]

            return session

        except Exception as e:
            print(f"Error loading session {session_id}: {e}")
            return None

    def save_session(self, session: SessionState):
        """Save session to disk."""
        self._save_session(session)

    def _save_session(self, session: SessionState):
        """Internal save implementation."""
        session_file = self.log_dir / f"{session.session_id}.json"

        # Convert session to JSON-serializable dict
        data = {
            "session_id": session.session_id,
            "ace_items_asked": session.ace_items_asked,
            "current_agent": session.current_agent,
            "registration_words_given": session.registration_words_given,
            "registration_words": session.registration_words,
            "registration_given_at_turn": session.registration_given_at_turn,
            "name_address_given": session.name_address_given,
            "name_address_data": session.name_address_data,
            "name_address_given_at_turn": session.name_address_given_at_turn,
            "name_address_repetitions": session.name_address_repetitions,
            "fluency_task_active": session.fluency_task_active,
            "trigger_count": session.trigger_count,
            "last_trigger_turn": session.last_trigger_turn,
            "messages": [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat(),
                    "agent_type": msg.agent_type
                }
                for msg in session.messages
            ],
            "ace_responses": [
                {
                    "domain": resp.domain,
                    "question": resp.question,
                    "raw_response": resp.raw_response,
                    "timestamp": resp.timestamp.isoformat(),
                    "context_snippet": resp.context_snippet,
                    "flag": resp.flag,
                    "metadata": resp.metadata
                }
                for resp in session.ace_responses
            ]
        }

        if session.last_screening_date:
            data["last_screening_date"] = session.last_screening_date.isoformat()

        if session.fluency_start_time:
            data["fluency_start_time"] = session.fluency_start_time.isoformat()

        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def list_sessions(self) -> list:
        """List all session IDs."""
        session_files = self.log_dir.glob("*.json")
        return [f.stem for f in session_files]

    def delete_session(self, session_id: str):
        """Delete a session."""
        session_file = self.log_dir / f"{session_id}.json"
        if session_file.exists():
            session_file.unlink()

    def get_session_summary(self, session_id: str) -> Optional[dict]:
        """Get a summary of a session without loading full data."""
        session = self.load_session(session_id)
        if not session:
            return None

        return {
            "session_id": session_id,
            "message_count": len(session.messages),
            "ace_items_completed": len(session.ace_responses),
            "domains_covered": list(set(r.domain for r in session.ace_responses)),
            "last_message_time": session.messages[-1].timestamp.isoformat() if session.messages else None
        }
