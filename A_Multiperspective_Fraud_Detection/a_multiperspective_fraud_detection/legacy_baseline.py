"""Reproduce the old ungrouped ML path without touching the database or Results.csv."""

import time
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier, ExtraTreeClassifier
from sklearn.ensemble import VotingClassifier
from sklearn.metrics import accuracy_score
from Service_Provider.features import DATA, ROOT

rows = []
for seed in range(3):
    np.random.seed(seed)
    start = time.perf_counter()
    d = pd.read_csv(DATA)
    cv = CountVectorizer()
    x, t, y, z = train_test_split(cv.fit_transform(d.Order_ID), d.Label, test_size=0.2)
    models = list(
        zip(
            ["NB", "SVM", "LR", "DT"],
            [
                MultinomialNB(),
                LinearSVC(),
                LogisticRegression(random_state=0),
                DecisionTreeClassifier(),
            ],
        )
    )
    row = dict(seed=seed)
    for name, model in models + [("Voting", VotingClassifier(models))]:
        row[name] = accuracy_score(z, model.fit(x, y).predict(t))
    model.predict(cv.transform([d.Order_ID[0]]).toarray())
    row["ms"] = (time.perf_counter() - start) * 1000
    row["ExtraTree"] = ExtraTreeClassifier().fit(x, y).score(t, z)
    rows.append(row)
print(pd.DataFrame(rows))
pd.DataFrame(rows).to_csv(ROOT / "results" / "legacy.csv", index=False)
