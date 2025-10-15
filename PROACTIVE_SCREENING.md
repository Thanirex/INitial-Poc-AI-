# Proactive Screening Feature

## Overview
The AI Companion now implements **proactive screening** to ensure that ACE-III assessment questions are asked within typical 10-minute conversation sessions, even when users don't naturally trigger assessment keywords.

## Implementation Details

### Key Components Modified

#### 1. `agents/reasoning_agent.py`
Added `should_force_proactive_screening()` method that implements time-based triggers:

```python
def should_force_proactive_screening(self, state: SessionState) -> bool:
    """Check if we should proactively trigger screening even without keywords.

    This ensures assessments happen within the typical 10-minute session.
    """
    turn_number = state.get_turn_number()

    # Don't force if we've already hit max items
    if not state.can_do_screening(...):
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
```

**Also updated:**
- Reduced trigger checking frequency from every 3 turns to every 2 turns in `should_check_for_triggers()`

#### 2. `graph.py`
Updated `_reasoning_node()` to prioritize proactive screening over keyword-based triggers:

```python
# Check if we should look for transition triggers
if self.reasoning_agent.should_check_for_triggers(session):
    # First check for proactive screening (time-based)
    should_force = self.reasoning_agent.should_force_proactive_screening(session)

    if should_force:
        # Force proactive screening
        state["next_agent"] = "check_transition"
    else:
        # Check for trigger keywords
        has_trigger = self.reasoning_agent.detect_trigger_keywords(user_input)
        state["next_agent"] = "check_transition" if has_trigger else "end"
```

Updated `_ace_screening_node()` to track when ACE questions are asked:

```python
# Update trigger tracking for proactive screening
session.last_trigger_turn = session.get_turn_number()
session.trigger_count += 1
```

#### 3. `models.py`
Already has the necessary state tracking:
- `last_trigger_turn`: Tracks the turn number when the last ACE question was asked
- `ace_items_asked`: Counts total ACE items asked in the session
- `trigger_count`: Total number of transitions to ACE screening

## Timing Logic

### Typical Session Flow (10 minutes ≈ 15-20 exchanges)

| Turn | ACE Items Asked | Action |
|------|----------------|--------|
| 1-4  | 0 | Normal conversation only |
| 5    | 0 | **First proactive ACE question triggered** |
| 6-9  | 1 | Normal conversation (2-turn cooldown between checks) |
| 10   | 1 | **Second proactive ACE question triggered** (5 turns after first) |
| 11-13| 2 | Normal conversation |
| 14   | 2 | **Third proactive ACE question triggered** (4 turns after second) |
| 15+  | 3 | Max items reached, no more ACE questions |

### Proactive Trigger Rules

1. **First ACE Item** (if none asked yet):
   - Triggers at turn 5 or later
   - Ensures at least one assessment early in the conversation

2. **Second ACE Item** (if 1 item asked):
   - Triggers 5+ turns after the first item
   - Typically around turn 10

3. **Third ACE Item** (if 2 items asked):
   - Triggers 4+ turns after the second item
   - Typically around turn 14
   - Final item before hitting MAX_ACE_ITEMS_PER_SESSION (default: 3)

### Additional Safeguards

- **Cooldown period**: Minimum 2 turns between trigger checks (prevents rapid-fire questioning)
- **Max items limit**: Stops at `MAX_ACE_ITEMS_PER_SESSION` (default: 3)
- **Min days between sessions**: Respects `MIN_DAYS_BETWEEN_SCREENING` (default: 7 days)
- **Keyword triggers still work**: If user mentions memory-related keywords, ACE questions can trigger earlier

## Benefits

1. **Guarantees Assessment Coverage**: Even if users don't mention memory-related keywords, they'll still receive 3 ACE assessments within a typical session

2. **Natural Pacing**: The 5-6 exchange cadence feels natural and not intrusive

3. **Respects User Experience**: Still maintains conversational flow, with the transition agent ensuring contextually appropriate domain selection

4. **Flexible**: If keywords trigger earlier assessments, the proactive logic adjusts timing accordingly

## Configuration

To adjust proactive screening behavior, modify these values in `config.py`:

```python
MAX_ACE_ITEMS_PER_SESSION = 3  # Maximum ACE questions per session
MIN_DAYS_BETWEEN_SCREENING = 7  # Minimum days between screening sessions
```

To adjust proactive trigger timing, modify the turn numbers in `agents/reasoning_agent.py`:
- First trigger: Change `turn_number >= 5`
- Second trigger: Change `(turn_number - state.last_trigger_turn) >= 5`
- Third trigger: Change `(turn_number - state.last_trigger_turn) >= 4`

## Testing

To test proactive screening:

1. Start a new conversation session
2. Have normal conversation without mentioning memory/date/name keywords
3. Observe ACE questions appearing around turns 5, 10, and 14
4. Verify that after 3 ACE items, no more assessments occur

Example test conversation:
- Turn 1: "Hello, how are you?"
- Turn 2: "I'm doing well, went for a walk today"
- Turn 3: "Just around the neighborhood"
- Turn 4: "Yes, the weather was nice"
- **Turn 5: ACE Question #1 appears (proactive)**
- Turn 6-9: Continue conversation...
- **Turn 10: ACE Question #2 appears (proactive)**
- Turn 11-13: Continue conversation...
- **Turn 14: ACE Question #3 appears (proactive)**
- Turn 15+: No more ACE questions (max reached)

## Implementation Status

✅ Proactive screening logic implemented
✅ Turn tracking properly updated when ACE questions asked
✅ Priority ordering: proactive checks before keyword checks
✅ State tracking for last_trigger_turn and ace_items_asked
✅ Cooldown period between checks
✅ Max items constraint respected

**Status**: Ready for testing and deployment
