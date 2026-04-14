# RssRo - Config-Driven RSS Extractor

RssRo is a configuration-driven archive extractor platform.  
Each config targets one URL, extracts the latest items by selectors, stores them in SQLite, and exposes a dedicated RSS feed endpoint.

## Product capabilities
- Selector-driven extraction with `css` / `xpath` (plus DevTools-friendly snippets in fields).
- Auto-detect selectors with multi-attempt scoring and CSS/XPath fallback.
- Required extraction fields: `title`, `link`, `description`, `image`; optional publish time.
- Requests-first fetch with automatic Playwright fallback for JS-heavy pages.
- Internal scheduler with per-feed interval and retry policy.
- Very detailed run logs in SQLite (`logs` table).
- Feed endpoints by name slug: `/rss/{feed-name}.xml`.
- Human-friendly feed view: `/rss/{feed-name}`.
- Full config lifecycle from UI, including safe delete (`config + items + logs`).

## Architecture
- `app/main.py`: bootstrap for Streamlit + internal FastAPI + scheduler.
- `app/ui/streamlit_app.py`: Streamlit product UI.
- `app/api/server.py`: RSS XML endpoint + feed HTML view + status endpoint.
- `app/extract/`: fetcher, selector helpers, engine, auto-detection logic.
- `app/runtime/`: scheduler and run orchestration.
- `app/db/`: schema and repository.
- `app/rss/`: RSS XML generation and time formatting.

## Environment
Use `.env.example` as baseline:

- `RSSRO_DB_PATH`: SQLite db path.
- `RSSRO_API_HOST`: API bind host.
- `RSSRO_API_PORT`: API bind port.
- `RSSRO_API_BASE_URL`: external base URL for feed links.
- `RSSRO_LOG_LEVEL`: logging level.
- `STREAMLIT_SERVER_ADDRESS`: Streamlit bind host.
- `STREAMLIT_SERVER_PORT`: Streamlit bind port.

## Local run (without Docker)
1. Create venv and activate it.
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Install Playwright browser:
   - `playwright install chromium`
4. Copy env template:
   - Windows: `copy .env.example .env`
5. Start app:
   - `streamlit run app/main.py`

Default endpoints:
- UI: `http://localhost:8501`
- RSS XML: `http://localhost:8082/rss/{feed-name}.xml`
- RSS HTML view: `http://localhost:8082/rss/{feed-name}`
- Status: `http://localhost:8082/status`

## Docker run (recommended)
### Build and start
- `docker compose up --build -d`

### Stop
- `docker compose down`

### Logs
- `docker compose logs -f`

Notes:
- SQLite is persisted on host path `./data/rssro.db`.
- Container exposes:
  - `8501` (Streamlit UI)
  - `8082` (FastAPI RSS endpoints)
- Playwright runtime is included in Docker image.

## Production readiness checklist
- Set `RSSRO_API_BASE_URL` to your public domain.
- Put app behind reverse proxy (Nginx/Caddy/Traefik).
- Restrict public access to Streamlit UI if needed.
- Enable periodic backups of `data/rssro.db`.
- Monitor `/status` endpoint and scheduler logs.

## GitHub push checklist
- Ensure `.env` is not committed (`.gitignore` already covers this).
- Ensure local DB (`rssro.db` / `data/`) is not committed.
- Validate app before push:
  - `python -m compileall app`
- Suggested branch flow:
  - `git checkout -b feat/dockerize-product-docs`
  - `git add .`
  - `git commit -m "dockerize rssro and update product-level docs"`
  - `git push -u origin feat/dockerize-product-docs`

## Playwright notes
- Playwright is used only if requests extraction fails.
- In Docker image, browsers are preinstalled by base image.
- In local run, install browser once with `playwright install chromium`.
