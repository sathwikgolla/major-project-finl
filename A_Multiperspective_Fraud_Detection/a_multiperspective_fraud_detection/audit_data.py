from Service_Provider.features import *
import hashlib

d = dataset()
n = d.groupby("Order_ID").Label.nunique()
flows = d.Order_ID.str.fullmatch(r"(?:\d+\.){3}\d+-(?:\d+\.){3}\d+-\d+-\d+-\d+").sum()
out = ROOT / "research"
with (out / "DATASET_AUDIT.md").open("w", encoding="utf8") as f:

    def emit(*a):
        print(*a, file=f)

    emit("# Dataset audit\n\nSHA256", hashlib.sha256(DATA.read_bytes()).hexdigest())
    emit(
        "\nRows, columns",
        d.shape,
        "Exact duplicates",
        d.duplicated().sum(),
        "Repeated IDs",
        (d.Order_ID.value_counts() > 1).sum(),
        "Extra occurrences",
        d.Order_ID.duplicated().sum(),
        "Conflicting groups",
        (n > 1).sum(),
        "Flow-shaped IDs",
        flows,
    )
    emit(
        "\nZero quantity",
        (d.Qty == 0).sum(),
        "Zero amount",
        (d.Amount == 0).sum(),
        "Negatives",
        ((d.Amount < 0) | (d.Qty < 0)).sum(),
        "Invalid dates",
        features(d).day.isna().sum(),
    )
    emit(
        "\nThe original views map 0 to no fraud and 1 to fraud. No adjudication protocol, collection provenance or linkage key establishes this meaning independently. Two IPv4-like strings followed by ports and a protocol-like number resemble network flows. Their origin is unverified. Exclude identifiers, postal codes, SKU, ASIN and potentially post-outcome Status. Quantity zero and absent amounts may encode cancellation. Investigate upstream before use. Only two days preclude temporal conclusions. Consider the [ULB card benchmark](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) for a separate validation with a different schema.\n"
    )
    emit(
        "~~~\n",
        pd.DataFrame(dict(dtype=d.dtypes, missing=d.isna().sum(), unique=d.nunique())),
        "\n",
        d.describe().T.to_string(),
        "\n~~~",
    )
    for k in d:
        if k in ["Order_ID", "SKU", "ASIN", "ship_postal_code"]:
            continue
        s = pd.qcut(d[k], 5, duplicates="drop") if k == "Amount" else d[k]
        emit(
            "\n##",
            k,
            "\n\nMost frequent values by label, up to 15\n~~~\n",
            pd.crosstab(s.astype(str), d.Label).reindex(
                s.astype(str).value_counts().index[:15]
            ),
            "\n~~~",
        )
