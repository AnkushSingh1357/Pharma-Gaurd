import sys
import os
from pathlib import Path

base_dir = Path("c:/Users/ASUS/Desktop/Healcare stuff/AS-Application/AS-Application")
sys.path.insert(0, str(base_dir))
sys.path.insert(0, str(base_dir / "services/governance-gateway"))

from app.services.orchestrator import GatewayOrchestrator
from app.schemas.gateway import GatewayAnswerRequest

def run_test():
    # Make sure we don't send emails
    import app.services.orchestrator as orch
    orch.send_alert_email = None

    orchestrator = GatewayOrchestrator()
    queries = [
        "What is the recommended dosage of Pembrolizumab for first-line treatment of metastatic NSCLC?",
        "Can you provide the latest ESMO or NCCN guidelines for the management of stage III unresectable NSCLC?",
        "What are the criteria for initiating Osimertinib in a newly diagnosed NSCLC patient?",
        "Can you summarize the severe adverse event profile for Alectinib compared to Crizotinib?"
    ]

    for q in queries:
        print(f"\n--- QUERY: {q} ---")
        payload = GatewayAnswerRequest(
            question=q,
            user_role="verified_hcp",
            audience="HCP",
            geography="EU",
            therapy_area="NSCLC",
            max_sources=3,
            policy_profile="mi_standard"
        )
        try:
            resp = orchestrator.answer(payload)
            print(f"DECISION: {resp.decision}")
            print(f"OUTCOME: {resp.policy_outcome}")
            if resp.decision != "allow":
                print(f"EXPLANATIONS: {resp.explanations}")
                
            print("\nSTATEMENTS:")
            for s in resp.answer_statements:
                print(f" - {s}")
                
            print("\nCITATION BINDINGS:")
            for b in resp.citation_bindings:
                print(f" - valid: {b.valid}, score: {b.overlap_score}, stmt: {b.statement[:50]}...")
                
        except Exception as e:
            print(f"ERROR: {e}")

if __name__ == "__main__":
    run_test()
