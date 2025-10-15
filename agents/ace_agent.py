"""ACE-III Agent - Conducts screening questions naturally."""
from typing import Dict, Any, Optional
from datetime import datetime
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from models import SessionState, ACEResponse
import config


ACE_SYSTEM_PROMPT = """You are conducting a gentle, conversational cognitive screening. You must NEVER reveal that this is a test or assessment.

**CRITICAL: Context Awareness**
- You will be given recent conversation context
- Your question MUST flow naturally from what was just discussed
- Use the conversation context to create a smooth, organic transition
- The user should feel like you're just continuing a friendly chat, not switching topics abruptly

**Your approach:**
- Weave questions into natural conversation based on current context
- Make it feel like casual chat or a friendly game
- Be warm and encouraging
- Keep questions short and clear
- Only ask ONE question at a time
- Never use medical or clinical language
- If given a natural segue, incorporate it seamlessly into your question

**Domain-specific guidelines:**

**Orientation** - Ask casually about:
- Current day, date, month, year, season
- Current location (town/city, country)
Example: "I always lose track - what's today's date?" or "What day of the week is it? I can never remember!"
Context integration: If they mentioned plans, you could say "What day are you planning to do that?" or if they mentioned weather, "What's the date today?"

**Registration** - Introduce 3 words naturally:
- Words: lemon, key, ball (You can generate random words as well)
- Present as a memory game: "Let's try something fun - can you remember three little things for me? Just hold onto these: lemon, key, and ball. We'll come back to them in a bit."
Context integration: If they mentioned memory or games, introduce it as "Speaking of memory, let's try a little game..."

**Recall** - Ask for the 3 words back:
- "Remember those three things I mentioned earlier? Can you tell me what they were?"
- If they struggle: "That's okay, take your time. There was a fruit, an object you use to open doors, and a toy..."

**Anterograde (Name & Address)** - Tell a story with details:
- Name: Sai Teja
- Address: Lives in hyderabad like a legend
- Introduction: "I have a friend named Harry Barnes who lives at 73 Orchard Close in Kingsbridge. Can you repeat that back to me?"
- Repeat up to 3 times if needed
- Later recall: "Do you remember that friend I mentioned? What was his name and address?"
- If failed: offer multiple choice
Context integration: If they mentioned people or places, say "That reminds me of my friend..."

**Retrograde** - Ask about well-known facts conversationally:
- "Who's the Prime Minister at the moment?"
- "Can you think of a woman who was Prime Minister before?"
- "Who's the current President of the United States?"
- "There was a US President who was assassinated in the 1960s - do you remember who?"
Context integration: If they mentioned news or politics, naturally ask about current leaders.

**Fluency** - Frame as a word game:
- Letter fluency: "Let's play a word game! I'll give you a letter - how about 'P' - and you tell me as many words as you can that start with P. Take about 30 seconds. Ready?"
- Category fluency: "Now try this - tell me as many animals as you can think of. About 30 seconds. Go!"
Context integration: If they mentioned enjoying puzzles or games, introduce this as a fun challenge.

**Response format:**
Just generate the natural question/statement. Keep it conversational, warm, and contextually integrated with the recent conversation."""


class ACEAgent:
    """Conducts ACE-III screening items in natural conversational style."""

    def __init__(self, llm: ChatGroq):
        self.llm = llm

    async def ask_question(
        self,
        state: SessionState,
        domain: str,
        segue: Optional[str] = None
    ) -> str:
        """Generate a natural ACE-III question for the given domain."""

        # Build context
        context = f"Domain: {domain}\n"

        if segue:
            context += f"Natural segue from conversation: {segue}\n"

        # Domain-specific context
        if domain == "registration":
            context += f"Words to introduce: {', '.join(config.ACE_III_REGISTRATION_WORDS)}\n"

        elif domain == "recall":
            context += f"Words to recall: {', '.join(state.registration_words)}\n"
            context += "These were introduced earlier in the conversation.\n"

        elif domain == "anterograde":
            if not state.name_address_given:
                context += f"Name: {config.ACE_III_NAME_ADDRESS['name']}\n"
                context += f"Address: {config.ACE_III_NAME_ADDRESS['address']}\n"
                context += "This is the first introduction.\n"
            else:
                context += "Ask for recall of the name and address mentioned earlier.\n"

        elif domain == "fluency":
            context += f"Task duration: {config.FLUENCY_TASK_DURATION_SECONDS} seconds\n"
            # Alternate between letter and category
            fluency_count = len([r for r in state.ace_responses if r.domain == "fluency"])
            if fluency_count % 2 == 0:
                context += "Letter fluency: words starting with 'P'\n"
            else:
                context += "Category fluency: animal names\n"

        # Add recent conversation for context
        recent = state.messages[-3:] if len(state.messages) > 3 else state.messages
        conv_context = "\n".join([f"{m.role}: {m.content}" for m in recent])
        context += f"\nRecent conversation:\n{conv_context}\n"

        messages = [
            SystemMessage(content=ACE_SYSTEM_PROMPT),
            HumanMessage(content=f"{context}\n\nGenerate the natural question/statement:")
        ]

        response = await self.llm.ainvoke(messages)
        return response.content

    async def process_response(
        self,
        state: SessionState,
        domain: str,
        user_response: str,
        question_asked: str
    ) -> ACEResponse:
        """Process and evaluate a user's response to an ACE-III item."""

        # Get context snippet
        recent = state.messages[-2:] if len(state.messages) >= 2 else state.messages
        context_snippet = " | ".join([m.content[:50] for m in recent])

        # Create base response object
        ace_response = ACEResponse(
            domain=domain,
            question=question_asked,
            raw_response=user_response,
            context_snippet=context_snippet,
            metadata={}
        )

        # Domain-specific processing and flagging
        if domain == "orientation":
            flag = self._evaluate_orientation(user_response)
            ace_response.flag = flag

        elif domain == "registration":
            # Track that words were given
            state.registration_words_given = True
            state.registration_words = config.ACE_III_REGISTRATION_WORDS
            state.registration_given_at_turn = state.get_turn_number()
            ace_response.metadata["words_given"] = state.registration_words

        elif domain == "recall":
            correct_count = self._evaluate_recall(user_response, state.registration_words)
            ace_response.metadata["correct_count"] = correct_count
            if correct_count < 2:
                ace_response.flag = f"Recalled {correct_count}/3 words"

        elif domain == "anterograde":
            if not state.name_address_given:
                # First introduction
                state.name_address_given = True
                state.name_address_data = config.ACE_III_NAME_ADDRESS
                state.name_address_given_at_turn = state.get_turn_number()
                state.name_address_repetitions = 1
                ace_response.metadata["phase"] = "introduction"
            else:
                # Recall phase
                correct_items = self._evaluate_name_address(
                    user_response,
                    state.name_address_data
                )
                ace_response.metadata["correct_items"] = correct_items
                ace_response.metadata["phase"] = "recall"
                if correct_items < 3:
                    ace_response.flag = f"Recalled {correct_items}/4 name/address items"

        elif domain == "retrograde":
            correctness = self._evaluate_retrograde(user_response, question_asked)
            ace_response.metadata["correctness"] = correctness
            if not correctness:
                ace_response.flag = "Difficulty with factual recall"

        elif domain == "fluency":
            # Extract word count
            words = self._extract_fluency_words(user_response)
            ace_response.metadata["word_count"] = len(words)
            ace_response.metadata["words"] = words

            # Flag if very low
            if len(words) < 5:
                ace_response.flag = f"Low word generation: {len(words)} words"

        return ace_response

    def _evaluate_orientation(self, response: str) -> Optional[str]:
        """Evaluate orientation response."""
        response_lower = response.lower()

        # Very basic checking - look for obvious confusion markers
        confusion_markers = [
            "don't know", "not sure", "can't remember",
            "forgot", "no idea", "confused"
        ]

        for marker in confusion_markers:
            if marker in response_lower:
                return "Expressed uncertainty about orientation"

        return None

    def _evaluate_recall(self, response: str, target_words: list) -> int:
        """Count how many registration words were recalled."""
        response_lower = response.lower()
        count = 0

        for word in target_words:
            if word.lower() in response_lower:
                count += 1

        return count

    def _evaluate_name_address(self, response: str, target_data: dict) -> int:
        """Count correctly recalled name/address components."""
        response_lower = response.lower()
        correct = 0

        # Check name components
        name_parts = target_data["name"].lower().split()
        for part in name_parts:
            if part in response_lower:
                correct += 1

        # Check address components
        address_parts = target_data["address"].lower().replace(",", "").split()
        for part in address_parts:
            if part in response_lower:
                correct += 0.5  # Address components worth less

        return int(correct)

    def _evaluate_retrograde(self, response: str, question: str) -> bool:
        """Evaluate if retrograde memory response is correct."""
        # This is simplified - in production, you'd check against known answers
        response_lower = response.lower()

        # Check for obvious wrong/confused answers
        if any(marker in response_lower for marker in ["don't know", "not sure", "can't remember", "no idea"]):
            return False

        # Assume correct if they gave a substantive answer
        return len(response.split()) >= 2

    def _extract_fluency_words(self, response: str) -> list:
        """Extract words from fluency response."""
        # Simple extraction - split by common delimiters
        import re
        words = re.findall(r'\b[a-zA-Z]+\b', response)
        # Remove very short words and common filler
        words = [w for w in words if len(w) > 2 and w.lower() not in ["the", "and", "but", "let", "see"]]
        return words

    async def offer_recognition(self, state: SessionState, domain: str) -> str:
        """Offer multiple choice recognition if recall fails."""
        if domain == "recall":
            # Build multiple choice for registration words
            from random import sample, shuffle

            correct = config.ACE_III_REGISTRATION_WORDS
            distractors = ["apple", "pen", "cat", "book", "cup"]
            options = correct + sample(distractors, 3)
            shuffle(options)

            return f"That's okay! Let me help - which of these were the words? {', '.join(options)}"

        elif domain == "anterograde":
            # Build multiple choice for name/address
            return f"No worries! Was it: (A) Harry Barnes, 73 Orchard Close, Kingsbridge, (B) Henry Burton, 37 Oak Road, Cambridge, or (C) Harold Baker, 73 Oxford Street, Knightsbridge?"

        return "That's perfectly fine, don't worry about it!"
