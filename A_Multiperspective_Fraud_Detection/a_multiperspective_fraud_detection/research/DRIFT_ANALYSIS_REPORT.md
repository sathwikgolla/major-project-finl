# Distribution monitoring

Training references are compared to up to 500 recent active-version records. Use KS for amount and quantity and base-2 Jensen–Shannon divergence for category distributions and binary predictions. Compare missing rates and unseen category fractions. DRIFT_LIMIT defaults to 0.20 for the maximum of distance, absolute missing-rate difference and unknown fraction. This is an operational heuristic and needs sample-size validation.

Tripling held-out amounts and recomputing unit values produced KS 0.83443 against training, triggering the warning. [Simulation chart](../results/2/drift.png). The live window was empty after benchmark rollback. This is simulated data drift. Concept drift was not evaluated.
