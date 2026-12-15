from scipy.stats import ks_2samp
from scipy.spatial.distance import jensenshannon
from .inference import *
import os


def drift(ref, current):
    result = {}
    for k in ["Amount", "Qty", *CAT, "prediction"]:
        a, h = ref[k], current[k]
        numeric = k in ["Amount", "Qty"]
        if numeric:
            v = (
                float(ks_2samp(a.dropna(), h.dropna()).statistic)
                if h.notna().any()
                else 1.0
            )
        else:
            counts = pd.concat(
                [s.value_counts(normalize=True) for s in [a, h]], axis=1
            ).fillna(0)
            v = float(jensenshannon(*counts.values.T, base=2) ** 2)

        def missing(s):
            return float((s.isna() | (s == "(missing)")).mean())

        unseen = float((~h.isin(a)).mean()) if k in CAT else 0.0
        delta = missing(h) - missing(a)
        result[k] = dict(
            test="KS" if numeric else "JS",
            value=v,
            missing=missing(h),
            delta=delta,
            unknown=unseen,
            warning=max(v, abs(delta), unseen) > float(os.getenv("DRIFT_LIMIT", 0.2)),
        )
    return result


def evaluate(b, train, test, X, T, y, q, x, t, pt, out):
    from .experiments import metrics, save, plt, folds, LogisticRegression

    trials = []
    for seed in range(5):
        groups = train.Order_ID.unique().copy()
        rng = np.random.default_rng(seed)
        rng.shuffle(groups)
        base = np.where(train.Order_ID.isin(groups[:200]))[0]
        pool = np.where(~train.Order_ID.isin(groups[:200]))[0]
        e = encoder().fit(X.iloc[base])
        lr = LogisticRegression(max_iter=500).fit(e.transform(X.iloc[base]), y[base])
        uncertainty = abs(lr.predict_proba(e.transform(X.iloc[pool]))[:, 1] - 0.5)
        for name, idx in [
            ("random", rng.choice(pool, 100, replace=False)),
            ("uncertainty", pool[np.argsort(uncertainty)[:100]]),
        ]:
            chosen = np.r_[base, idx]
            e = encoder().fit(X.iloc[chosen])
            lr.fit(e.transform(X.iloc[chosen]), y[chosen])
            trials.append(
                dict(
                    seed=seed,
                    policy=name,
                    budget=100,
                    **metrics(q, lr.predict_proba(e.transform(T))[:, 1])
                )
            )
    pd.DataFrame(trials).to_csv(out / "oracle.csv", index=False)
    threshold = b["threshold"]
    ref = X.assign(
        prediction=(
            probability(b, b["model"].predict_proba(x)[:, 1]) >= threshold
        ).astype(int)
    )
    robust = {}
    for label, changed in [
        ("original", T.copy()),
        ("plus5", T.copy()),
        ("shift", T.copy()),
        ("novel", T.copy()),
        ("missing", T.copy()),
        ("extreme", T.copy()),
    ]:
        if label in ("plus5", "shift", "extreme"):
            changed.Amount = (
                10000000
                if label == "extreme"
                else changed.Amount * (1.05 if label == "plus5" else 3)
            )
            changed["unit"] = changed.Amount / changed.Qty.replace(0, np.nan)
        if label == "novel":
            changed["Category"] = "unseen category"
        if label == "missing":
            changed["Amount"] = changed["unit"] = np.nan
        p = probability(
            b, b["model"].predict_proba(b["encoder"].transform(changed))[:, 1]
        )
        robust[label] = dict(
            stability=float(np.mean((p >= threshold) == (pt >= threshold))),
            **metrics(q, p, threshold)
        )
        if label == "shift":
            shift = drift(ref, changed.assign(prediction=(p >= threshold).astype(int)))
    pd.DataFrame(robust).T[["accuracy", "stability", "FPR", "FNR"]].plot.bar()
    save(out, "robustness")
    pd.DataFrame(shift).T.value.plot.bar()
    plt.ylabel("KS or JS (simulated)")
    save(out, "drift")
    times = []
    alts = []
    reject = errors = count = 0
    for row in test.fillna("").to_dict("records"):
        row.pop("Label")
        row["ship_postal_code"] = str(row["ship_postal_code"]).removesuffix(".0")
        try:
            d = validate(row)
        except ValueError:
            continue
        for bad in [
            dict(d, Qty="-1"),
            dict(d, Amount="nan"),
            dict(d, Category=""),
            dict(d, PDate="broken"),
            {},
            dict(d, extra=True),
        ]:
            count += 1
            try:
                validate(bad)
            except ValueError:
                reject += 1
            except Exception:
                errors += 1
        if len(times) < 40:
            r = score(b, d)
            times.append([r["predict_ms"], r["explain_ms"]])
        if len(alts) < 20:
            alt = alternative(b, d)
            if "ms" in alt:
                alts.append(alt)
    times = np.array(times)
    pd.DataFrame(times, columns=["predict_ms", "explain_ms"]).to_csv(
        out / "timings.csv", index=False
    )
    plt.plot(times)
    plt.legend(["predict", "explain"])
    plt.ylabel("ms")
    save(out, "latency")
    e = explain(b, t[:100])
    total = e.values.sum(axis=1) + e.base_values
    if b["model"].__class__.__name__ in ["XGBClassifier", "GradientBoostingClassifier"]:
        total = 1 / (1 + np.exp(-total))
    return dict(
        oracle=pd.DataFrame(trials).groupby("policy").F1.mean().to_dict(),
        robustness=robust,
        shift=shift,
        malformed=dict(attempts=count, rejected=reject, errors=errors),
        counterfactuals=alts,
        shap_max_error=float(
            np.max(abs(total - b["model"].predict_proba(t[:100])[:, 1]))
        ),
        timing={
            k: dict(
                mean=float(a.mean()),
                median=float(np.median(a)),
                p95=float(np.percentile(a, 95)),
            )
            for k, a in zip(
                ["predict", "explain", "combined"],
                [times[:, 0], times[:, 1], times.sum(axis=1)],
            )
        },
    )
