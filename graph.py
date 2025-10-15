"""LangGraph orchestration for AI Companion system."""
from typing import Annotated, Literal, TypedDict, Optional
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_groq import ChatGroq
import config
from models import SessionState, Message
from agents import ReasoningAgent, TransitionAgent, ACEAgent, EvaluationAgent


class GraphState(TypedDict):
    """State for the conversation graph."""
    session: SessionState
    current_input: str
    current_response: str
    next_agent: str
    pending_ace_domain: Optional[str]
    pending_ace_segue: Optional[str]
    should_evaluate: bool


class CompanionGraph:
    """LangGraph orchestration for the AI Companion."""

    def __init__(self, groq_api_key: str, model: str = None):
        """Initialize the companion graph."""
        self.llm = ChatGroq(
            api_key=groq_api_key,
            model_name=model or config.GROQ_MODEL,
            temperature=0.7,
            max_retries=3
        )

        # Initialize agents
        self.reasoning_agent = ReasoningAgent(self.llm)
        self.transition_agent = TransitionAgent(self.llm)
        self.ace_agent = ACEAgent(self.llm)
        self.evaluation_agent = EvaluationAgent(self.llm)

        # Build graph
        self.graph = self._build_graph()

    def _build_graph(self) -> StateGraph:
        """Build the LangGraph state graph."""
        workflow = StateGraph(GraphState)

        # Add nodes
        workflow.add_node("check_command", self._check_command_node)
        workflow.add_node("reasoning", self._reasoning_node)
        workflow.add_node("check_transition", self._check_transition_node)
        workflow.add_node("ace_screening", self._ace_screening_node)
        workflow.add_node("evaluation", self._evaluation_node)

        # Set entry point
        workflow.set_entry_point("check_command")

        # Add edges
        workflow.add_conditional_edges(
            "check_command",
            self._route_from_command,
            {
                "evaluate": "evaluation",
                "continue": "reasoning"
            }
        )

        workflow.add_conditional_edges(
            "reasoning",
            self._route_from_reasoning,
            {
                "check_transition": "check_transition",
                "end": END
            }
        )

        workflow.add_conditional_edges(
            "check_transition",
            self._route_from_transition,
            {
                "ace_screening": "ace_screening",
                "end": END
            }
        )

        workflow.add_edge("ace_screening", END)
        workflow.add_edge("evaluation", END)

        return workflow.compile(checkpointer=MemorySaver())

    # Node implementations

    async def _check_command_node(self, state: GraphState) -> GraphState:
        """Check if user input contains a command like /results."""
        user_input = state["current_input"].strip()

        if user_input.lower() == "/results":
            state["should_evaluate"] = True
            state["next_agent"] = "evaluation"
        else:
            state["should_evaluate"] = False
            state["next_agent"] = "reasoning"

        return state

    async def _reasoning_node(self, state: GraphState) -> GraphState:
        """Main reasoning/conversation node."""
        session = state["session"]
        user_input = state["current_input"]

        # Add user message to session
        session.add_message("user", user_input)

        # Generate response
        response = await self.reasoning_agent.generate_response(session, user_input)

        state["current_response"] = response
        state["session"] = session

        # Check if we should look for transition triggers
        will_transition = False
        if self.reasoning_agent.should_check_for_triggers(session):
            # First check for proactive screening (time-based)
            should_force = self.reasoning_agent.should_force_proactive_screening(session)

            if should_force:
                # Force proactive screening
                will_transition = True
                state["next_agent"] = "check_transition"
            else:
                # Check for trigger keywords
                has_trigger = self.reasoning_agent.detect_trigger_keywords(user_input)
                if has_trigger:
                    will_transition = True
                    state["next_agent"] = "check_transition"
                else:
                    state["next_agent"] = "end"
        else:
            state["next_agent"] = "end"

        # Only add reasoning response if we're NOT transitioning to ACE
        # (ACE will add its own response)
        if not will_transition:
            session.add_message("assistant", response, agent_type="reasoning")

        return state

    async def _check_transition_node(self, state: GraphState) -> GraphState:
        """Check if we should transition to ACE-III screening."""
        session = state["session"]
        user_input = state["current_input"]

        # Get recent conversation context
        recent_messages = session.messages[-5:] if len(session.messages) > 5 else session.messages
        context = "\n".join([f"{m.role}: {m.content}" for m in recent_messages])

        # Decide if we should transition
        should_transition, domain, segue = await self.transition_agent.should_transition(
            session,
            user_input,
            context
        )

        if should_transition and domain:
            state["pending_ace_domain"] = domain
            state["pending_ace_segue"] = segue
            state["next_agent"] = "ace_screening"
        else:
            state["next_agent"] = "end"

        return state

    async def _ace_screening_node(self, state: GraphState) -> GraphState:
        """Conduct ACE-III screening."""
        session = state["session"]
        domain = state["pending_ace_domain"]
        segue = state["pending_ace_segue"]

        # Generate ACE-III question
        ace_question = await self.ace_agent.ask_question(session, domain, segue)

        # Add to session
        session.add_message("assistant", ace_question, agent_type="ace_iii")

        # Update trigger tracking for proactive screening
        session.last_trigger_turn = session.get_turn_number()
        session.trigger_count += 1

        state["current_response"] = ace_question
        state["session"] = session
        state["next_agent"] = "end"

        return state

    async def _evaluation_node(self, state: GraphState) -> GraphState:
        """Run evaluation on the session."""
        session = state["session"]

        # Generate evaluation
        evaluation = await self.evaluation_agent.evaluate_session(session)

        # Format evaluation response
        response = self._format_evaluation(evaluation)

        # Add to session
        session.add_message("assistant", response, agent_type="evaluation")

        state["current_response"] = response
        state["session"] = session
        state["next_agent"] = "end"

        return state

    # Routing functions

    def _route_from_command(self, state: GraphState) -> str:
        """Route based on command check."""
        return "evaluate" if state["should_evaluate"] else "continue"

    def _route_from_reasoning(self, state: GraphState) -> str:
        """Route after reasoning node."""
        next_agent = state.get("next_agent", "end")
        return next_agent if next_agent in ["check_transition"] else "end"

    def _route_from_transition(self, state: GraphState) -> str:
        """Route after transition check."""
        next_agent = state.get("next_agent", "end")
        return next_agent if next_agent == "ace_screening" else "end"

    # Helper methods

    def _format_evaluation(self, evaluation) -> str:
        """Format evaluation result as user-friendly text."""
        output = ["**Cognitive Insights Summary**\n"]

        # Overall summary
        output.append(f"{evaluation.overall_summary}\n")

        # Domain insights
        if evaluation.domain_insights:
            output.append("\n**Detailed Insights:**\n")
            for domain, insight in evaluation.domain_insights.items():
                output.append(f"**{domain.title()}:** {insight}\n")

        # Recommendations
        if evaluation.recommendations:
            output.append("\n**Recommendations:**")
            for rec in evaluation.recommendations:
                output.append(f"- {rec}")
            output.append("")

        # Disclaimer
        output.append(f"\n{evaluation.disclaimer}")

        return "\n".join(output)

    # Public interface

    async def process_message(self, session: SessionState, user_input: str) -> tuple[str, Optional[str]]:
        """Process a user message through the graph.

        Returns:
            tuple: (response_text, ace_domain if ACE question was asked else None)
        """
        # Initialize graph state
        graph_state: GraphState = {
            "session": session,
            "current_input": user_input,
            "current_response": "",
            "next_agent": "reasoning",
            "pending_ace_domain": None,
            "pending_ace_segue": None,
            "should_evaluate": False
        }

        # Run graph
        config_dict = {"configurable": {"thread_id": session.session_id}}
        result = await self.graph.ainvoke(graph_state, config_dict)

        # Return response and domain (if an ACE question was asked)
        ace_domain = result.get("pending_ace_domain") if result["next_agent"] == "end" and result.get("pending_ace_domain") else None
        return result["current_response"], ace_domain

    async def process_ace_response(
        self,
        session: SessionState,
        user_response: str,
        last_ace_question: str,
        domain: str
    ) -> str:
        """Process a user's response to an ACE-III question."""
        # Add user's ACE response to session
        session.add_message("user", user_response)

        # Process the ACE response
        ace_response = await self.ace_agent.process_response(
            session,
            domain,
            user_response,
            last_ace_question
        )

        # Store the ACE response
        session.add_ace_response(ace_response)

        # Resume normal conversation
        resume_response = await self.reasoning_agent.resume_conversation(session)
        session.add_message("assistant", resume_response, agent_type="reasoning")

        return resume_response
