import io
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.process import process_csv_bytes  # noqa: E402
from pipeline.summary import build_summary  # noqa: E402

HEADER = "orderId,date,region,category,product,quantity,unitPrice,unitCost\n"


def run(*rows):
    return process_csv_bytes((HEADER + "\n".join(rows) + "\n").encode())


def test_good_row_passes_and_revenue_profit_are_computed():
    r = run("A1,2026-03-01,North,Grocery,Rice,2,480,360")
    assert len(r.clean) == 1 and len(r.rejected) == 0
    assert r.clean.loc[0, "revenue"] == 960
    assert r.clean.loc[0, "profit"] == 240


@pytest.mark.parametrize("row,expected", [
    ("A1,2026-02-30,North,Grocery,Rice,2,480,360", "date"),
    ("A1,05/03/2026,North,Grocery,Rice,2,480,360", "YYYY-MM-DD"),
    ("A1,2026-03-01,,Grocery,Rice,2,480,360", "region is empty"),
    ("A1,2026-03-01,North,Grocery,Rice,0,480,360", "quantity must be"),
    ("A1,2026-03-01,North,Grocery,Rice,1.5,480,360", "quantity must be"),
    ("A1,2026-03-01,North,Grocery,Rice,2,abc,360", "unitPrice is missing"),
    ("A1,2026-03-01,North,Grocery,Rice,2,-5,360", "cannot be negative"),
    ("A1,2099-01-01,North,Grocery,Rice,2,480,360", "future"),
])
def test_bad_rows_are_rejected_with_a_reason(row, expected):
    r = run(row)
    assert len(r.clean) == 0 and len(r.rejected) == 1
    assert expected in r.rejected.loc[0, "reason"]


def test_duplicate_keeps_first_only():
    r = run("A1,2026-03-01,North,Grocery,Rice,2,480,360", "A1,2026-03-01,North,Grocery,Rice,2,480,360")
    assert len(r.clean) == 1 and len(r.rejected) == 1
    assert "duplicate" in r.rejected.loc[0, "reason"]


def test_same_order_different_product_is_not_a_duplicate():
    r = run("A1,2026-03-01,North,Grocery,Rice,2,480,360", "A1,2026-03-01,North,Grocery,Coffee,1,390,270")
    assert len(r.clean) == 2


def test_rejected_rows_report_their_csv_row_number():
    r = run("A1,2026-03-01,North,Grocery,Rice,2,480,360", "A2,bad,North,Grocery,Rice,2,480,360")
    assert r.rejected.loc[0, "csvRow"] == 3  # header is row 1


def test_missing_column_raises():
    with pytest.raises(ValueError, match="Missing columns"):
        process_csv_bytes(b"orderId,date\nA1,2026-03-01\n")


def test_empty_file_raises():
    with pytest.raises(ValueError, match="empty"):
        process_csv_bytes(b"")


def test_header_only_file_gives_empty_result():
    r = process_csv_bytes(HEADER.encode())
    assert r.stats["rowsTotal"] == 0 and r.stats["rejectRate"] == 0.0


def test_stats_add_up():
    r = run("A1,2026-03-01,North,Grocery,Rice,2,480,360", "A2,bad,North,Grocery,Rice,2,480,360")
    assert r.stats["rowsTotal"] == 2
    assert r.stats["rowsClean"] + r.stats["rowsRejected"] == 2
    assert r.stats["rejectRate"] == 0.5


def test_summary_totals_match_clean_rows():
    r = run("A1,2026-03-01,North,Grocery,Rice,2,480,360",
            "A2,2026-04-01,South,Apparel,Kurta,1,899,480")
    s = build_summary(r.clean)
    assert s["orders"] == 2
    assert s["revenue"] == 960 + 899
    assert s["profit"] == 240 + 419
    assert [m["month"] for m in s["byMonth"]] == ["2026-03", "2026-04"]
    assert s["topProducts"][0]["product"] == "Rice"


def test_summary_of_empty_data():
    assert build_summary(pd.DataFrame())["orders"] == 0
