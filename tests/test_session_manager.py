"""Tests for session manager."""
import pytest
from pathlib import Path
import tempfile
import shutil
from session_manager import SessionManager
from models import SessionState, Message, ACEResponse


@pytest.fixture
def temp_log_dir():
    """Create temporary log directory."""
    temp_dir = Path(tempfile.mkdtemp())
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def session_manager(temp_log_dir):
    """Create session manager with temp directory."""
    return SessionManager(log_dir=temp_log_dir)


def test_create_session(session_manager):
    """Test session creation."""
    session = session_manager.create_session()

    assert session.session_id is not None
    assert len(session.messages) == 0


def test_create_session_with_id(session_manager):
    """Test session creation with specific ID."""
    session = session_manager.create_session(session_id="custom-123")

    assert session.session_id == "custom-123"


def test_save_and_load_session(session_manager):
    """Test saving and loading sessions."""
    # Create and populate session
    session = session_manager.create_session(session_id="test-save")
    session.add_message("user", "Hello")
    session.add_message("assistant", "Hi there", agent_type="reasoning")

    ace_resp = ACEResponse(
        domain="orientation",
        question="What day is it?",
        raw_response="Monday",
        context_snippet="conversation"
    )
    session.add_ace_response(ace_resp)

    # Save
    session_manager.save_session(session)

    # Load
    loaded = session_manager.load_session("test-save")

    assert loaded is not None
    assert loaded.session_id == "test-save"
    assert len(loaded.messages) == 2
    assert len(loaded.ace_responses) == 1
    assert loaded.messages[0].content == "Hello"
    assert loaded.ace_responses[0].domain == "orientation"


def test_load_nonexistent_session(session_manager):
    """Test loading session that doesn't exist."""
    loaded = session_manager.load_session("nonexistent")

    assert loaded is None


def test_list_sessions(session_manager):
    """Test listing all sessions."""
    # Create multiple sessions
    session_manager.create_session(session_id="sess-1")
    session_manager.create_session(session_id="sess-2")
    session_manager.create_session(session_id="sess-3")

    sessions = session_manager.list_sessions()

    assert len(sessions) >= 3
    assert "sess-1" in sessions
    assert "sess-2" in sessions
    assert "sess-3" in sessions


def test_delete_session(session_manager, temp_log_dir):
    """Test deleting a session."""
    session = session_manager.create_session(session_id="to-delete")
    session_file = temp_log_dir / "to-delete.json"

    assert session_file.exists()

    session_manager.delete_session("to-delete")

    assert not session_file.exists()


def test_get_session_summary(session_manager):
    """Test getting session summary."""
    session = session_manager.create_session(session_id="summary-test")
    session.add_message("user", "Test 1")
    session.add_message("assistant", "Response 1")

    ace_resp = ACEResponse(
        domain="recall",
        question="Remember these?",
        raw_response="Yes",
        context_snippet="test"
    )
    session.add_ace_response(ace_resp)

    session_manager.save_session(session)

    summary = session_manager.get_session_summary("summary-test")

    assert summary is not None
    assert summary["session_id"] == "summary-test"
    assert summary["message_count"] == 2
    assert summary["ace_items_completed"] == 1
    assert "recall" in summary["domains_covered"]


def test_session_persistence(session_manager):
    """Test that session state is fully preserved."""
    session = session_manager.create_session(session_id="persist-test")

    # Set various state fields
    session.registration_words_given = True
    session.registration_words = ["lemon", "key", "ball"]
    session.registration_given_at_turn = 5
    session.name_address_given = True
    session.name_address_data = {"name": "Harry", "address": "123 Main St"}
    session.ace_items_asked = 2

    session_manager.save_session(session)

    # Load and verify
    loaded = session_manager.load_session("persist-test")

    assert loaded.registration_words_given is True
    assert loaded.registration_words == ["lemon", "key", "ball"]
    assert loaded.registration_given_at_turn == 5
    assert loaded.name_address_given is True
    assert loaded.name_address_data["name"] == "Harry"
    assert loaded.ace_items_asked == 2
