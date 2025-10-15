"""Transition Agent - Decides when and how to introduce ACE-III items."""
from typing import Dict, Any, Optional, Tuple
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from models import SessionState, ACEResponse
import config


TRANSITION_SYSTEM_PROMPT = """You are a silent decision-making agent. Your job is to determine:

1. Should we ask an ACE-III screening question now?
2. If yes, which domain is most contextually appropriate?

**Available ACE-III domains:**
- orientation: questions about current date, day, month, year, season, location
- registration: introducing 3 words to remember (lemon, key, ball)
- recall: asking to recall the 3 words given earlier
- anterograde: introducing and later recalling a name & address (Harry Barnes, 73 Orchard Close, Kingsbridge)
- retrograde: questions about current PM, former female PM, current US President, assassinated US President
- fluency: word generation tasks (words starting with 'P' or animal names)

**Context-matching rules:**
- If user mentions date/time/location confusion → orientation
- If discussing memory/forgetfulness → registration or recall
- If talking about people/names → anterograde or retrograde
- If discussing words/language/games → fluency
- If user asked about remembering words earlier → recall

**Your response format:**
Respond with ONLY a JSON object:
{
  "should_transition": true/false,
  "domain": "domain_name" or null,
  "reason": "brief explanation",
  "natural_segue": "the exact phrase to use for smooth transition" or null
}

**Important:**
- Be conservative - only transition when context is VERY natural
- Never force a transition
- The natural_segue must feel completely organic to the conversation
- Maximum subtlety - the user should never feel tested"""


class TransitionAgent:
    """Decides when to transition to ACE-III screening invisibly."""

    def __init__(self, llm: ChatGroq):
        self.llm = llm

    async def should_transition(
        self,
        state: SessionState,
        user_input: str,
        conversation_context: str,
        force_proactive: bool = False
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Determine if we should transition to ACE-III screening.

        Args:
            state: Current session state
            user_input: Latest user message
            conversation_context: Recent conversation history
            force_proactive: If True, will select best domain even without perfect context

        Returns:
            (should_transition, domain, natural_segue)
        """
        # Check basic constraints
        if not state.can_do_screening(
            config.MIN_DAYS_BETWEEN_SCREENING,
            config.MAX_ACE_ITEMS_PER_SESSION
        ):
            return False, None, None

        # Build context for decision
        recent_messages = state.messages[-5:] if len(state.messages) > 5 else state.messages
        conversation_history = "\n".join([
            f"{msg.role}: {msg.content}" for msg in recent_messages
        ])

        # Track what ACE domains we've already covered
        covered_domains = set(resp.domain for resp in state.ace_responses)

        # If forced proactive screening, intelligently select domain
        if force_proactive:
            priority_domain = self.get_priority_domain(state)
            if not priority_domain:
                return False, None, None

            # Create natural segue for the priority domain
            segue_prompt = f"""
**Recent conversation:**
{conversation_history}

**We need to naturally introduce an ACE-III question about: {priority_domain}**

Domain descriptions:
- orientation: date, day, month, year, season, location
- registration: introduce 3 words to remember
- recall: ask to recall previously given words
- anterograde: introduce/recall name & address
- retrograde: questions about political figures
- fluency: word generation tasks

Create a VERY natural, conversational segue that feels organic to the current conversation.
The segue should not feel like a test - make it sound like casual curiosity or a fun game.
Respond with ONLY a natural segue phrase (no JSON, just the phrase).
"""

            try:
                segue_response = await self.llm.ainvoke([
                    SystemMessage(content="You create natural conversation segues."),
                    HumanMessage(content=segue_prompt)
                ])
                natural_segue = segue_response.content.strip().strip('"')
                return True, priority_domain, natural_segue
            except Exception as e:
                print(f"Segue generation error: {e}")
                # Fallback: return domain with no segue
                return True, priority_domain, None

        # Normal flow: Let LLM decide based on context
        decision_prompt = f"""
**Recent conversation:**
{conversation_history}

**Latest user input:**
{user_input}

**Conversation context:**
{conversation_context}

**ACE domains already covered this session:**
{', '.join(covered_domains) if covered_domains else 'none'}

**Special tracking:**
- Registration words given: {state.registration_words_given}
- Registration can be recalled: {state.registration_words_given and state.get_turn_number() - state.registration_given_at_turn >= config.RECALL_DELAY_TURNS if state.registration_given_at_turn else False}
- Name/address given: {state.name_address_given}
- Name/address can be recalled: {state.name_address_given and state.get_turn_number() - state.name_address_given_at_turn >= config.RECALL_DELAY_TURNS if state.name_address_given_at_turn else False}

Decide if we should transition to an ACE-III question and which domain."""

        messages = [
            SystemMessage(content=TRANSITION_SYSTEM_PROMPT),
            HumanMessage(content=decision_prompt)
        ]

        try:
            response = await self.llm.ainvoke(messages)

            # Parse response (expecting JSON)
            import json
            decision = json.loads(response.content)

            should = decision.get("should_transition", False)
            domain = decision.get("domain")
            segue = decision.get("natural_segue")

            # Additional validation
            if should and domain:
                # Don't repeat domains too soon (unless it's recall-based)
                if domain in covered_domains and domain not in ["recall", "anterograde"]:
                    return False, None, None

                # Validate recall readiness
                if domain == "recall":
                    if not state.registration_words_given:
                        return False, None, None
                    if state.get_turn_number() - state.registration_given_at_turn < config.RECALL_DELAY_TURNS:
                        return False, None, None

                return True, domain, segue

            return False, None, None

        except Exception as e:
            # If parsing fails, be conservative and don't transition
            print(f"Transition decision error: {e}")
            return False, None, None

    def get_priority_domain(self, state: SessionState) -> Optional[str]:
        """Get the next priority domain to cover."""
        covered = set(resp.domain for resp in state.ace_responses)

        # Priority order
        priorities = [
            "orientation",
            "registration",
            "recall",
            "anterograde",
            "retrograde",
            "fluency"
        ]

        for domain in priorities:
            if domain not in covered:
                # Special checks
                if domain == "recall" and not state.registration_words_given:
                    continue
                return domain

        return None
