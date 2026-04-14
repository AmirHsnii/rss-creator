import re
from html import escape

from fastapi import FastAPI, HTTPException, Response

from app.config import settings
from app.db.repository import Repository
from app.rss.generator import build_rss_xml


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", (name or "").strip().lower()).strip("-")
    return slug or "feed"


def create_api(repo: Repository) -> FastAPI:
    api = FastAPI(title="RssRo RSS API")

    @api.get("/rss/{config_key}.xml")
    def get_feed(config_key: str):
        config = None
        if config_key.isdigit():
            config = repo.get_config(int(config_key))
        else:
            for candidate in repo.list_configs():
                if _slugify(candidate.get("name", "")) == config_key:
                    config = candidate
                    break
        if not config:
            raise HTTPException(status_code=404, detail="config not found")
        items = repo.list_items(config_id=int(config["id"]), limit=25)
        feed_slug = _slugify(config.get("name", ""))
        self_feed_url = f"{settings.api_base_url}/rss/{feed_slug}.xml"
        xml = build_rss_xml(config, items, self_feed_url=self_feed_url)
        return Response(content=xml, media_type="application/rss+xml; charset=utf-8")

    @api.get("/rss/{config_key}")
    def view_feed(config_key: str):
        config = None
        if config_key.isdigit():
            config = repo.get_config(int(config_key))
        else:
            for candidate in repo.list_configs():
                if _slugify(candidate.get("name", "")) == config_key:
                    config = candidate
                    break
        if not config:
            raise HTTPException(status_code=404, detail="config not found")

        items = repo.list_items(config_id=int(config["id"]), limit=25)
        title = escape(config.get("channel_title") or config.get("name") or "RSS Feed")
        description = escape(config.get("channel_description") or "")
        rss_link = f"{settings.api_base_url}/rss/{_slugify(config.get('name', 'feed'))}.xml"
        source_link = escape(config.get("url") or "")

        cards = []
        for idx, item in enumerate(items, start=1):
            cards.append(
                f"""
                <details class="item" {"open" if idx == 1 else ""}>
                  <summary>{escape(item.get("title") or "")}</summary>
                  <div class="meta"><a href="{escape(item.get("link") or "")}" target="_blank">Open link</a></div>
                  <pre>{escape(item.get("description") or "")}</pre>
                  <div class="meta">image: <a href="{escape(item.get("image_url") or "")}" target="_blank">{escape(item.get("image_url") or "")}</a></div>
                </details>
                """
            )

        html = f"""
        <!doctype html>
        <html lang="en">
        <head>
          <meta charset="utf-8"/>
          <meta name="viewport" content="width=device-width, initial-scale=1"/>
          <title>{title} - RSS View</title>
          <style>
            body {{ margin: 0; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; background: #0b1020; color: #dbe6ff; }}
            .wrap {{ max-width: 1080px; margin: 0 auto; padding: 18px; }}
            .head {{ margin-bottom: 12px; }}
            .head h1 {{ margin: 0 0 8px; font-size: 20px; }}
            .head p {{ margin: 0 0 8px; color: #9fb2d4; }}
            .links a {{ color: #93c5fd; text-decoration: none; margin-right: 14px; }}
            .links a:hover {{ text-decoration: underline; }}
            .item {{ border: 1px solid #25324a; border-radius: 10px; margin: 10px 0; background: #10192f; overflow: hidden; }}
            .item summary {{ cursor: pointer; list-style: none; padding: 10px 12px; font-weight: 700; color: #93c5fd; }}
            .item[open] summary {{ border-bottom: 1px solid #25324a; }}
            .item .meta {{ padding: 8px 12px 0; color: #9fb2d4; font-size: 12px; }}
            .item .meta a {{ color: #93c5fd; }}
            .item pre {{ margin: 8px 12px 12px; white-space: pre-wrap; line-height: 1.5; color: #dbe6ff; }}
            details:hover {{ box-shadow: 0 0 0 1px #3b82f6 inset; }}
          </style>
        </head>
        <body>
          <div class="wrap">
            <div class="head">
              <h1>{title}</h1>
              <p>{description}</p>
              <div class="links">
                <a href="{escape(rss_link)}" target="_blank">Raw RSS XML</a>
                <a href="{source_link}" target="_blank">Source URL</a>
              </div>
            </div>
            {"".join(cards) if cards else "<p>No items yet.</p>"}
          </div>
        </body>
        </html>
        """
        return Response(content=html, media_type="text/html; charset=utf-8")

    @api.get("/status")
    def status():
        configs = repo.list_configs()
        return {
            "ok": True,
            "configs": [
                {
                    "id": c["id"],
                    "name": c["name"],
                    "enabled": c["enabled"],
                    "last_run_status": c["last_run_status"],
                    "last_run_at": c["last_run_at"],
                }
                for c in configs
            ],
        }

    return api
