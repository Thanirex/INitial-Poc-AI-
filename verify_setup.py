"""Verification script to check if the system is properly set up."""
import sys
from pathlib import Path

def check_dependencies():
    """Check if all required packages are installed."""
    print("Checking dependencies...")
    required = [
        'langgraph',
        'langchain',
        'langchain_groq',
        'groq',
        'streamlit',
        'dotenv',
        'pydantic',
        'pytest'
    ]

    missing = []
    for package in required:
        try:
            __import__(package)
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} - NOT FOUND")
            missing.append(package)

    return len(missing) == 0, missing


def check_config():
    """Check if configuration is valid."""
    print("\nChecking configuration...")
    try:
        import config
        config.validate_config()
        print(f"  ✓ GROQ_API_KEY is set")
        print(f"  ✓ Model: {config.GROQ_MODEL}")
        print(f"  ✓ Max ACE items per session: {config.MAX_ACE_ITEMS_PER_SESSION}")
        return True
    except Exception as e:
        print(f"  ✗ Configuration error: {e}")
        return False


def check_directories():
    """Check if required directories exist."""
    print("\nChecking directories...")
    dirs = [
        Path("agents"),
        Path("tests"),
        Path("session_logs"),
        Path("sample_data")
    ]

    all_exist = True
    for dir_path in dirs:
        if dir_path.exists():
            print(f"  ✓ {dir_path}")
        else:
            print(f"  ✗ {dir_path} - NOT FOUND")
            all_exist = False

    return all_exist


def check_files():
    """Check if key files exist."""
    print("\nChecking key files...")
    files = [
        "config.py",
        "models.py",
        "graph.py",
        "session_manager.py",
        "app.py",
        "requirements.txt",
        ".env.example",
        "README.md"
    ]

    all_exist = True
    for file_name in files:
        file_path = Path(file_name)
        if file_path.exists():
            print(f"  ✓ {file_name}")
        else:
            print(f"  ✗ {file_name} - NOT FOUND")
            all_exist = False

    return all_exist


def test_imports():
    """Test importing core modules."""
    print("\nTesting imports...")
    try:
        from models import SessionState, Message, ACEResponse
        print("  ✓ models")

        from session_manager import SessionManager
        print("  ✓ session_manager")

        from agents import ReasoningAgent, TransitionAgent, ACEAgent, EvaluationAgent
        print("  ✓ agents")

        from graph import CompanionGraph
        print("  ✓ graph")

        return True
    except Exception as e:
        print(f"  ✗ Import error: {e}")
        return False


def main():
    """Run all verification checks."""
    print("=" * 60)
    print("AI Companion System - Setup Verification")
    print("=" * 60)

    results = []

    # Check dependencies
    deps_ok, missing = check_dependencies()
    results.append(("Dependencies", deps_ok))
    if not deps_ok:
        print(f"\n  Install missing packages: pip install {' '.join(missing)}")

    # Check directories
    dirs_ok = check_directories()
    results.append(("Directories", dirs_ok))

    # Check files
    files_ok = check_files()
    results.append(("Files", files_ok))

    # Test imports
    if deps_ok:
        imports_ok = test_imports()
        results.append(("Imports", imports_ok))

    # Check configuration
    if deps_ok:
        config_ok = check_config()
        results.append(("Configuration", config_ok))

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    all_passed = all(result[1] for result in results)

    for check_name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{check_name:20} {status}")

    print("=" * 60)

    if all_passed:
        print("\n✓ All checks passed! System is ready to use.")
        print("\nNext steps:")
        print("  1. Ensure .env file exists with GROQ_API_KEY")
        print("  2. Run the app: streamlit run app.py")
        print("  3. Run tests: pytest")
        return 0
    else:
        print("\n✗ Some checks failed. Please review errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
