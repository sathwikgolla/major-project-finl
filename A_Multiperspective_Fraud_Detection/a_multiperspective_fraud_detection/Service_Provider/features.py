from pathlib import Path
import re
from datetime import date, datetime
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.compose import ColumnTransformer

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "Datasets.csv"
FIELDS = "Order_ID PDate Status Fulfilment Sales_Channel ship_service_level Style SKU Category PSize ASIN Qty currency Amount payment_by ship_city ship_state ship_postal_code ship_country".split()
GROUPS = dict(
    financial=["Amount", "Qty", "unit", "payment_by"],
    geographic=["ship_city", "ship_state", "ship_country"],
    product=["Category", "Style", "PSize"],
    process=["Fulfilment", "Sales_Channel", "ship_service_level"],
    temporal=["day", "month"],
)
SCHEMA = sum(GROUPS.values(), [])
NUM = ["Amount", "Qty", "unit", "day", "month"]
CAT = [k for k in SCHEMA if k not in NUM]


def key(k):
    return k.strip().lower().replace("-", "_")


def normalize(row):
    names = {key(k): k for k in FIELDS}
    if (
        not isinstance(row, dict)
        or any(not isinstance(k, str) or key(k) not in names for k in row)
        or len(set(map(key, row))) != len(row)
    ):
        raise ValueError("Invalid schema")
    return {names[key(k)]: v for k, v in row.items()}


def validate(row):
    row = normalize(row)
    d = dict.fromkeys(FIELDS, "")
    for k, v in row.items():
        if (
            type(v) not in (int, float, str)
            or (k not in NUM and not isinstance(v, str))
            or len(str(v)) > 120
            or (str(v) and not str(v).isprintable())
        ):
            raise ValueError("Invalid field " + k)
        d[k] = str(v).strip()
    for k in [
        "Order_ID",
        "PDate",
        "Qty",
        "Amount",
        "Category",
        "payment_by",
        "ship_country",
        "Fulfilment",
        "Sales_Channel",
        "ship_service_level",
        "currency",
    ]:
        if not d[k]:
            raise ValueError("Required field " + k)
    if (
        not re.fullmatch(r"[0-9]{1,4}", d["Qty"])
        or not 1 <= int(d["Qty"]) <= 1000
        or not re.fullmatch(r"[0-9]{1,8}(\.[0-9]{1,2})?", d["Amount"])
        or not 0 < float(d["Amount"]) <= 10000000
    ):
        raise ValueError("Invalid amount or quantity")
    if d["ship_postal_code"] and not re.fullmatch(
        r"[\w -]{2,16}", d["ship_postal_code"]
    ):
        raise ValueError("Invalid postal code")
    if d["currency"].upper() != "INR" or not re.fullmatch(
        "[A-Za-z]{2}", d["ship_country"]
    ):
        raise ValueError("Expected INR and two-letter country")
    for fmt in ["%Y-%m-%d", "%m-%d-%y"]:
        try:
            dt = datetime.strptime(d["PDate"], fmt).date()
            break
        except ValueError:
            pass
    else:
        raise ValueError("Use YYYY-MM-DD or MM-DD-YY")
    if not date(2000, 1, 1) <= dt <= date.today():
        raise ValueError("Date out of range")
    d["PDate"] = dt.isoformat()
    return d


def features(df):
    x = df.copy()
    for k in ["Amount", "Qty"]:
        x[k] = pd.to_numeric(x[k], errors="coerce")
    x["unit"] = x.Amount / x.Qty.replace(0, np.nan)
    dt = pd.to_datetime(x.PDate, format="mixed", errors="coerce")
    x["day"] = dt.dt.dayofweek
    x["month"] = dt.dt.month
    for k in CAT:
        x[k] = x[k].fillna("").str.strip().str.lower().replace("", "(missing)")
    return x[SCHEMA]


def encoder(cols=SCHEMA):
    return ColumnTransformer(
        [
            (
                "numbers",
                make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
                [k for k in NUM if k in cols],
            ),
            (
                "categories",
                OneHotEncoder(
                    handle_unknown="ignore", min_frequency=20, sparse_output=False
                ),
                [k for k in CAT if k in cols],
            ),
        ],
        verbose_feature_names_out=False,
    )


def dataset():
    d = pd.read_csv(DATA)
    d.columns = [{key(n): n for n in FIELDS + ["Label"]}[key(c)] for c in d]
    if not d.Label.isin([0, 1]).all():
        raise ValueError("Invalid labels")
    return d
