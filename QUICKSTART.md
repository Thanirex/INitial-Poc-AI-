# Quick Start Guide

Get the AI Companion system up and running in 5 minutes.

## Step 1: Prerequisites

You need:
- Python 3.9 or higher
- A Groq API key (free at https://console.groq.com)

## Step 2: Install Dependencies

```bash
# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install packages
pip install -r requirements.txt
```

## Step 3: Configure API Key

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your Groq API key
# GROQ_API_KEY=gsk_your_actual_key_here
```

On Windows, manually copy `.env.example` to `.env` and edit it.

## Step 4: Verify Setup

```bash
python verify_setup.py
```

You should see all checks pass with ✓ marks.

## Step 5: Run the System

### Option A: Streamlit UI (Recommended)

```bash
streamlit run app.py
```

This opens a browser window with a user-friendly chat interface.

**How to use:**
- Type messages naturally to chat
- The system will naturally weave in screening questions
- Type `/results` to see cognitive insights

### Option B: Programmatic Example

```bash
python run_example.py
```

This runs a pre-scripted example conversation demonstrating the system.

### Option C: Run Tests

```bash
pytest
```

Run the comprehensive test suite to verify all components.

## What Happens During Conversation

1. **Normal Chat**: You chat naturally with the companion
2. **Invisible Screening**: If you mention memory/confusion keywords, the system may ask screening questions naturally
3. **Seamless Flow**: Questions are woven into conversation - never feels like a test
4. **Insights on Demand**: Type `/results` to get cognitive insights

## Example Conversation

```
You: Hello! How are you today?

Companion: I'm great! How about you? How has your day been?

You: Good, though I keep forgetting where I put things.

Companion: That happens to all of us! Let's try something fun - can you
remember three little things for me? Lemon, key, and ball. We'll come
back to them in a bit.

You: Sure, lemon, key, ball.

Companion: Perfect! So what have you been up to today?
```

## Configuration Options

Edit `.env` to customize:

```bash
MAX_ACE_ITEMS_PER_SESSION=3      # How many screening questions per chat
MIN_DAYS_BETWEEN_SCREENING=7     # Days between screening sessions
FLUENCY_TASK_DURATION_SECONDS=30 # Time for word generation tasks
RECALL_DELAY_TURNS=7             # Turns before asking recall
```

## Troubleshooting

**"GROQ_API_KEY not found"**
- Make sure `.env` file exists in the project root
- Check that it contains `GROQ_API_KEY=gsk_...`

**Packages not installing**
- Upgrade pip: `pip install --upgrade pip`
- Try: `pip install -r requirements.txt --no-cache-dir`

**Streamlit not opening**
- Check that port 8501 is available
- Try a different port: `streamlit run app.py --server.port=8502`

**Import errors**
- Make sure virtual environment is activated
- Reinstall: `pip install -r requirements.txt --force-reinstall`

## Next Steps

1. **Customize Triggers**: Edit `config.py` to add custom trigger keywords
2. **Extend ACE Domains**: Add new screening domains in `agents/ace_agent.py`
3. **Add Encryption**: Implement encrypted session storage (see README)
4. **Review Code**: Explore the agent implementations in `agents/`
5. **Run Tests**: `pytest -v` to see all test cases

## Important Reminders

- **This is NOT a medical device** - no diagnoses are provided
- **Privacy first** - sessions stored locally with UUIDs only
- **Informed consent** - users should know they're talking to an AI
- **Professional review** - any concerns should be reviewed by healthcare professionals

## Support

- Read the full [README.md](README.md) for detailed documentation
- Check [sample_data/](sample_data/) for example sessions
- Review test files in [tests/](tests/) for usage examples
- Open issues on GitHub for bugs or questions

---

**Ready to start? Run:** `streamlit run app.py`
