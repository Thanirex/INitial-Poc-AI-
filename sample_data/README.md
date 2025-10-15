# Sample Data

This directory contains example files to help understand the system's data structures and outputs.

## Files

### example_session.json
A complete example of a saved session showing:
- Conversation flow between user and assistant
- ACE-III screening items naturally woven into dialogue
- Session state tracking (registration words, turns, etc.)
- Metadata and timestamps

**How it works:**
1. Companion starts with greeting
2. User mentions forgetting paths (trigger detected)
3. ACE agent asks registration question naturally
4. Conversation continues seamlessly
5. Another trigger leads to orientation question
6. All tracked in session state

### example_evaluation.txt
Sample output when user types `/results`, showing:
- Domain-by-domain cognitive insights
- Plain-language observations (no scores)
- Recommendations
- Mandatory disclaimer

**Note:** Actual evaluations are generated dynamically by the Evaluation Agent based on session data.

## Using Sample Data

### Loading Sample Session
```python
from session_manager import SessionManager

mgr = SessionManager()
session = mgr.load_session("example-session-001")

print(f"Messages: {len(session.messages)}")
print(f"ACE items: {len(session.ace_responses)}")
```

### Testing with Sample Data
Sample data is used in test suite for consistency:
```bash
pytest tests/test_session_manager.py -v
```

## Data Privacy

Real session files are stored in `../session_logs/` (git-ignored).

Sample files here are fictional and contain no real user data.
