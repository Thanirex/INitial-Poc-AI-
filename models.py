"""Data models for the AI Companion system."""
from typing import List, Dict, Optional, Literal
from datetime import datetime
from pydantic import BaseModel, Field


class Message(BaseModel):
    """A single message in the conversation."""
    role: Literal["user", "assistant", "system"]
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    agent_type: Optional[str] = None  # reasoning, transition, ace_iii, evaluation


class ACEResponse(BaseModel):
    """Response to an ACE-III screening item."""
    domain: Literal["orientation", "registration", "recall", "anterograde", "retrograde", "fluency"]
    question: str
    raw_response: str
    timestamp: datetime = Field(default_factory=datetime.now)
    context_snippet: str
    flag: Optional[str] = None  # Rule-based flag if obvious issue
    metadata: Dict = Field(default_factory=dict)


class SessionState(BaseModel):
    """State management for a conversation session."""
    session_id: str
    messages: List[Message] = Field(default_factory=list)
    ace_responses: List[ACEResponse] = Field(default_factory=list)
    ace_items_asked: int = 0
    last_screening_date: Optional[datetime] = None
    current_agent: str = "reasoning"

    # ACE-III specific tracking
    registration_words_given: bool = False
    registration_words: List[str] = Field(default_factory=list)
    registration_given_at_turn: Optional[int] = None

    name_address_given: bool = False
    name_address_data: Dict = Field(default_factory=dict)
    name_address_given_at_turn: Optional[int] = None
    name_address_repetitions: int = 0

    fluency_task_active: bool = False
    fluency_start_time: Optional[datetime] = None

    # Transition tracking
    trigger_count: int = 0
    last_trigger_turn: Optional[int] = None

    def get_turn_number(self) -> int:
        """Get current turn number."""
        return len([m for m in self.messages if m.role == "user"])

    def can_do_screening(self, min_days: int, max_items: int) -> bool:
        """Check if screening is allowed based on constraints."""
        # Check max items per session
        if self.ace_items_asked >= max_items:
            return False

        # Check minimum days between screenings
        if self.last_screening_date:
            days_since = (datetime.now() - self.last_screening_date).days
            if days_since < min_days:
                return False

        return True

    def add_message(self, role: str, content: str, agent_type: Optional[str] = None):
        """Add a message to the conversation."""
        msg = Message(role=role, content=content, agent_type=agent_type)
        self.messages.append(msg)

    def add_ace_response(self, response: ACEResponse):
        """Add an ACE-III response."""
        self.ace_responses.append(response)
        self.ace_items_asked += 1
        self.last_screening_date = datetime.now()


class EvaluationResult(BaseModel):
    """Result from the Evaluation Agent."""
    session_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    domain_insights: Dict[str, str] = Field(default_factory=dict)
    overall_summary: str
    recommendations: List[str] = Field(default_factory=list)
    concerning_flags: List[str] = Field(default_factory=list)
    disclaimer: str
