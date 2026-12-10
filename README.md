# Cloud-Based Retail Sales Analytics Pipeline

An event-driven data pipeline on Azure. Drop a sales CSV into cloud storage and it is validated, cleaned, loaded into a database, and summarised automatically, with every rejected row explained.

```
sales.csv ─▶ [landing] ─▶ Azure Function (validate + clean) ─┬▶ [clean]    cleaned CSV
                                                             ├▶ [errors]   rejected rows + reason
                                                             └▶ MongoDB Atlas (idempotent upsert)
                                          daily 02:00 UTC ─▶ Timer Function ─▶ [reports] daily-YYYY-MM-DD.json
```

## What it demonstrates
- Event-driven, serverless design (blob trigger and timer trigger)
- Automated data-quality checks with a reason for every rejected row
- Idempotent loading: re-processing a file never double-counts a sale
- Tests and CI on every push (GitHub Actions)
- Same CSV format as the Retail Sales Dashboard project, so they work together

## CSV format
`orderId,date,region,category,product,quantity,unitPrice,unitCost`. Dates must be `YYYY-MM-DD`.

## Part 1: Run it on your laptop (no Azure needed)
You need Python 3.10 or newer (`python3 --version`).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pytest

python scripts/make_sample_data.py       # creates data/sample_sales.csv (with deliberate errors)
python scripts/run_local.py data/sample_sales.csv
pytest -v                                # runs the tests
```
Look in the new `out/` folder: `clean.csv`, `rejected.csv` (with a `reason` column) and `summary.json`.

## Part 2: Run the real triggers locally (optional)
1. Install the tools: `brew tap azure/functions && brew install azure-functions-core-tools@4`, and `npm install -g azurite`.
2. Copy `local.settings.json.example` to `local.settings.json` (optionally add your Atlas `MONGO_URI`).
3. Terminal 1: `azurite --silent` (a fake local Azure Storage). Terminal 2: `func start`.
4. Upload `data/sample_sales.csv` to a container named `landing` (Azure Storage Explorer works well). Watch the function log process it.

## Part 3: Deploy to Azure
1. In the portal, create a **Function App**: Python 3.11, Linux, and the lowest-cost or free-grant hosting option shown. Let it create its storage account.
2. In the Function App, **Settings, Environment variables**: add `MONGO_URI` (your Atlas string, database user with a strong password).
3. Download the **publish profile** (Overview, Get publish profile).
4. In GitHub, **Settings, Secrets and variables, Actions**: add `AZURE_FUNCTIONAPP_NAME` and `AZURE_FUNCTIONAPP_PUBLISH_PROFILE`.
5. **Actions** tab, **Deploy to Azure Functions**, **Run workflow**.
6. Upload a CSV to the `landing` container of the Function App's storage account and check the `clean`, `errors` and Application Insights logs.

Set a budget alert first, and delete the resource group when you finish experimenting.

## Roadmap
- [ ] Add a screenshot of `rejected.csv` and the Application Insights log to this README
- [ ] Connect the Retail Sales Dashboard to this database
- [ ] Add an alert when the reject rate goes above 5%
- [ ] Terraform for the whole environment
# cloud-sales-pipeline
# cloud-sales-pipeline
