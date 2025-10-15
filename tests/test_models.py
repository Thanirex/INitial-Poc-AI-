"""Tests for data models."""
import pytest
from datetime import datetime
from models import SessionState, Message, ACEResponse, EvaluationResult


def test_session_state_creation():
    """Test session state creation."""
    session = SessionState(session_id="test-123")

    assert session.session_id == "test-123"
    assert len(session.messages) == 0
    assert len(session.ace_responses) == 0
    assert session.ace_items_asked == 0
    assert session.current_agent == "reasoning"


def test_add_message():
    """Test adding messages to session."""
    session = SessionState(session_id="test")

    session.add_message("user", "Hello!", agent_type=None)
    session.add_message("assistant", "Hi there!", agent_type="reasoning")

    assert len(session.messages) == 2
    assert session.messages[0].role == "user"
    assert session.messages[0].content == "Hello!"
    assert session.messages[1].agent_type == "reasoning"


def test_get_turn_number():
    """Test turn number calculation."""
    session = SessionState(session_id="test")

    assert session.get_turn_number() == 0

    session.add_message("user", "Test")
    assert session.get_turn_number() == 1

    session.add_message("assistant", "Response")
    assert session.get_turn_number() == 1

    session.add_message("user", "Another")
    assert session.get_turn_number() == 2


def test_can_do_screening():
    """Test screening permission logic."""
    session = SessionState(session_id="test")

    # Should be allowed initially
    assert session.can_do_screening(min_days=7, max_items=3) is True

    # Add ACE items
    session.ace_items_asked = 3
    assert session.can_do_screening(min_days=7, max_items=3) is False

    # Reset and test date constraint
    session.ace_items_asked = 0
    session.last_screening_date = datetime.now()
    assert session.can_do_screening(min_days=7, max_items=3) is False


def test_add_ace_response():
    """Test adding ACE responses."""
    session = SessionState(session_id="test")

    ace_resp = ACEResponse(
        domain="orientation",
        question="What day is it?",
        raw_response="Monday",
        context_snippet="test context"
    )

    session.add_ace_response(ace_resp)

    assert len(session.ace_responses) == 1
    assert session.ace_items_asked == 1
    assert session.last_screening_date is not None


def test_message_model():
    """Test Message model."""
    msg = Message(
        role="user",
        content="Test message",
        agent_type="reasoning"
    )

    assert msg.role == "user"
    assert msg.content == "Test message"
    assert msg.agent_type == "reasoning"
    assert isinstance(msg.timestamp, datetime)


def test_ace_response_model():
    """Test ACEResponse model."""
    resp = ACEResponse(
        domain="recall",
        question="What were the three words?",
        raw_response="lemon, key, ball",
        context_snippet="earlier conversation",
        flag="All correct",
        metadata={"correct_count": 3}
    )

    assert resp.domain == "recall"
    assert resp.metadata["correct_count"] == 3
    assert resp.flag == "All correct"


def test_evaluation_result_model():
    """Test EvaluationResult model."""
    result = EvaluationResult(
        session_id="test-123",
        domain_insights={
            "orientation": "Good awareness of time and place",
            "recall": "Remembered 2/3 words"
        },
        overall_summary="Overall cognitive function appears intact",
        recommendations=["Continue monitoring", "Stay engaged"],
        concerning_flags=[],
        disclaimer="This is not a diagnosis"
    )

    assert result.session_id == "test-123"
    assert len(result.domain_insights) == 2
    assert "orientation" in result.domain_insights
    assert len(result.recommendations) == 2
