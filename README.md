# AI Companion - Agentic Conversational Screening System

An empathetic AI companion for elderly people that conducts discreet cognitive screening using ACE-III elements through natural conversation. Built with LangGraph orchestration and Groq LLM API.

## Overview

This system implements a friendly, conversational AI companion that:

- Engages in warm, natural conversations with older adults
- Invisibly weaves ACE-III cognitive screening items into dialogue
- Provides non-diagnostic cognitive insights on request
- Maintains complete privacy and session logging

**IMPORTANT DISCLAIMER:** This system is NOT a medical device and does NOT diagnose dementia or any medical condition. All insights are informational only. Consult qualified healthcare professionals for medical advice.

## Features

### Multi-Agent Architecture

1. **Reasoning Agent** - Main conversational companion
   - Warm, empathetic dialogue
   - Open-ended questions about daily life, memories, hobbies
   - Natural language with elder-friendly tone

2. **Transition Agent** - Invisible hand-off coordinator
   - Detects context-appropriate moments for screening
   - Routes to ACE-III agent seamlessly
   - Never reveals testing intent

3. **ACE-III Agent** - Screening specialist
   - Conducts orientation, memory, recall, fluency assessments
   - Weaves questions into natural conversation
   - Limited to 3 items per session (configurable)

4. **Evaluation Agent** - Insight generator
   - Triggered only by explicit `/results` command
   - Provides plain-language cognitive insights by domain
   - No numeric scores or diagnoses

### ACE-III Domains Covered

- **Orientation**: Time (day, date, month, year, season) and place (location, country)
- **Registration/Recall**: 3-word memory test (lemon, key, ball)
- **Anterograde Memory**: Name and address learning (Harry Barnes, 73 Orchard Close, Kingsbridge)
- **Retrograde Memory**: Well-known factual questions
- **Fluency**: Letter (P) and category (animals) word generation

### Safety Features

- Non-diagnostic disclaimer on all outputs
- No numeric ACE-III scores displayed
- Configurable screening frequency limits
- Session-based ephemeral logging
- Privacy-first design (no PII storage)

## Project Structure

```
letsgo/
├── agents/                  # Agent implementations
│   ├── __init__.py
│   ├── reasoning_agent.py  # Main conversational agent
│   ├── transition_agent.py # Screening trigger detection
│   ├── ace_agent.py        # ACE-III screening conductor
│   └── evaluation_agent.py # Cognitive insights generator
├── tests/                   # Comprehensive test suite
│   ├── __init__.py
│   ├── test_models.py
│   ├── test_session_manager.py
│   └── test_agents.py
├── session_logs/            # Session persistence (git-ignored)
├── sample_data/             # Example sessions and outputs
├── app.py                   # Streamlit UI
├── graph.py                 # LangGraph orchestration
├── models.py                # Pydantic data models
├── config.py                # Configuration management
├── session_manager.py       # Session persistence
├── requirements.txt         # Python dependencies
├── .env.example             # Environment template
├── .gitignore
├── pytest.ini
└── README.md
```

## Installation

### Prerequisites

- Python 3.9+
- Groq API key ([Get one here](https://console.groq.com))

### Setup Steps

1. **Clone or download this repository**

2. **Create virtual environment**
   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # Mac/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   # Copy the example file
   cp .env.example .env

   # Edit .env and add your Groq API key
   GROQ_API_KEY=your_actual_api_key_here
   ```

5. **Verify installation**
   ```bash
   python -c "import config; config.validate_config(); print('Configuration valid!')"
   ```

## Usage

### Running the Streamlit UI

```bash
streamlit run app.py
```

The UI will open in your browser at `http://localhost:8501`

**Features:**
- Large text and buttons for accessibility
- Simple, clean interface
- Chat history display
- Session management in sidebar
- Type `/results` to view cognitive insights

### Using Programmatically

```python
import asyncio
from config import GROQ_API_KEY, GROQ_MODEL
from models import SessionState
from graph import CompanionGraph
from session_manager import SessionManager

async def main():
    # Initialize
    graph = CompanionGraph(groq_api_key=GROQ_API_KEY, model=GROQ_MODEL)
    session_mgr = SessionManager()
    session = session_mgr.create_session()

    # Process messages
    response = await graph.process_message(session, "Hello! How are you?")
    print(f"Companion: {response}")

    # Save session
    session_mgr.save_session(session)

asyncio.run(main())
```

### Commands

- **Normal chat**: Just type naturally
- **`/results`**: Trigger evaluation and view cognitive insights

## Configuration

Edit `.env` to customize behavior:

```bash
# API Configuration
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.3-70b-versatile

# Screening Constraints
MAX_ACE_ITEMS_PER_SESSION=3         # Max ACE questions per conversation
MIN_DAYS_BETWEEN_SCREENING=7        # Days between screening sessions
FLUENCY_TASK_DURATION_SECONDS=30    # Duration for fluency tasks
RECALL_DELAY_TURNS=7                # Turns to wait before recall

# Logging
LOG_LEVEL=INFO
SESSION_LOG_DIR=./session_logs
```

## Testing

Run the comprehensive test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_agents.py

# Run verbose
pytest -v
```

**Test Coverage:**
- Models and data structures
- Session management and persistence
- All agent behaviors and routing
- ACE-III scoring logic
- Trigger detection

## Architecture Details

### LangGraph Orchestration Flow

```
User Input
    ↓
Check Command (/results?)
    ↓
[If /results] → Evaluation Agent → End
[If normal]   → Reasoning Agent
                      ↓
            Check for triggers?
                      ↓
            [If triggered] → Transition Agent
                                    ↓
                            Should screen?
                                    ↓
                            [If yes] → ACE-III Agent
                                            ↓
                                    Track response
                                            ↓
                                    Resume Reasoning
```

### State Management

Sessions are tracked using `SessionState` model:
- Full conversation history
- ACE-III responses with metadata
- Screening constraints and timing
- Registration/recall tracking
- Fluency task state

### Agent Prompts

Each agent has specialized system prompts:
- **Reasoning**: Warm companion personality
- **Transition**: Silent decision-maker with context matching
- **ACE-III**: Natural question framing without revealing tests
- **Evaluation**: Non-diagnostic insight generation

### Privacy & Security

- **No PII storage**: Sessions stored with UUID, no names/identifiers
- **Ephemeral sessions**: Stored locally in `session_logs/`
- **Environment variables**: API keys never committed
- **Disclaimer**: Always displayed and included in outputs

## Extending the System

### Adding New ACE Domains

1. Add domain configuration in `config.py`
2. Implement domain logic in `agents/ace_agent.py`
3. Update evaluation in `agents/evaluation_agent.py`
4. Add tests in `tests/test_agents.py`

### Adding Encrypted Storage

To add encrypted long-term storage:

1. Install: `pip install cryptography`
2. Create encryption module and integrate with `session_manager.py`

### Custom Transition Triggers

Edit `TRANSITION_TRIGGERS` in `config.py` to add custom keywords and phrases.

## Troubleshooting

**Issue: "GROQ_API_KEY not found"**
- Ensure `.env` file exists in project root with `GROQ_API_KEY=gsk_...`

**Issue: Tests failing**
- Install test dependencies: `pip install pytest pytest-asyncio pytest-cov`

**Issue: Streamlit not responding**
- Check port 8501 is available or try: `streamlit run app.py --server.port=8502`

## Ethical Considerations

**Medical Use**: This system is NOT approved for clinical diagnosis.

**Informed Consent**: Users should know they are interacting with an AI system.

**Data Privacy**: No session data should be shared without consent.

**Professional Oversight**: Results should be reviewed by healthcare professionals.

## References

- ACE-III Assessment: Hsieh et al., 2013
- LangGraph: [LangChain Documentation](https://python.langchain.com/docs/langgraph)
- Groq: [Groq Documentation](https://console.groq.com/docs)

---

**Built with LangGraph + Groq | Proof of Concept | Not for Clinical Use**
