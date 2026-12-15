from .features import *
from time import perf_counter
import shap


def probability(b, raw):
    c = b["calibrator"]
    if c is None:
        return raw
    if b["method"] == "sigmoid":
        return c.predict_proba(raw.reshape(-1, 1))[:, 1]
    return c.predict(raw)


def explain(b, z):
    if "explainer" not in b:
        b["explainer"] = shap.TreeExplainer(b["model"])
    e = b["explainer"](z, check_additivity=False)
    if e.values.ndim == 3:
        e = e[:, :, 1]
    names = b["encoder"].get_feature_names_out()
    grouped = np.column_stack(
        [
            e.values[
                :, [i for i, n in enumerate(names) if n == k or n.startswith(k + "_")]
            ].sum(axis=1)
            for k in SCHEMA
        ]
    )
    return shap.Explanation(
        values=grouped, base_values=e.base_values, feature_names=SCHEMA
    )


def score(b, d):
    t = perf_counter()
    x = features(pd.DataFrame([d]))
    z = b["encoder"].transform(x)
    raw = b["model"].predict_proba(z)[:, 1]
    p = float(probability(b, raw)[0])
    a = float(-b["forest"].decision_function(z)[0])
    odd = a > 0
    unknown = [k for k in CAT if x[k][0] not in b["known"][k]]
    if x.Amount[0] > b["maximum"] or x.Qty[0] > b["maxqty"]:
        unknown.append("range")
    low, high, critical = b["bands"]
    band = ["Low", "Medium", "High", "Critical"][
        int(np.searchsorted([low, high, critical], p, side="right"))
    ]
    pred = p >= b["threshold"]
    reason = [
        s
        for s, v in [
            ("flagged", pred),
            ("uncertain", abs(p - 0.5) <= 0.05 or abs(p - b["threshold"]) <= 0.03),
            ("unusual", odd),
            ("outside training support", unknown),
            ("disagreement", (b["peer"].predict(z)[0] == 1) != (raw[0] >= 0.5)),
        ]
        if v
    ]
    mid = perf_counter()
    e = explain(b, z)
    end = perf_counter()
    return dict(
        score=100 * p,
        band=band,
        flag=pred,
        anomaly=a,
        unusual=odd,
        priority=len(reason) + int(band == "Critical"),
        reasons=reason,
        explanation=dict(
            values=x.fillna("missing").iloc[0].to_dict(),
            effects=dict(zip(SCHEMA, e.values[0].tolist())),
            base=float(e.base_values[0]),
            raw=float(raw[0]),
            unknown=unknown,
        ),
        predict_ms=(mid - t) * 1000,
        explain_ms=(end - mid) * 1000,
    )


def alternative(b, d):
    t = perf_counter()
    original = score(b, d)
    # Observed prices within same product, category, size, payment method and quantity only
    prices = b["prices"].get(tuple(str(d[k]).lower() for k in PRICE_KEYS), [])
    amount = float(d["Amount"])
    choices = [v for v in prices if 0 < abs(v - amount) <= amount * 0.1]
    if not choices:
        return {"result": "No valid counterfactual found"}
    new = min(choices, key=lambda v: abs(v - amount))
    other = score(b, dict(d, Amount=str(new)))
    return dict(
        attribute="Amount",
        observed=new,
        original=original["score"],
        alternative=other["score"],
        original_flag=original["flag"],
        alternative_flag=other["flag"],
        effect_L1=sum(
            abs(v - other["explanation"]["effects"][k])
            for k, v in original["explanation"]["effects"].items()
        ),
        ms=1000 * (perf_counter() - t),
    )


PRICE_KEYS = ["Style", "Category", "PSize", "payment_by", "Qty", "currency"]
