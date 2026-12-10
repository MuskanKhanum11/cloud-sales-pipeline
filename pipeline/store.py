"""MongoDB Atlas storage. Loading is idempotent: re-processing a file never double-counts a sale."""
import pandas as pd

DB_NAME = "retail_pipeline"
COLLECTION = "sales"


def _collection(uri: str):
    from pymongo import MongoClient  # imported here so tests do not need a database
    return MongoClient(uri, serverSelectionTimeoutMS=8000)[DB_NAME][COLLECTION]


def load_to_mongo(clean: pd.DataFrame, uri: str) -> dict:
    from pymongo import UpdateOne
    if clean.empty:
        return {"inserted": 0, "updated": 0}
    col = _collection(uri)
    col.create_index([("orderId", 1), ("product", 1)], unique=True)

    records = clean.to_dict("records")
    ops = []
    for r in records:
        r["date"] = r["date"].to_pydatetime()
        ops.append(UpdateOne({"orderId": r["orderId"], "product": r["product"]}, {"$set": r}, upsert=True))
    result = col.bulk_write(ops, ordered=False)
    return {"inserted": result.upserted_count, "updated": result.modified_count}


def read_all_sales(uri: str) -> pd.DataFrame:
    rows = list(_collection(uri).find({}, {"_id": 0}))
    df = pd.DataFrame(rows)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
    return df
