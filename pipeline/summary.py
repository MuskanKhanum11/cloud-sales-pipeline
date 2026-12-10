from datetime import datetime, timezone

import pandas as pd


def _rows(frame: pd.DataFrame) -> list[dict]:
    frame = frame.round(2)
    return frame.reset_index().to_dict("records")


def build_summary(clean: pd.DataFrame, top_n: int = 5) -> dict:
    """Turns clean sales rows into the daily report (plain numbers, ready to save as JSON)."""
    generated = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if clean.empty:
        return {"generatedAt": generated, "orders": 0, "revenue": 0, "profit": 0, "margin": 0,
                "byMonth": [], "byCategory": [], "topProducts": []}

    df = clean.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.strftime("%Y-%m")

    def group(keys, limit=None):
        g = (df.groupby(keys)
               .agg(revenue=("revenue", "sum"), profit=("profit", "sum"), units=("quantity", "sum"))
               .sort_values("revenue", ascending=False))
        return _rows(g.head(limit) if limit else g)

    revenue = float(df["revenue"].sum())
    profit = float(df["profit"].sum())
    by_month = sorted(group("month"), key=lambda r: r["month"])
    return {
        "generatedAt": generated,
        "orders": int(df["orderId"].nunique()),
        "revenue": round(revenue, 2),
        "profit": round(profit, 2),
        "margin": round(profit / revenue, 4) if revenue else 0,
        "byMonth": by_month,
        "byCategory": group("category"),
        "topProducts": group(["product", "category"], top_n),
    }
