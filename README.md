# LoomLens AI

Turn Fabric Waste Into Business Intelligence.

## Present the demo

Extract the complete project archive. Double-click **Start LoomLens.cmd** on Windows. On macOS or Linux run `python3 launch.py`. Use Python 3.12. The launcher opens a local browser and prints the address. Keep its window open during the presentation. The built Next.js interface is included. The first run on a new machine may need internet access to install Python dependencies. Launch once before arriving at the venue.

The sample has 120 synthetic records covering four lines at fictional Meghna Textiles, 1–30 October 2026. Factory names, unit costs and performance figures are illustrative. The demo works after setup without internet access.

1. Open **Overview**. Show 319,926 finished pieces and 5.4% cutting waste. Explain that total waste cost includes expected cutting loss.
2. Select **Investigate waste**. Open the 20 October finding in the table. Line 02 recorded 14.8% waste against a 4.7% historical median. Excess material was 61.8 kg, valued at BDT 26,750. These are investigation estimates. Savings require verification on the floor.
3. In **Operations copilot**, select “Which waste spike should I investigate?” Show the record count, reporting period and answer mode.
4. In **Executive reports**, use **Print / save PDF**. Change the line or date range to produce a scoped report.
5. To show ingestion, import `samples/meghna-october.csv`. Edit a copy or save it as XLSX for another demonstration. **Dataset guide → Switch to demo dataset** resets the browser selection.

The one-page project summary and three-minute narrated prototype walkthrough accompany this project. The video uses screenshots from tested app flows, a synthesized voice and synthetic factory data. Team members should review the materials, supply their own team and mentor disclosures in the submission form, and rehearse the live flow.

## Data contract

One row per date, production line and fabric. CSV must be UTF-8. Excel input uses the first worksheet in an XLSX workbook. The sample file provides exact headers. Import accepts up to 50,000 records, 5 MB compressed and 40 MB expanded XLSX.

| Field | Definition |
|---|---|
| date | Production date, preferably YYYY-MM-DD |
| line, fabric | Line identifier and fabric name |
| planned_units, actual_units | Planned and finished pieces, whole counts |
| planned_kg, issued_kg | Planned consumption and actual issues, kg |
| waste_kg | Discarded portion of the issue, kg |
| received_kg, opening_kg | Receipts and opening balance for this line/fabric, kg |
| cost_bdt_kg | Recorded material cost per kg in BDT |

Totals use weighted ratios. Utilization equals one minus waste divided by issued material. Stock is opening plus receipts less issued, from the last available record for each selected line and fabric. Incoming opening balances are accepted as reported. Manager adjustments and transfers must already be reflected in them.

The analytics engine compares each run with up to 20 previous runs of its line and fabric within the current filter. It requires five previous observations. Waste alerts require a rise over the median exceeding both two percentage points and three scaled median absolute deviations. Per-piece consumption alerts use a 10% relative floor and the same robust deviation rule. A short reporting period can have insufficient baseline history. Excess cost equals unrounded excess kg times the row's unit cost.

## Architecture and service configuration

The Next.js interface uses Tailwind, Lucide and Recharts. FastAPI performs ingestion, validation and aggregation with Pandas, NumPy and openpyxl. On a local machine imports persist in SQLite. On deployment set `DATABASE_URL` to a PostgreSQL or Supabase server-side connection URI. The API creates its datasets table on first use. Each import receives a random access token stored in the importing browser. This prototype uses possession of that token for access. Production onboarding would add factory accounts, roles, quotas, retention controls and audit logs.

| Server environment variable | Purpose |
|---|---|
| DATABASE_URL | PostgreSQL connection URI. Local SQLite is the default. |
| SQLITE_PATH | Optional local database path |
| FRONTEND_ORIGINS | Comma-separated allowed browser origins without trailing slashes |
| LLM_API_KEY | Provider key for OpenAI-compatible chat completions |
| LLM_BASE_URL | Optional provider base including /v1 |
| LLM_MODEL | Provider model name, default gpt-4o-mini |

Set these in your host or shell before launch. For the LLM, the server sends the question and bounded aggregate data including line and fabric names to the configured provider. Credentials stay on the server. If the key is absent or the provider fails, supported questions run through the visibly labeled offline analyst. It uses deterministic summaries. The statistical anomaly detector runs in both modes.

## Deploy

The archive contains a ready-built UI with same-origin API paths. A single Render service can serve the included UI and Python API together. Commit the project root, including `frontend/out`, to your repository and connect the repository as a Render Blueprint using `render.yaml`. Supply your PostgreSQL URI and the browser origin. Configure the model variables in Render for live model answers. Hosting accounts, model use and databases may incur charges.

For the requested split deployment, connect the same repository to Vercel, set its root directory to `frontend`, and set build-time `NEXT_PUBLIC_API_URL` to your HTTPS Render origin without a trailing slash. Deploy. Add the resulting Vercel origin to `FRONTEND_ORIGINS` on Render and restart it. Verify import, a report and a copilot response from the actual Vercel URL. Keep API keys and database credentials exclusively on Render.

To develop locally, from the project root run `python -m pip install -r requirements.txt` and `python -m uvicorn api.main:app --port 8000`. In a second terminal inside `frontend` run `npm ci`, set `NEXT_PUBLIC_API_URL=http://127.0.0.1:8000` in its environment, and run `npm run dev`. For a fresh same-origin release, unset that variable, run `npm run build` in frontend and relaunch the API.

## Business and provenance

Proposed subscriptions are $49/month Starter, $149/month Professional and $399+/month Enterprise. Billing, ERP integrations, IoT and computer vision belong to later releases. A factory pilot should track confirmed excess kg per 1,000 pieces, issue-to-close time and supervisor-confirmed alerts.

The requester supplied the idea, industry focus, pricing and project brief. OpenAI Codex assisted with implementation, synthetic data generation, analysis rules and presentation materials. The generator is in `api/engine.py`. No operational customer records or validated commercial savings are represented. Taka costs, units used in cutting rooms, and Bangladesh sample context support the initial market. The current interface is English.

