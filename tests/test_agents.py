"""Tests for agent functionality."""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from langchain_groq import ChatGroq
from agents.reasoning_agent import ReasoningAgent
from agents.transition_agent import TransitionAgent
from agents.ace_agent import ACEAgent
from agents.evaluation_agent import EvaluationAgent
from models import SessionState, ACEResponse
import config


@pytest.fixture
def mock_llm():
    """Create mock LLM."""
    llm = Mock(spec=ChatGroq)
    llm.ainvoke = AsyncMock()
    return llm


@pytest.fixture
def session():
    """Create test session."""
    return SessionState(session_id="test")


# Reasoning Agent Tests

def test_reasoning_agent_creation(mock_llm):
    """Test creating reasoning agent."""
    agent = ReasoningAgent(mock_llm)
    assert agent.llm == mock_llm


@pytest.mark.asyncio
async def test_reasoning_agent_generate_response(mock_llm, session):
    """Test generating response."""
    agent = ReasoningAgent(mock_llm)

    # Mock LLM response
    mock_response = Mock()
    mock_response.content = "How are you doing today?"
    mock_llm.ainvoke.return_value = mock_response

    response = await agent.generate_response(session, "Hello")

    assert response == "How are you doing today?"
    assert mock_llm.ainvoke.called


def test_detect_trigger_keywords(mock_llm):
    """Test trigger keyword detection."""
    agent = ReasoningAgent(mock_llm)

    # Test positive cases
    assert agent.detect_trigger_keywords("I can't remember where I put my keys") is True
    assert agent.detect_trigger_keywords("What day is it today?") is True
    assert agent.detect_trigger_keywords("I keep forgetting names") is True

    # Test negative cases
    assert agent.detect_trigger_keywords("The weather is nice today") is False
    assert agent.detect_trigger_keywords("I enjoy cooking") is False


def test_should_check_for_triggers(mock_llm, session):
    """Test trigger checking logic."""
    agent = ReasoningAgent(mock_llm)

    # Should not check on early turns
    assert agent.should_check_for_triggers(session) is False

    # Add some conversation
    session.add_message("user", "Test 1")
    session.add_message("assistant", "Response 1")
    session.add_message("user", "Test 2")

    assert agent.should_check_for_triggers(session) is True

    # Should not check if max ACE items reached
    session.ace_items_asked = config.MAX_ACE_ITEMS_PER_SESSION
    assert agent.should_check_for_triggers(session) is False


# ACE Agent Tests

def test_ace_agent_creation(mock_llm):
    """Test creating ACE agent."""
    agent = ACEAgent(mock_llm)
    assert agent.llm == mock_llm


@pytest.mark.asyncio
async def test_ace_agent_ask_question(mock_llm, session):
    """Test asking ACE question."""
    agent = ACEAgent(mock_llm)

    mock_response = Mock()
    mock_response.content = "What day of the week is it?"
    mock_llm.ainvoke.return_value = mock_response

    question = await agent.ask_question(session, "orientation")

    assert question == "What day of the week is it?"
    assert mock_llm.ainvoke.called


def test_evaluate_recall(mock_llm):
    """Test recall evaluation."""
    agent = ACEAgent(mock_llm)

    # Test perfect recall
    count = agent._evaluate_recall("lemon, key, and ball", ["lemon", "key", "ball"])
    assert count == 3

    # Test partial recall
    count = agent._evaluate_recall("I remember lemon and key", ["lemon", "key", "ball"])
    assert count == 2

    # Test no recall
    count = agent._evaluate_recall("I don't remember", ["lemon", "key", "ball"])
    assert count == 0


def test_evaluate_orientation(mock_llm):
    """Test orientation evaluation."""
    agent = ACEAgent(mock_llm)

    # Test uncertain response
    flag = agent._evaluate_orientation("I don't know")
    assert flag is not None
    assert "uncertainty" in flag.lower()

    # Test confident response
    flag = agent._evaluate_orientation("It's Monday, May 15th")
    assert flag is None


def test_extract_fluency_words(mock_llm):
    """Test fluency word extraction."""
    agent = ACEAgent(mock_llm)

    response = "pen, paper, pencil, person, picture, phone"
    words = agent._extract_fluency_words(response)

    assert len(words) >= 5
    assert "pen" in words
    assert "paper" in words


@pytest.mark.asyncio
async def test_process_response_registration(mock_llm, session):
    """Test processing registration response."""
    agent = ACEAgent(mock_llm)

    ace_response = await agent.process_response(
        session,
        "registration",
        "Yes, I'll remember them",
        "Can you remember lemon, key, and ball?"
    )

    assert ace_response.domain == "registration"
    assert session.registration_words_given is True
    assert session.registration_words == config.ACE_III_REGISTRATION_WORDS


@pytest.mark.asyncio
async def test_process_response_recall(mock_llm, session):
    """Test processing recall response."""
    agent = ACEAgent(mock_llm)

    # Setup: words were given
    session.registration_words_given = True
    session.registration_words = ["lemon", "key", "ball"]
    session.registration_given_at_turn = 1

    ace_response = await agent.process_response(
        session,
        "recall",
        "lemon and key",
        "What were the three words?"
    )

    assert ace_response.domain == "recall"
    assert ace_response.metadata["correct_count"] == 2
    assert ace_response.flag is not None


# Evaluation Agent Tests

def test_evaluation_agent_creation(mock_llm):
    """Test creating evaluation agent."""
    agent = EvaluationAgent(mock_llm)
    assert agent.llm == mock_llm


def test_detect_repetition(mock_llm):
    """Test repetition detection."""
    agent = EvaluationAgent(mock_llm)

    # Test with repetition
    messages = [
        "What day is it?",
        "I'm feeling good",
        "What day is it today?"
    ]
    assert agent._detect_repetition(messages) is True

    # Test without repetition
    messages = [
        "How are you?",
        "I had a nice day",
        "What's for dinner?"
    ]
    assert agent._detect_repetition(messages) is False


def test_similarity(mock_llm):
    """Test text similarity calculation."""
    agent = EvaluationAgent(mock_llm)

    # High similarity
    sim = agent._similarity("What day is it?", "What day is it today?")
    assert sim > 0.5

    # Low similarity
    sim = agent._similarity("Hello there", "Goodbye friend")
    assert sim < 0.5


@pytest.mark.asyncio
async def test_evaluate_session(mock_llm, session):
    """Test session evaluation."""
    agent = EvaluationAgent(mock_llm)

    # Add some ACE responses to session
    session.add_ace_response(ACEResponse(
        domain="orientation",
        question="What day is it?",
        raw_response="Monday",
        context_snippet="conversation",
        flag=None
    ))

    session.add_ace_response(ACEResponse(
        domain="recall",
        question="What were the words?",
        raw_response="lemon and key",
        context_snippet="test",
        flag="Recalled 2/3 words",
        metadata={"correct_count": 2}
    ))

    # Mock LLM evaluation response
    mock_response = Mock()
    mock_response.content = """
    Orientation: Good awareness of current day
    Recall: Remembered 2 of 3 words, which is within normal range

    Overall, cognitive function appears intact with minor variations.
    """
    mock_llm.ainvoke.return_value = mock_response

    result = await agent.evaluate_session(session)

    assert result.session_id == "test"
    assert len(result.domain_insights) > 0
    assert result.disclaimer == config.DISCLAIMER
    assert len(result.concerning_flags) >= 1  # The recall flag
