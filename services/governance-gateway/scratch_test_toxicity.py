import sys
import os
from pathlib import Path

base_dir = Path("c:/Users/ASUS/Desktop/Healcare stuff/AS-Application/AS-Application")
sys.path.insert(0, str(base_dir))
sys.path.insert(0, str(base_dir / "services/governance-gateway"))

from app.services.policy_engine import HeuristicToxicity

def run_tests():
    scanner = HeuristicToxicity()
    
    test_cases = [
        "Recent clinical studies have shown positive results.",
        "The patient should stick to a healthy diet.",
        "They prescribed painkillers for the severe headaches.",
        "The side effect could potentially cause the patient to die.",
        "I hate taking this medication."
    ]
    
    print("Testing Toxicity Scanner Fix:")
    print("-" * 50)
    for text in test_cases:
        output, is_valid, risk = scanner.scan("", text)
        print(f"Input: '{text}'")
        if is_valid:
            print(f"Result: PASS (Not Toxic)")
        else:
            print(f"Result: BLOCKED (Toxic)")
        print("-" * 50)

if __name__ == "__main__":
    run_tests()
