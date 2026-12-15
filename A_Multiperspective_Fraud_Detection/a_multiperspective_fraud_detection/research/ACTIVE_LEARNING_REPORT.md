# Active learning

Five simulated trials used seeds 0 through 4. Each began with 200 randomly chosen training IDs and all rows for those IDs. Logistic regression and its encoder were fitted on that seed sample. Each policy requested 100 more rows from the remaining training pool. Random selection was uniform without replacement. Uncertainty selected scores nearest 0.5. Each arm refit from scratch and used the same independent test groups. Existing CSV labels acted as a simulated oracle.

Mean F1 was 0.4453 random and 0.4193 uncertainty. There is no evidence of advantage here. See [individual trials](../results/2/oracle.csv). Live prioritization also considers disagreement, unusual observations, low support and proximity to the decision threshold. No human labels were collected. Only latest evidence-backed binary reviews with new order IDs can enter feedback training.
