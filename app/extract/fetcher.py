from typing import Any

import requests


def fetch_html(url: str, timeout: int = 20) -> tuple[str, list[dict[str, Any]]]:
    logs: list[dict[str, Any]] = []
    try:
        response = requests.get(url, timeout=timeout, headers={"User-Agent": "RssRo/1.0"})
        response.raise_for_status()
        logs.append({"step": "requests", "status": "ok", "status_code": response.status_code})
        return response.text, logs
    except Exception as req_error:
        logs.append({"step": "requests", "status": "failed", "error": str(req_error)})

    from playwright.sync_api import sync_playwright

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url, wait_until="networkidle", timeout=timeout * 1000)
            html = page.content()
            browser.close()
            logs.append({"step": "playwright", "status": "ok"})
            return html, logs
    except Exception as pw_error:
        logs.append({"step": "playwright", "status": "failed", "error": str(pw_error)})
        raise RuntimeError(f"failed to fetch url with both requests and playwright: {url}") from pw_error
