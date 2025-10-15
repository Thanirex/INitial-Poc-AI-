"""Configuration management for the AI Companion system."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API Configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# Available Groq models for testing
AVAILABLE_GROQ_MODELS = {
    "llama-3.3-70b-versatile": "Llama 3.3 70B (Default - Best overall)",
    "llama-3.1-70b-versatile": "Llama 3.1 70B (Previous generation)",
    "llama-3.1-8b-instant": "Llama 3.1 8B (Faster, lighter)",
    "mixtral-8x7b-32768": "Mixtral 8x7B (Good reasoning)",
    "gemma2-9b-it": "Gemma 2 9B (Google model)",
    "llama3-70b-8192": "Llama 3 70B (Earlier version)",
    "llama3-8b-8192": "Llama 3 8B (Faster)",
}

# Session Configuration
MAX_ACE_ITEMS_PER_SESSION = int(os.getenv("MAX_ACE_ITEMS_PER_SESSION", "3"))
MIN_DAYS_BETWEEN_SCREENING = int(os.getenv("MIN_DAYS_BETWEEN_SCREENING", "7"))
FLUENCY_TASK_DURATION_SECONDS = int(os.getenv("FLUENCY_TASK_DURATION_SECONDS", "30"))
RECALL_DELAY_TURNS = int(os.getenv("RECALL_DELAY_TURNS", "7"))

# Logging Configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
SESSION_LOG_DIR = Path(os.getenv("SESSION_LOG_DIR", "./session_logs"))
SESSION_LOG_DIR.mkdir(exist_ok=True)

# ACE-III Configuration
ACE_III_REGISTRATION_WORDS = ["lemon", "key", "ball"]
ACE_III_NAME_ADDRESS = {
    "name": "Harry Barnes",
    "address": "73 Orchard Close, Kingsbridge"
}

# Transition trigger keywords and phrases
TRANSITION_TRIGGERS = {
    "keywords": [
        "forget", "forgot", "forgotten",
        "lost", "lose", "losing",
        "can't remember", "cannot remember", "don't remember",
        "what day", "which day", "what date", "which date",
        "what year", "which year",
        "what month", "which month",
        "when is", "when was",
        "memory", "memories",
        "confused", "confusion"
    ],
    "phrases": [
        "I keep forgetting",
        "I always forget",
        "do you remember when",
        "what's the date",
        "I don't know",
        "can't recall",
        "slips my mind"
    ]
}

# Legal disclaimer
DISCLAIMER = """
⚠️ **IMPORTANT DISCLAIMER**

This system is NOT a medical device and does NOT diagnose dementia or any medical condition.
The insights provided are for informational purposes only and should not be considered medical advice.
If you have concerns about cognitive health, please consult a qualified healthcare professional.
"""

def validate_config():
    """Validate required configuration."""
    if not GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY not found. Please set it in .env file or environment variables."
        )
    return True
