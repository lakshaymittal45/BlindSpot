# BlindSpot AI

Local research prototype for budgeted verification of binary claims. Read [the report](document/BlindSpot_Project_Report.docx) and [the two-column paper](document/BlindSpot_Research_Paper.docx). The dashboard is bundled and works offline.

## Run on Windows

Open start.cmd, then visit http://127.0.0.1:8765 or http://127.0.0.1:8765/docs for the API. If a server is already running use the link directly. The launcher creates a Python 3.11 environment on first use. To install manually from PowerShell in the project folder run

    python -m venv .venv
    .\.venv\Scripts\python -m pip install -r requirements.lock
    .\.venv\Scripts\python -m uvicorn server:app --app-dir backend --host 127.0.0.1 --port 8765

The default configuration is a simulated clearance question. Four Hold votes trace to one root. A new check and selective retry lead to Cleared. Use the review checkbox before running to pause for manual resolution. The graph supports zoom, pan and node selection. Export JSON preserves the original votes, final evidence, ranking scores, action results and influence edges. Experiments loads saved CSV summaries. It does not rerun the research suite when controls change.

## Evaluation

From a second PowerShell window run

    .\.venv\Scripts\python -m pytest -q
    .\.venv\Scripts\python backend\evaluate.py
    .\.venv\Scripts\python backend\backbones.py
    .\.venv\Scripts\python tools\capture.py
    .\.venv\Scripts\python tools\figures.py
    .\.venv\Scripts\python tools\publish.py

Capture uses headless Edge and a running server. Publishing rebuilds both Word documents. Text describes the supplied experiment snapshot. Recheck all narrative numbers if changing the policy, tasks or seed range. To rebuild the frontend install Node 20 and run

    npm.cmd --prefix frontend ci
    .\frontend\node_modules\.bin\esbuild.cmd frontend\ui.jsx --bundle --minify --outfile=web/app.js

Use results/trials.csv to pair by suite and key. Each row includes fault, seed, prediction, target, probability, correctness, coverage, wrong-vote indicators, Brier loss, cost, simulated token allowance, logical calls, policy time, edge counts and purchase order. Summary includes Wilson intervals and paired exact sign tests against BCAPD. Zero-denominator ratios use zero except conditional risk, which uses one when no answers are given. Comparisons are exploratory. The main experiment has deterministic proxies for ReAct and debate. Trial IDs are in the key column. Local extraction results are in results/backbones.csv.

## APIs

POST /api/run returns newline-delimited JSON. Send {} for defaults. Provide n, shared, topology, rate, criticality, seed, options, task, fault, review and budget as needed. An explicit topology such as [0,1,0,1,2] overrides the shared count. For n below four set shared accordingly. Use GET /api/settings for names. Each event has an id. GET /api/runs/{id} restores the state. POST /api/runs/{id}/0, /1 or /skip resolves a pause. POST /api/batch takes the same configuration and splits up to eight semicolon-separated questions, sharing one budget. Simulated text is a label. Use the external adapter for real answers.

The simulation creates a frozen service for each case. Verification fees apply only after initial reads. Trace costs 1, check 2, retry 3 and verify 4. Credits do not cap real provider charges. Root IDs should be distinct from the reserved labels check, retry and verify. The model assumes those measurements are independent, so confirm their lineage before using this assumption.

## Optional integrations

* BLINDSPOT_LOCAL can be SmolLM2-135M-Instruct or Qwen2.5-0.5B-Instruct for the clearance extraction probe. Local inference takes precedence over hosted inference.
* BLINDSPOT_MODEL accepts a LangChain provider-qualified tool-capable model with its provider credentials and integration installed. Hosted extraction sends worker records to that provider. LangSmith tracing is opt-in through LANGSMITH_TRACING and LANGSMITH_API_KEY. Leave tracing disabled for sensitive inputs.
* BLINDSPOT_ENDPOINT is a trusted base HTTP URL without a query string. The adapter sends task, n, action and index to it by GET. read returns a JSON object with value 0 or 1 and optional age in hours, reliability between .5 and 1, root and tag. trace returns an array of n root strings. verify, retry and check return value objects. A failed verification is charged. This adapter replaces simulated measurements. Index on retry specifies the zero-based worker to refresh.
* SQLite checkpoints default to data/runs.sqlite. Set BLINDSPOT_DB to change location. DATABASE_URL enables PostgreSQL run archiving and REDIS_URL enables one-hour snapshots. Docker Compose requires a URL-safe POSTGRES_PASSWORD in the environment and a free local port 8765. Run docker compose up --build. Container images exclude model files. The optional services and hosted path require independent deployment testing.

Keep the server local. There is no authentication or automatic removal of checkpoints. Only use non-sensitive test inputs. The default path requires no hosted API credentials.

## Data and attribution

[AgentOrchBench](https://huggingface.co/datasets/Sajib-006/AgentOrchBench) by Sajib-006, CC BY 4.0, count.jsonl. The evaluator pairs changed counts with reference answers. [ToolBench-X](https://huggingface.co/datasets/Foreverskyou/ToolBench-X) supplies tasks.zip. The evaluator replaces the suffix of qualifying answers. These are fault replays, not native benchmark scores. See document references for literature and image credits.

The local workspace includes model files under data. The portable source ZIP omits model weights and benchmark archives. Run tools/fetch_data.py to download from the original repositories before rebuilding experiments from a clean copy. Model repositories are HuggingFaceTB/SmolLM2-135M-Instruct and onnx-community/Qwen2.5-0.5B-Instruct on Hugging Face. Check the respective terms before redistribution.

