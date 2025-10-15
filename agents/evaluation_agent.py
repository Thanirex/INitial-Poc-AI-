"""Evaluation Agent - Generates cognitive insights from session data."""
from typing import Dict, Any, List
from datetime import datetime
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from models import SessionState, EvaluationResult, ACEResponse
import config


EVALUATION_SYSTEM_PROMPT = """You are a cognitive health evaluation assistant. Your job is to analyze a conversation session and ACE-III screening responses to provide helpful, NON-DIAGNOSTIC insights.

**Critical rules:**
1. NEVER provide a diagnosis
2. NEVER output numeric scores or test results
3. NEVER use clinical diagnostic language
4. ALWAYS include a disclaimer that this is not medical advice
5. Present findings as plain-language observations organized by cognitive domain

**Your task:**
Analyze the ACE-III responses and conversation patterns to provide insights in these domains:
- Orientation (awareness of time and place)
- Memory - Recall (remembering recently mentioned items)
- Memory - Anterograde (learning and recalling new information like names/addresses)
- Memory - Retrograde (recalling well-known facts)
- Fluency (word generation and language flexibility)

**Output format:**
For each domain where data exists, provide:
1. A plain-language observation (what you noticed)
2. Context (is this within typical range or concerning)
3. Do NOT use numbers or scores

**Example good insights:**
- "Orientation: Mostly oriented to current date and location. Showed slight uncertainty about the specific day."
- "Recall: Remembered 2 of 3 everyday words after a short delay. This is within typical variability but worth monitoring over time."
- "Fluency: Word generation was somewhat slower than expected. Generated fewer words in the timed task."

**Example BAD insights (never do this):**
- "Score: 8/10 on orientation" ❌
- "Patient shows signs of mild cognitive impairment" ❌
- "ACE-III total: 72/100" ❌

**Overall summary:**
- Synthesize patterns across domains
- Note any areas of strength
- Identify patterns that might benefit from monitoring
- Be gentle and supportive in tone

**Recommendations:**
- Suggest practical steps (continue conversations, track changes over time)
- Recommend professional consultation if multiple concerning patterns
- Emphasize this is just one snapshot

**Always end with the standard disclaimer.**"""


class EvaluationAgent:
    """Analyzes session data to provide non-diagnostic cognitive insights."""

    def __init__(self, llm: ChatGroq):
        self.llm = llm

    async def evaluate_session(self, state: SessionState) -> EvaluationResult:
        """Generate comprehensive evaluation from session data."""

        # Organize ACE responses by domain
        domain_responses: Dict[str, List[ACEResponse]] = {}
        for resp in state.ace_responses:
            if resp.domain not in domain_responses:
                domain_responses[resp.domain] = []
            domain_responses[resp.domain].append(resp)

        # Build evaluation prompt
        evaluation_context = self._build_evaluation_context(state, domain_responses)

        messages = [
            SystemMessage(content=EVALUATION_SYSTEM_PROMPT),
            HumanMessage(content=evaluation_context)
        ]

        # Get LLM evaluation
        response = await self.llm.ainvoke(messages)

        # Parse response and structure results
        result = self._parse_evaluation_response(
            state.session_id,
            response.content,
            domain_responses
        )

        return result

    def _build_evaluation_context(
        self,
        state: SessionState,
        domain_responses: Dict[str, List[ACEResponse]]
    ) -> str:
        """Build context for evaluation."""

        context = "**Session Summary:**\n"
        context += f"- Total conversation turns: {state.get_turn_number()}\n"
        context += f"- ACE-III items completed: {len(state.ace_responses)}\n"
        context += f"- Domains covered: {', '.join(domain_responses.keys())}\n\n"

        # Add domain-specific details
        context += "**Domain-by-domain responses:**\n\n"

        for domain, responses in domain_responses.items():
            context += f"**{domain.upper()}:**\n"

            for i, resp in enumerate(responses, 1):
                context += f"  Item {i}:\n"
                context += f"    Question: {resp.question}\n"
                context += f"    Response: {resp.raw_response}\n"

                if resp.flag:
                    context += f"    Flag: {resp.flag}\n"

                if resp.metadata:
                    context += f"    Metadata: {resp.metadata}\n"

                context += "\n"

        # Add any notable patterns from conversation
        context += "\n**Conversation patterns:**\n"

        # Check for repetition
        user_messages = [m.content for m in state.messages if m.role == "user"]
        if self._detect_repetition(user_messages):
            context += "- User repeated questions or statements during conversation\n"

        # Check for confusion markers
        confusion_count = sum(
            1 for msg in user_messages
            if any(marker in msg.lower() for marker in ["confused", "don't know", "can't remember", "forgot"])
        )
        if confusion_count > 2:
            context += f"- User expressed confusion or memory difficulty {confusion_count} times\n"

        context += "\n**Task:** Provide plain-language, non-diagnostic insights for each domain, overall summary, and recommendations.\n"

        return context

    def _detect_repetition(self, messages: List[str]) -> bool:
        """Detect if user repeated similar messages."""
        if len(messages) < 3:
            return False

        # Simple similarity check
        for i in range(len(messages) - 1):
            for j in range(i + 1, len(messages)):
                if self._similarity(messages[i], messages[j]) > 0.7:
                    return True

        return False

    def _similarity(self, text1: str, text2: str) -> float:
        """Calculate simple similarity between texts."""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())

        if not words1 or not words2:
            return 0.0

        intersection = words1.intersection(words2)
        union = words1.union(words2)

        return len(intersection) / len(union)

    def _parse_evaluation_response(
        self,
        session_id: str,
        llm_response: str,
        domain_responses: Dict[str, List[ACEResponse]]
    ) -> EvaluationResult:
        """Parse LLM evaluation response into structured result."""

        # Simple parsing - in production, you might use more structured output
        lines = llm_response.split('\n')

        domain_insights = {}
        current_domain = None
        current_insight = []

        recommendations = []
        concerning_flags = []

        # Extract domain insights
        for line in lines:
            line_stripped = line.strip()

            # Check if this is a domain header
            if line_stripped.lower().startswith(('orientation:', 'recall:', 'memory:', 'fluency:', 'retrograde:', 'anterograde:')):
                # Save previous domain
                if current_domain and current_insight:
                    domain_insights[current_domain] = ' '.join(current_insight)

                # Start new domain
                current_domain = line_stripped.split(':')[0].strip()
                insight_text = ':'.join(line_stripped.split(':')[1:]).strip()
                current_insight = [insight_text] if insight_text else []

            elif current_domain and line_stripped:
                if not line_stripped.startswith(('**', '#', '-')):
                    current_insight.append(line_stripped)

        # Save last domain
        if current_domain and current_insight:
            domain_insights[current_domain] = ' '.join(current_insight)

        # Extract recommendations (look for recommendation section)
        in_recommendations = False
        for line in lines:
            if 'recommendation' in line.lower():
                in_recommendations = True
                continue

            if in_recommendations and line.strip().startswith(('-', '•', '*')):
                rec = line.strip().lstrip('-•* ')
                if rec:
                    recommendations.append(rec)

        # Extract concerning flags from ACE responses
        for domain, responses in domain_responses.items():
            for resp in responses:
                if resp.flag:
                    concerning_flags.append(f"{domain}: {resp.flag}")

        # Overall summary (first paragraph usually)
        summary_lines = []
        for line in lines[:10]:  # Check first 10 lines
            if line.strip() and not line.strip().startswith(('**', '#', 'Domain', 'Orientation', 'Memory', 'Fluency')):
                summary_lines.append(line.strip())
                if len(summary_lines) >= 3:
                    break

        overall_summary = ' '.join(summary_lines) if summary_lines else llm_response[:200]

        return EvaluationResult(
            session_id=session_id,
            domain_insights=domain_insights,
            overall_summary=overall_summary,
            recommendations=recommendations if recommendations else [
                "Continue regular friendly conversations to monitor over time",
                "If concerns persist, consider speaking with a healthcare provider"
            ],
            concerning_flags=concerning_flags,
            disclaimer=config.DISCLAIMER
        )
