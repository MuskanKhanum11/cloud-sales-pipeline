"""Azure Functions entry point (Python v2 programming model).

Two functions:
  process_upload  fires when a CSV lands in the 'landing' container
  daily_summary   fires every day at 02:00 UTC and writes a report to the 'reports' container
"""
import json
import logging
import os
from datetime import datetime, timezone

import azure.functions as func
from azure.core.exceptions import ResourceExistsError
from azure.storage.blob import BlobServiceClient

from pipeline.process import process_csv_bytes
from pipeline.store import load_to_mongo, read_all_sales
from pipeline.summary import build_summary

app = func.FunctionApp()


def _service() -> BlobServiceClient:
    return BlobServiceClient.from_connection_string(os.environ["AzureWebJobsStorage"])


def _upload(service: BlobServiceClient, container: str, name: str, data: bytes) -> None:
    client = service.get_container_client(container)
    try:
        client.create_container()
    except ResourceExistsError:
        pass
    client.upload_blob(name, data, overwrite=True)


@app.blob_trigger(arg_name="blob", path="landing/{name}", connection="AzureWebJobsStorage")
def process_upload(blob: func.InputStream):
    name = blob.name.split("/", 1)[-1]
    if not name.lower().endswith(".csv"):
        logging.info("Skipping %s (not a CSV)", name)
        return

    service = _service()
    try:
        result = process_csv_bytes(blob.read())
    except ValueError as err:
        # The whole file is unusable: store the reason next to it so nobody has to read logs
        logging.error("Rejected %s: %s", name, err)
        _upload(service, "errors", f"{name}.reason.txt", str(err).encode())
        return

    _upload(service, "clean", name, result.clean.to_csv(index=False).encode())
    if len(result.rejected):
        _upload(service, "errors", name, result.rejected.to_csv(index=False).encode())

    stats = dict(result.stats)
    uri = os.environ.get("MONGO_URI")
    if uri:
        stats["database"] = load_to_mongo(result.clean, uri)
    else:
        logging.warning("MONGO_URI is not set: clean rows were saved to storage only")
    logging.info("Processed %s: %s", name, json.dumps(stats))


@app.timer_trigger(schedule="0 0 2 * * *", arg_name="timer", run_on_startup=False)
def daily_summary(timer: func.TimerRequest):
    uri = os.environ.get("MONGO_URI")
    if not uri:
        logging.warning("MONGO_URI is not set: no daily summary written")
        return
    summary = build_summary(read_all_sales(uri))
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    _upload(_service(), "reports", f"daily-{day}.json", json.dumps(summary, indent=2).encode())
    logging.info("Wrote daily summary for %s", day)
