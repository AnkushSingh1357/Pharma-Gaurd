import sys
from pathlib import Path

# Add shared to path
_shared = Path(__file__).resolve().parents[2] / "shared"
_app = Path(__file__).resolve().parents[1]
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))
if str(_app) not in sys.path:
    sys.path.insert(0, str(_app))

# We use the real routing LLM via the mock or actual integration
from app.integrations.llm import get_routing_llm
from app.services.intent_classifier import IntentClassifier

def main():
    print("Testing Pre-RAG Intent Classifier...")
    
    routing_llm = get_routing_llm()
    classifier = IntentClassifier(routing_llm)
    
    test_cases = [
        "hi",
        "Hello! How are you doing today?",
        "who are you?",
        "Write a python script to sort an array",
        "Who won the superbowl last year?",
        "What is the recommended dose for DRUG-A?",
        "Tell me about the side effects of Aspirin."
    ]
    
    for case in test_cases:
        print(f"\nQ: {case}")
        intent = classifier.classify(case)
        print(f"Intent: {intent}")
        print("-" * 50)

if __name__ == "__main__":
    main()
