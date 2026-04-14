from typing import Any

from parsel import Selector

from app.extract.fetcher import fetch_html
from app.extract.selectors import extract_first_attr, extract_first_text, select_nodes


CARD_CANDIDATES = {
    "css": [
        "article",
        "div[data-name='idea-card']",
        "div[class*='card']",
        "li",
    ],
    "xpath": [
        "//article",
        "//div[@data-name='idea-card']",
        "//div[contains(@class,'card')]",
        "//li",
    ],
}

FIELD_CANDIDATES = {
    "title": {
        "css": [
            "a[data-qa-id='ui-lib-card-link-title']",
            "h1 a, h2 a, h3 a",
            "h1, h2, h3",
            "a[title]",
            "a",
        ],
        "xpath": [
            ".//a[@data-qa-id='ui-lib-card-link-title']",
            ".//h1//a | .//h2//a | .//h3//a",
            ".//h1 | .//h2 | .//h3",
            ".//a[@title]",
            ".//a",
        ],
    },
    "link": {
        "css": [
            "a[data-qa-id='ui-lib-card-link-title']",
            "h1 a, h2 a, h3 a",
            "a[href]",
        ],
        "xpath": [
            ".//a[@data-qa-id='ui-lib-card-link-title']",
            ".//h1//a | .//h2//a | .//h3//a",
            ".//a[@href]",
        ],
    },
    "description": {
        "css": [
            "a[data-qa-id='ui-lib-card-link-paragraph']",
            "p",
            "[class*='description'], [class*='summary'], [class*='paragraph']",
            "div",
        ],
        "xpath": [
            ".//a[@data-qa-id='ui-lib-card-link-paragraph']",
            ".//p",
            ".//*[contains(@class,'description') or contains(@class,'summary') or contains(@class,'paragraph')]",
            ".//div",
        ],
    },
    "image": {
        "css": [
            "a[data-qa-id='ui-lib-card-link-image'] img",
            "img",
        ],
        "xpath": [
            ".//a[@data-qa-id='ui-lib-card-link-image']//img",
            ".//img",
        ],
    },
    "publish_time": {
        "css": [
            "time[datetime]",
            "time",
            "[datetime]",
        ],
        "xpath": [
            ".//time[@datetime]",
            ".//time",
            ".//*[@datetime]",
        ],
    },
}


def _pick_card_selector(root: Selector, mode: str) -> tuple[str | None, Any]:
    best_selector: str | None = None
    best_nodes = []
    best_score = -1.0

    for candidate in CARD_CANDIDATES[mode]:
        nodes = select_nodes(root, mode, candidate)
        if not nodes:
            continue
        if len(nodes) > 300:
            continue
        sample_cards = nodes[: min(8, len(nodes))]
        required_hits = 0
        for card in sample_cards:
            title = _extract_field_value(card, mode, "title", FIELD_CANDIDATES["title"][mode][0])
            link = _extract_field_value(card, mode, "link", FIELD_CANDIDATES["link"][mode][0])
            desc = _extract_field_value(card, mode, "description", FIELD_CANDIDATES["description"][mode][0])
            image = _extract_field_value(card, mode, "image", FIELD_CANDIDATES["image"][mode][0])
            if title and link and desc and image:
                required_hits += 1

        density = required_hits / max(len(sample_cards), 1)
        volume_penalty = 0.0 if len(nodes) <= 80 else 0.2
        score = density - volume_penalty
        if score > best_score:
            best_score = score
            best_nodes = nodes
            best_selector = candidate

    if not best_selector:
        return None, []
    return best_selector, best_nodes


def _extract_field_value(card: Selector, mode: str, field: str, candidate: str) -> str | None:
    if field == "link":
        value = extract_first_attr(card, mode, candidate, "href") or extract_first_text(card, mode, candidate)
        if value and value.startswith("/"):
            return "https://www.tradingview.com" + value
        return value
    if field == "image":
        return extract_first_attr(card, mode, candidate, "src") or extract_first_text(card, mode, candidate)
    if field == "publish_time":
        return extract_first_attr(card, mode, candidate, "datetime") or extract_first_text(card, mode, candidate)
    return extract_first_text(card, mode, candidate)


def _pick_field_selector(cards: list[Selector], mode: str, field: str) -> tuple[str | None, str | None, float]:
    best_candidate = None
    best_sample = None
    best_score = -1.0

    for candidate in FIELD_CANDIDATES[field][mode]:
        hits = 0
        sample_value = None
        for card in cards:
            value = _extract_field_value(card, mode, field, candidate)
            if value:
                hits += 1
                if sample_value is None:
                    sample_value = value
        score = hits / max(len(cards), 1)
        if score > best_score:
            best_score = score
            best_candidate = candidate
            best_sample = sample_value
        if score >= 0.9:
            break
    return best_candidate, best_sample, best_score


def _run_suggestion(root: Selector, mode: str) -> dict[str, Any]:
    card_selector, cards = _pick_card_selector(root, mode)
    if not card_selector or not cards:
        return {
            "ok": False,
            "mode": mode,
            "selectors": {},
            "cards_found": 0,
            "scores": {},
            "samples": {},
        }

    sample_cards = cards[: min(12, len(cards))]
    title_selector, title_sample, title_score = _pick_field_selector(sample_cards, mode, "title")
    link_selector, link_sample, link_score = _pick_field_selector(sample_cards, mode, "link")
    description_selector, description_sample, description_score = _pick_field_selector(sample_cards, mode, "description")
    image_selector, image_sample, image_score = _pick_field_selector(sample_cards, mode, "image")
    publish_time_selector, publish_sample, publish_score = _pick_field_selector(sample_cards, mode, "publish_time")

    selectors = {
        "selector_mode": mode,
        "card_selector": card_selector,
        "title_selector": title_selector or "",
        "link_selector": link_selector or "",
        "description_selector": description_selector or "",
        "image_selector": image_selector or "",
        "publish_time_selector": publish_time_selector or "",
    }
    scores = {
        "title": round(title_score, 3),
        "link": round(link_score, 3),
        "description": round(description_score, 3),
        "image": round(image_score, 3),
        "publish_time": round(publish_score, 3),
    }
    required_ok = all(
        [
            title_selector and title_score >= 0.4,
            link_selector and link_score >= 0.4,
            description_selector and description_score >= 0.4,
            image_selector and image_score >= 0.4,
        ]
    )
    return {
        "ok": required_ok,
        "mode": mode,
        "selectors": selectors,
        "cards_found": len(cards),
        "scores": scores,
        "samples": {
            "title": title_sample,
            "link": link_sample,
            "description": description_sample,
            "image": image_sample,
            "publish_time": publish_sample,
        },
    }


def suggest_selectors(url: str, selector_mode: str = "css") -> dict[str, Any]:
    html, fetch_logs = fetch_html(url)
    root = Selector(text=html)
    logs: list[dict[str, Any]] = [{"step": "fetch", "details": fetch_logs}]

    modes = [selector_mode] + [m for m in ["css", "xpath"] if m != selector_mode]
    attempts = []
    for mode in modes:
        attempt = _run_suggestion(root, mode)
        attempts.append(attempt)
        logs.append(
            {
                "step": "selector_attempt",
                "mode": mode,
                "ok": attempt["ok"],
                "cards_found": attempt["cards_found"],
                "scores": attempt["scores"],
                "samples": attempt["samples"],
                "card_selector": attempt["selectors"].get("card_selector"),
            }
        )

    best = sorted(
        attempts,
        key=lambda a: (
            1 if a["ok"] else 0,
            a.get("scores", {}).get("title", 0)
            + a.get("scores", {}).get("link", 0)
            + a.get("scores", {}).get("description", 0)
            + a.get("scores", {}).get("image", 0),
            a.get("cards_found", 0),
        ),
        reverse=True,
    )[0]

    required_detected = best["ok"]
    return {
        "ok": required_detected,
        "selectors": best["selectors"],
        "logs": logs,
        "cards_found": best["cards_found"],
        "selected_mode": best["mode"],
    }
