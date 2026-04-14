from typing import Any

from parsel import Selector

from app.extract.fetcher import fetch_html
from app.extract.selectors import extract_first_attr, extract_first_text, select_nodes
from app.rss.time_utils import normalize_to_tehran, to_rfc822


def _extract_link(card: Selector, mode: str, query: str) -> str | None:
    return extract_first_attr(card, mode, query, "href") or extract_first_text(card, mode, query)


def _extract_image(card: Selector, mode: str, query: str) -> str | None:
    return extract_first_attr(card, mode, query, "src") or extract_first_text(card, mode, query)


def extract_preview(config: dict[str, Any]) -> dict[str, Any]:
    html, fetch_logs = fetch_html(config["url"])
    root = Selector(text=html)
    cards = select_nodes(root, config["selector_mode"], config["card_selector"])
    extracted: list[dict[str, Any]] = []
    missing_required_count = 0
    selector_errors = 0
    time_parse_errors = 0
    debug_logs: list[dict[str, Any]] = []

    for idx, card in enumerate(cards[:15], start=1):
        try:
            item = {
                "title": extract_first_text(card, config["selector_mode"], config["title_selector"]),
                "link": _extract_link(card, config["selector_mode"], config["link_selector"]),
                "description": extract_first_text(card, config["selector_mode"], config["description_selector"]),
                "image": _extract_image(card, config["selector_mode"], config["image_selector"]),
            }
            publish_raw = None
            publish_rfc822 = None
            if config.get("publish_time_selector"):
                publish_raw = extract_first_text(card, config["selector_mode"], config["publish_time_selector"])
                if publish_raw:
                    try:
                        publish_rfc822 = to_rfc822(normalize_to_tehran(publish_raw))
                    except Exception as exc:
                        time_parse_errors += 1
                        debug_logs.append(
                            {
                                "step": "publish_time_parse",
                                "status": "failed",
                                "card_index": idx,
                                "publish_time_raw": publish_raw,
                                "error": str(exc),
                            }
                        )
            item["publish_time_raw"] = publish_raw
            item["publish_time_rfc822"] = publish_rfc822

            missing_fields = [field for field in ["title", "link", "description", "image"] if not item.get(field)]
            required_ok = len(missing_fields) == 0
            if required_ok:
                extracted.append(item)
            else:
                missing_required_count += 1
                debug_logs.append(
                    {
                        "step": "required_fields_validation",
                        "status": "discarded",
                        "card_index": idx,
                        "missing_fields": missing_fields,
                    }
                )
        except Exception as exc:
            selector_errors += 1
            debug_logs.append(
                {
                    "step": "selector_extract",
                    "status": "failed",
                    "card_index": idx,
                    "error": str(exc),
                }
            )

    if config.get("sort_by_publish_time"):
        extracted.sort(
            key=lambda x: x.get("publish_time_rfc822") or "",
            reverse=True,
        )

    return {
        "preview_items": extracted[:15],
        "stats": {
            "cards_found": len(cards),
            "kept": len(extracted[:15]),
            "discarded_missing_required": missing_required_count,
            "selector_errors": selector_errors,
            "time_parse_errors": time_parse_errors,
        },
        "logs": fetch_logs + debug_logs,
    }
