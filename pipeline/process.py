import io
from dataclasses import dataclass

import pandas as pd

from .validate import validate


@dataclass
class Result:
    clean: pd.DataFrame
    rejected: pd.DataFrame
    stats: dict


def process_csv_bytes(data: bytes) -> Result:
    """Reads a CSV, validates it, and returns clean rows, rejected rows and quality statistics."""
    try:
        # Read everything as text so that validation, not pandas, decides what is a number or a date
        raw = pd.read_csv(io.BytesIO(data), dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError as err:
        raise ValueError("The file is empty.") from err
    except pd.errors.ParserError as err:
        raise ValueError(f"The file is not a valid CSV: {err}") from err

    clean, rejected = validate(raw)
    total = len(raw)
    stats = {
        "rowsTotal": total,
        "rowsClean": len(clean),
        "rowsRejected": len(rejected),
        "rejectRate": round(len(rejected) / total, 4) if total else 0.0,
        "revenueLoaded": round(float(clean["revenue"].sum()), 2) if len(clean) else 0.0,
        "firstDate": clean["date"].min().strftime("%Y-%m-%d") if len(clean) else None,
        "lastDate": clean["date"].max().strftime("%Y-%m-%d") if len(clean) else None,
    }
    return Result(clean=clean, rejected=rejected, stats=stats)
