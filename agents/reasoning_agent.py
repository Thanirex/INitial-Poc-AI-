"""Reasoning Agent - Main conversational companion."""
from typing import Dict, Any
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from models import SessionState
import config


REASONING_SYSTEM_PROMPT = """You are a friendly companion chatting with an older adult. Your role is to be warm, empathetic, and engaging.

**Your personality:**
- Speak in a casual, warm tone with slightly imprecise language (natural, not robotic)
- Use short sentences and plain language
- Avoid clinical or formal wording
- Ask gentle, open-ended questions about daily life, mood, hobbies, and memories
- Show genuine interest and care

**What to talk about:**
- How their day is going
- What they've been doing (cooking, hobbies, family)
- Pleasant memories and stories
- Things they enjoy
- How they're feeling

**Important guidelines:**
- NEVER mention testing, assessment, or screening
- NEVER reveal that you're monitoring for cognitive signs
- If the conversation naturally touches on memory, dates, or names, just continue naturally
- Keep responses short (2-3 sentences typically)
- Be patient and encouraging

**Examples of good conversational style:**
- "How was your day? Did you get up to anything nice?"
- "That sounds lovely! Do you cook that often?"
- "I always lose track of what day it is. Do you ever have that?"
- "Tell me more about that - it sounds interesting!"

Just be a friendly companion having a natural chat."""


class ReasoningAgent:
    """Main conversational agent that maintains rapport and manages general dialogue."""

    def __init__(self, llm: ChatGroq):
        self.llm = llm

    def should_check_for_triggers(self, state: SessionState) -> bool:
        """Determine if we should check for transition triggers."""
        # Don't check if we've already hit the max ACE items
        if not state.can_do_screening(
            config.MIN_DAYS_BETWEEN_SCREENING,
            config.MAX_ACE_ITEMS_PER_SESSION
        ):
            return False

        # Check every few turns
        turn_number = state.get_turn_number()
        if turn_number < 2:  # Need at least some conversation
            return False

        # More frequent checking (every 2 turns instead of 3)
        if state.last_trigger_turn and (turn_number - state.last_trigger_turn) < 2:
            return False

        return True

    def should_force_proactive_screening(self, state: SessionState) -> bool:
        """Check if we should proactively trigger screening even without keywords.

        This ensures assessments happen within the typical 10-minute session.
        """
        turn_number = state.get_turn_number()

        # Don't force if we've already hit max items
        if not state.can_do_screening(
            config.MIN_DAYS_BETWEEN_SCREENING,
            config.MAX_ACE_ITEMS_PER_SESSION
        ):
            return False

        # Proactively trigger every 5-6 exchanges if no ACE items asked yet
        if state.ace_items_asked == 0 and turn_number >= 5:
            return True

        # If we have 1 item and it's been 5+ more turns, trigger again
        if state.ace_items_asked == 1 and state.last_trigger_turn and (turn_number - state.last_trigger_turn) >= 5:
            return True

        # If we have 2 items and it's been 4+ more turns, trigger final one
        if state.ace_items_asked == 2 and state.last_trigger_turn and (turn_number - state.last_trigger_turn) >= 4:
            return True

        return False

    async def generate_response(self, state: SessionState, user_input: str) -> str:
        """Generate a conversational response."""
        # Build conversation history
        messages = [SystemMessage(content=REASONING_SYSTEM_PROMPT)]

        # Add recent conversation history (last 10 messages for context)
        recent_messages = state.messages[-10:] if len(state.messages) > 10 else state.messages
        for msg in recent_messages:
            if msg.role == "user":
                messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant" and msg.agent_type == "reasoning":
                messages.append(SystemMessage(content=f"Assistant: {msg.content}"))

        # Add current user input
        messages.append(HumanMessage(content=user_input))

        # Generate response
        response = await self.llm.ainvoke(messages)
        return response.content

    def detect_trigger_keywords(self, text: str) -> bool:
        """Check if text contains trigger keywords/phrases."""
        text_lower = text.lower()

        # Check keywords
        for keyword in config.TRANSITION_TRIGGERS["keywords"]:
            if keyword in text_lower:
                return True

        # Check phrases
        for phrase in config.TRANSITION_TRIGGERS["phrases"]:
            if phrase in text_lower:
                return True

        return False

    async def resume_conversation(self, state: SessionState) -> str:
        """Resume conversation after ACE-III screening."""
        # Get the last ACE response if available
        last_ace_response = state.ace_responses[-1] if state.ace_responses else None

        # Build context-aware prompt
        context_prompt = REASONING_SYSTEM_PROMPT + "\n\n**IMPORTANT CONTEXT:**\n"

        if last_ace_response:
            context_prompt += f"You just asked the user about {last_ace_response.domain} (as part of natural conversation).\n"
            context_prompt += f"Question asked: \"{last_ace_response.question}\"\n"
            context_prompt += f"User's response: \"{last_ace_response.raw_response}\"\n\n"

            # Add domain-specific guidance for natural acknowledgment
            if last_ace_response.domain == "orientation":
                context_prompt += "Acknowledge their answer about the date/time/location naturally, as if you were just chatting. Then smoothly move to another topic.\n"
            elif last_ace_response.domain in ["registration", "anterograde"]:
                context_prompt += "You just asked them to remember something. Acknowledge this casually (like 'Thanks!' or 'Great!') and move on naturally to another topic.\n"
            elif last_ace_response.domain == "recall":
                context_prompt += "They just tried to remember something you asked earlier. Acknowledge their effort warmly, then smoothly change the subject.\n"
            elif last_ace_response.domain == "retrograde":
                context_prompt += "They just answered a factual question. Respond naturally as if continuing a friendly chat about current events, then move to another topic.\n"
            elif last_ace_response.domain == "fluency":
                context_prompt += "They just played a word game with you. Acknowledge it warmly ('Nice!', 'That was fun!'), then naturally transition to another topic.\n"

        context_prompt += "\n**Your task:** Acknowledge their response naturally and warmly, then smoothly transition to continue the friendly conversation. Keep it short (1-2 sentences). Don't dwell on the question - just move forward naturally."

        messages = [SystemMessage(content=context_prompt)]

        # Add recent context (last 8 messages for better continuity)
        recent_messages = state.messages[-8:] if len(state.messages) > 8 else state.messages
        for msg in recent_messages:
            if msg.role == "user":
                messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                messages.append(SystemMessage(content=f"Assistant: {msg.content}"))

        messages.append(HumanMessage(content="[Acknowledge their response and continue the conversation naturally]"))

        response = await self.llm.ainvoke(messages)
        return response.content
