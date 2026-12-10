"""Data-quality checks for incoming sales files.

Every row is either clean or rejected with a plain-English reason, so nothing is silently dropped.
"""
import pandas as pd

REQUIRED_COLUMNS = ["orderId", "date", "region", "category", "product", "quantity", "unitPrice", "unitCost"]
TEXT_COLUMNS = ["orderId", "region", "category", "product"]


def _text(series: pd.Series) -> pd.Series:
    return series.fillna("").astype(str).str.strip()


def validate(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (clean_rows, rejected_rows). Raises ValueError if required columns are missing."""
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")

    original = raw[REQUIRED_COLUMNS].copy()
    df = original.copy()
    df.insert(0, "csvRow", df.index + 2)  # row 1 of the CSV is the header
    problems = {i: [] for i in df.index}

    def flag(mask, message):
        mask = pd.Series(mask, index=df.index).fillna(False).astype(bool)
        for i in df.index[mask.to_numpy()]:
            problems[i].append(message)

    # 1. Text fields must not be empty
    for col in TEXT_COLUMNS:
        df[col] = _text(df[col])
        flag(df[col] == "", f"{col} is empty")

    # 2. Dates must be real, in YYYY-MM-DD format, and not in the future
    parsed = pd.to_datetime(_text(df["date"]), format="%Y-%m-%d", errors="coerce")
    flag(parsed.isna(), "date is missing or not in YYYY-MM-DD format")
    flag(parsed > pd.Timestamp.now(), "date is in the future")

    # 3. Numbers must be numbers, with sensible ranges
    nums = {}
    for col in ["quantity", "unitPrice", "unitCost"]:
        nums[col] = pd.to_numeric(_text(df[col]), errors="coerce")
        flag(nums[col].isna(), f"{col} is missing or not a number")
    q = nums["quantity"]
    flag(q.notna() & ((q <= 0) | (q % 1 != 0)), "quantity must be a whole number above 0")
    for col in ["unitPrice", "unitCost"]:
        flag(nums[col].notna() & (nums[col] < 0), f"{col} cannot be negative")

    # 4. Duplicates: the same orderId + product twice. Keep the first valid one.
    ok_so_far = pd.Series([len(problems[i]) == 0 for i in df.index], index=df.index, dtype=bool)
    dup = df[ok_so_far].duplicated(subset=["orderId", "product"], keep="first")
    flag(dup.reindex(df.index, fill_value=False), "duplicate orderId + product (first row kept)")

    bad = pd.Series([len(problems[i]) > 0 for i in df.index], index=df.index, dtype=bool)

    clean = df[~bad].copy()
    clean["date"] = parsed[~bad]
    clean["quantity"] = nums["quantity"][~bad].astype(int)
    clean["unitPrice"] = nums["unitPrice"][~bad].astype(float)
    clean["unitCost"] = nums["unitCost"][~bad].astype(float)
    clean["revenue"] = (clean["quantity"] * clean["unitPrice"]).round(2)
    clean["profit"] = (clean["quantity"] * (clean["unitPrice"] - clean["unitCost"])).round(2)
    clean = clean.drop(columns=["csvRow"]).reset_index(drop=True)

    rejected = original[bad].copy()
    rejected.insert(0, "csvRow", df.loc[bad, "csvRow"])
    rejected["reason"] = [" | ".join(problems[i]) for i in rejected.index]
    return clean, rejected.reset_index(drop=True)
