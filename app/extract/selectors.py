from parsel import Selector
import re


def _looks_like_xpath(query: str) -> bool:
    q = query.strip()
    return q.startswith("/") or q.startswith("./") or q.startswith("(") or "::" in q or q.startswith(".//")


def _extract_inside_call(query: str, call_name: str) -> str | None:
    pattern = rf"{re.escape(call_name)}\((['\"])(.*?)\1\)"
    match = re.search(pattern, query.strip(), flags=re.IGNORECASE)
    if not match:
        return None
    return match.group(2).strip()


def normalize_selector_query(query: str) -> tuple[str, str]:
    """
    Returns (normalized_mode, normalized_query).
    Supports raw CSS/XPath plus common DevTools snippets:
    - document.querySelector("...")
    - document.querySelectorAll("...")
    - $x("...")
    - xpath=...
    - css=...
    """
    raw = (query or "").strip()
    if not raw:
        return "css", raw

    lowered = raw.lower()
    if lowered.startswith("xpath="):
        return "xpath", raw.split("=", 1)[1].strip()
    if lowered.startswith("css="):
        return "css", raw.split("=", 1)[1].strip()

    extracted = _extract_inside_call(raw, "document.querySelector")
    if extracted:
        return "css", extracted
    extracted = _extract_inside_call(raw, "document.querySelectorAll")
    if extracted:
        return "css", extracted
    extracted = _extract_inside_call(raw, "$x")
    if extracted:
        return "xpath", extracted

    if _looks_like_xpath(raw):
        return "xpath", raw
    return "css", raw


def select_nodes(selector: Selector, mode: str, query: str):
    normalized_mode, normalized_query = normalize_selector_query(query)
    mode_to_use = normalized_mode or mode

    if mode_to_use == "xpath":
        try:
            return selector.xpath(normalized_query)
        except Exception:
            if mode == "css":
                return selector.css(normalized_query)
            raise
    try:
        return selector.css(normalized_query)
    except Exception:
        if mode == "xpath":
            return selector.xpath(normalized_query)
        raise


def extract_first_text(selector: Selector, mode: str, query: str) -> str | None:
    nodes = select_nodes(selector, mode, query)
    if not nodes:
        return None
    value = nodes.xpath("string(.)").get() if mode == "xpath" else nodes.xpath("string(.)").get()
    if value is None:
        return None
    value = value.strip()
    return value or None


def extract_first_attr(selector: Selector, mode: str, query: str, attr: str) -> str | None:
    nodes = select_nodes(selector, mode, query)
    if not nodes:
        return None
    if mode == "xpath":
        value = nodes.xpath(f"@{attr}").get()
        if value is None:
            value = nodes.xpath(f".//@{attr}").get()
    else:
        value = nodes.attrib.get(attr) if getattr(nodes, "attrib", None) else None
        if value is None:
            value = nodes.xpath(f".//@{attr}").get()
    if value is None:
        return None
    value = value.strip()
    return value or None
