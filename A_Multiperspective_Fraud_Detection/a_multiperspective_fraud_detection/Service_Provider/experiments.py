import os, json, hashlib

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")
import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from sklearn import metrics as m
from sklearn.ensemble import (
    ExtraTreesClassifier,
    RandomForestClassifier,
    GradientBoostingClassifier,
    IsolationForest,
    VotingClassifier,
)
from sklearn.svm import LinearSVC, SVC
from sklearn.naive_bayes import GaussianNB, MultinomialNB
from sklearn.tree import DecisionTreeClassifier, ExtraTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression
from sklearn.calibration import calibration_curve
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.dummy import DummyClassifier
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.base import clone
from xgboost import XGBClassifier
from .inference import *

SEED = 42


def metrics(y, p, threshold=0.5, labels=None):
    h = p >= threshold if labels is None else labels
    tn, fp, fn, tp = m.confusion_matrix(y, h, labels=[0, 1]).ravel()
    return dict(
        accuracy=m.accuracy_score(y, h),
        precision=m.precision_score(y, h, zero_division=0),
        recall=m.recall_score(y, h),
        F1=m.f1_score(y, h),
        F2=m.fbeta_score(y, h, beta=2),
        AUC=m.roc_auc_score(y, p),
        AP=m.average_precision_score(y, p),
        MCC=m.matthews_corrcoef(y, h),
        Brier=m.brier_score_loss(y, p),
        logloss=m.log_loss(y, p),
        FPR=fp / (tn + fp),
        FNR=fn / (fn + tp),
        tn=int(tn),
        fp=int(fp),
        fn=int(fn),
        tp=int(tp),
    )


def ann(x, y, v, w, t, out):
    import tensorflow as tf

    tf.keras.utils.set_random_seed(SEED)
    tf.config.experimental.enable_op_determinism()
    net = tf.keras.Sequential(
        [
            tf.keras.Input((x.shape[1],)),
            tf.keras.layers.Dense(32, activation="relu"),
            tf.keras.layers.Dropout(0.3),
            tf.keras.layers.Dense(8, activation="relu"),
            tf.keras.layers.Dense(1, activation="sigmoid"),
        ]
    )
    net.compile("adam", "binary_crossentropy", metrics=["accuracy"])
    history = net.fit(
        x,
        y,
        validation_data=(v, w),
        epochs=40,
        batch_size=64,
        verbose=0,
        callbacks=[
            tf.keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True)
        ],
    ).history
    df = pd.DataFrame(history)
    df.to_csv(out / "learning.csv", index=False)
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    for a, k in zip(ax, ["accuracy", "loss"]):
        df[[k, "val_" + k]].plot(ax=a, xlabel="Epoch (zero based)")
    save(out, "learning")
    net.save(out / "ann.keras")
    return net


def save(out, name):
    plt.tight_layout()
    plt.savefig(out / (name + ".png"), bbox_inches="tight")
    plt.close("all")


def folds(d, n):
    return StratifiedGroupKFold(n, shuffle=True, random_state=SEED).split(
        d, d.Label, d.Order_ID
    )


def split(d):
    tr, te = next(folds(d, 5))
    fit, va = next(folds(d.iloc[tr], 4))
    ca, sel = next(folds(d.iloc[tr[va]], 2))
    parts = [
        d.iloc[i].reset_index(drop=True) for i in (tr[fit], tr[va[ca]], tr[va[sel]], te)
    ]
    assert sum(a.Order_ID.nunique() for a in parts) == d.Order_ID.nunique()
    return parts


def run(out, feedback=()):
    out.mkdir(exist_ok=True, parents=True)
    d = dataset()
    train, cal, val, test = split(d)
    extra = [r for r in feedback if r["Order_ID"] not in set(d.Order_ID)]
    if extra:
        train = pd.concat([train, pd.DataFrame(extra)], ignore_index=True)
    parts = [train, cal, val, test]
    X, C, V, T = map(features, parts)
    y, u, w, q = [a.Label.to_numpy(dtype=int) for a in parts]
    enc = encoder().fit(X)
    x, c, v, t = map(enc.transform, [X, C, V, T])
    lr = LogisticRegression(max_iter=600, random_state=42)
    trees = dict(
        Tree=DecisionTreeClassifier(max_depth=5, random_state=42),
        RandomForest=RandomForestClassifier(
            n_estimators=80, min_samples_leaf=5, random_state=42
        ),
        ExtraTrees=ExtraTreesClassifier(
            n_estimators=80, min_samples_leaf=5, random_state=42
        ),
        GradientBoosting=GradientBoostingClassifier(
            n_estimators=60, max_depth=2, random_state=42
        ),
        XGBoost=XGBClassifier(n_estimators=60, max_depth=3, n_jobs=2, random_state=42),
    )
    vote = VotingClassifier(
        [
            ("nb", MultinomialNB()),
            ("svm", LinearSVC(random_state=42)),
            ("lr", LogisticRegression(random_state=0)),
            ("tree", DecisionTreeClassifier(random_state=42)),
        ]
    )
    models = {
        "Majority": DummyClassifier(strategy="most_frequent"),
        "OrderVote": vote,
        "OrderExtraTree": ExtraTreeClassifier(random_state=42),
        "NB": GaussianNB(),
        "SVM": SVC(probability=True, random_state=42),
        "Logistic": lr,
        "Weighted": LogisticRegression(class_weight="balanced", max_iter=600),
        **trees,
        "Voting": VotingClassifier(
            [("lr", lr), ("rf", trees["RandomForest"]), ("nb", GaussianNB())],
            voting="soft",
        ),
        "ANN": None,
    }
    rows = {}
    probs = {}
    cv = CountVectorizer().fit(train.Order_ID)
    for name, model in models.items():
        print("Training", name, flush=True)
        a, b, h = (
            map(cv.transform, [train.Order_ID, val.Order_ID, test.Order_ID])
            if name.startswith("Order")
            else (x, v, t)
        )
        start = perf_counter()
        if name == "ANN":
            net = ann(x, y, c, u, t, out)
            predict = lambda j: net(j, training=False).numpy().ravel().astype(float)
        else:
            model.fit(a, y)
            if name == "OrderVote":
                predict = lambda j: model.transform(j).mean(axis=1)
            else:
                predict = lambda j: model.predict_proba(j)[:, 1]
        fit = perf_counter() - start
        vp = predict(b)
        start = perf_counter()
        p = predict(h)
        ms = 1000 * (perf_counter() - start) / len(q)
        probs[name] = p
        rows[name] = dict(
            validation_AP=m.average_precision_score(w, vp),
            fit_s=fit,
            batch_ms_per_row=ms,
            **metrics(q, p, labels=model.predict(h) if name == "OrderVote" else None),
        )
    winner = max(trees, key=lambda k: rows[k]["validation_AP"])
    model = trees[winner]
    for name, est in models.items():
        if est is None:
            continue
        scores = []
        for i, j in folds(train, 3):
            if name.startswith("Order"):
                e = CountVectorizer().fit(train.Order_ID.iloc[i])
                a, h = e.transform(train.Order_ID.iloc[i]), e.transform(
                    train.Order_ID.iloc[j]
                )
            else:
                e = encoder().fit(X.iloc[i])
                a, h = e.transform(X.iloc[i]), e.transform(X.iloc[j])
            scores.append(clone(est).fit(a, y[i]).score(h, y[j]))
        rows[name].update(cv_mean=np.mean(scores), cv_sd=np.std(scores))
    ablation = {}
    for group, drop in dict(full=[], **GROUPS).items():
        e = encoder([k for k in SCHEMA if k not in drop]).fit(X)
        ablation[group] = metrics(
            q, clone(model).fit(e.transform(X), y).predict_proba(e.transform(T))[:, 1]
        )
    pd.DataFrame(ablation).T.to_csv(out / "ABLATION_STUDY.csv", index_label="removed")
    raw = model.predict_proba(c)[:, 1]
    calibrators = {
        "raw": None,
        "sigmoid": LogisticRegression().fit(raw[:, None], u),
        "isotonic": IsotonicRegression(out_of_bounds="clip").fit(raw, u),
    }
    bundle = dict(
        encoder=enc,
        model=model,
        peer=lr,
        forest=IsolationForest(random_state=42, n_estimators=60).fit(x),
        known={k: sorted(X[k].unique()) for k in CAT},
        maximum=float(X.Amount.max()),
        maxqty=int(X.Qty.max()),
        schema=SCHEMA,
        prices={},
    )
    for _, r in train.dropna(subset=["Amount"]).iterrows():
        bundle["prices"].setdefault(
            tuple(str(r[k]).lower() for k in PRICE_KEYS), []
        ).append(float(r.Amount))
    comparisons = {}
    for method, calibrator in calibrators.items():
        bundle.update(method=method, calibrator=calibrator)
        pv = probability(bundle, model.predict_proba(v)[:, 1])
        pt = probability(bundle, probs[winner])
        comparisons[method] = dict(
            validation_Brier=m.brier_score_loss(w, pv), **metrics(q, pt)
        )
        observed, expected = calibration_curve(q, pt, n_bins=8, strategy="quantile")
        plt.plot(expected, observed, "o-", label=method)
    plt.plot([0, 1], [0, 1], "k--")
    plt.xlabel("Mean score")
    plt.ylabel("Label 1 frequency")
    plt.legend()
    save(out, "calibration")
    method = min(comparisons, key=lambda k: comparisons[k]["validation_Brier"])
    bundle.update(method=method, calibrator=calibrators[method])
    pv = probability(bundle, model.predict_proba(v)[:, 1])
    pt = probability(bundle, probs[winner])

    def cost(z, p, threshold, miss):
        flagged = p >= threshold
        fp = int(sum(flagged & (z == 0)))
        fn = int(sum(~flagged & (z == 1)))
        false = fp * float(os.getenv("FP_COST", 1))
        lost = miss * fn
        review = float(os.getenv("REVIEW_COST", 0.25)) * int(flagged.sum())
        return dict(
            false_alert=false,
            missed=lost,
            review=review,
            total=false + lost + review,
            workload=int(flagged.sum()),
        )

    costs = {}
    grid = np.unique(np.r_[0, pv, 0.5, 1])
    primary = float(os.getenv("FN_COST", 2))
    for miss in [1, 5, primary]:
        curve = [cost(w, pv, k, miss)["total"] for k in grid]
        threshold = float(grid[np.argmin(curve)])
        plt.plot(grid, curve, label=f"Miss {miss:g}")
        costs[str(miss)] = dict(
            threshold=threshold,
            optimized=cost(q, pt, threshold, miss),
            standard=cost(q, pt, 0.5, miss),
            weighted=cost(q, probs["Weighted"], 0.5, miss),
        )
    plt.xlabel("Threshold")
    plt.ylabel("Validation cost (assumed units)")
    plt.legend()
    save(out, "cost")
    bands = np.quantile(
        pv,
        [
            float(os.getenv(k, vv))
            for k, vv in zip(["LOW_Q", "HIGH_Q", "CRITICAL_Q"], [0.25, 0.75, 0.95])
        ],
    ).tolist()
    if not 0 <= bands[0] <= bands[1] <= bands[2] <= 1:
        raise ValueError("Invalid bands")
    bundle.update(threshold=threshold, bands=bands)
    rows["Selected"] = dict(
        validation_AP=m.average_precision_score(w, pv), **metrics(q, pt, threshold)
    )
    probs["Selected"] = pt
    forest = bundle["forest"]
    av = -forest.decision_function(v)
    at = -forest.decision_function(t)
    cutoff = max(
        [np.inf, *np.quantile(av, [0.8, 0.9, 0.95, 0.99])],
        key=lambda k: m.fbeta_score(w, (pv >= threshold) | (av > k), beta=2),
    )
    rows["Hybrid"] = metrics(q, pt, labels=(pt >= threshold) | (at > cutoff))
    rows["Isolation"] = {
        "accuracy": m.accuracy_score(q, at > 0),
        "F1": m.f1_score(q, at > 0),
        "AP": m.average_precision_score(q, at),
        "AUC": m.roc_auc_score(q, at),
    }
    plt.hist(at, bins=25)
    plt.xlabel("Isolation anomaly score")
    save(out, "anomaly")
    pd.DataFrame(rows).T.to_csv(out / "MODEL_COMPARISON.csv", index_label="algorithm")
    pd.DataFrame(rows).T[["accuracy", "F1", "AP"]].plot.bar(figsize=(11, 5))
    save(out, "comparison")
    for key, func in [("ROC", m.roc_curve), ("PR", m.precision_recall_curve)]:
        for name in ["OrderVote", "Logistic", "XGBoost", "ANN", "Selected"]:
            a, h, _ = func(q, probs[name])
            plt.plot(a, h, label=name) if key == "ROC" else plt.plot(h, a, label=name)
        plt.legend()
        plt.xlabel("FPR" if key == "ROC" else "Recall")
        plt.ylabel("TPR" if key == "ROC" else "Precision")
        save(out, key)
    fig, axes = plt.subplots(1, 3, figsize=(11, 4))
    for ax, name in zip(axes, ["OrderVote", "ANN", "Selected"]):
        r = rows[name]
        m.ConfusionMatrixDisplay(
            np.array([[r["tn"], r["fp"]], [r["fn"], r["tp"]]])
        ).plot(ax=ax, colorbar=False)
        ax.set_title(name)
    save(out, "confusion")
    (out / "ann.txt").write_text(
        m.classification_report(q, probs["ANN"] >= 0.5, zero_division=0)
    )
    e = explain(bundle, t[:100])
    shap.plots.bar(e, show=False)
    save(out, "importance")
    shap.plots.beeswarm(e, show=False)
    save(out, "summary")
    shap.plots.waterfall(e[0], show=False)
    save(out, "waterfall")
    from .monitor import evaluate

    report = evaluate(bundle, train, test, X, T, y, q, x, t, pt, out)
    bundle["reference"] = X.assign(
        prediction=(
            probability(bundle, model.predict_proba(x)[:, 1]) >= threshold
        ).astype(int)
    )
    bundle.pop("explainer", None)
    report.update(
        winner=winner,
        method=method,
        threshold=threshold,
        bands=bands,
        comparison=rows,
        cost=costs,
        calibration=comparisons,
        feedback=len(extra),
        sizes=list(map(len, parts)),
        hybrid_cutoff=float(cutoff) if np.isfinite(cutoff) else "disabled",
        params=model.get_params(),
        fingerprint=hashlib.sha256(
            DATA.read_bytes() + json.dumps(extra, sort_keys=True).encode()
        ).hexdigest(),
    )
    report["params"] = {
        k: None if isinstance(v, float) and not np.isfinite(v) else v
        for k, v in report["params"].items()
    }
    report = json.loads(json.dumps(report, default=str, allow_nan=False))
    (out / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    return bundle, report
