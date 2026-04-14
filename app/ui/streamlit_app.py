import json
import re

import streamlit as st

from app.config import settings
from app.extract.autodetect import suggest_selectors
from app.extract.engine import extract_preview


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", (name or "").strip().lower()).strip("-")
    return slug or "feed"


def _config_form_values(selected: dict | None = None) -> dict:
    s = selected or {}
    return {
        "name": st.text_input("Feed name", s.get("name", "")),
        "url": st.text_input("Archive URL", s.get("url", "")),
        "selector_mode": st.selectbox("Selector mode", options=["css", "xpath"], index=0 if s.get("selector_mode", "css") == "css" else 1),
        "card_selector": st.text_input("Card selector", s.get("card_selector", "")),
        "link_selector": st.text_input("Link selector", s.get("link_selector", "")),
        "title_selector": st.text_input("Title selector", s.get("title_selector", "")),
        "description_selector": st.text_input("Description selector", s.get("description_selector", "")),
        "image_selector": st.text_input("Image selector", s.get("image_selector", "")),
        "publish_time_selector": st.text_input("Publish time selector (optional)", s.get("publish_time_selector", "") or ""),
        "sort_by_publish_time": 1 if st.checkbox("Sort by publish time", value=bool(s.get("sort_by_publish_time", 0))) else 0,
        "interval_minutes": st.number_input("Run interval (minutes)", min_value=1, value=int(s.get("interval_minutes", 30))),
        "channel_title": st.text_input("Channel title (optional)", s.get("channel_title", "")),
        "channel_description": st.text_input("Channel description (optional)", s.get("channel_description", "")),
        "enabled": 1 if st.checkbox("Enabled", value=bool(s.get("enabled", 1))) else 0,
    }


def render_ui(ctx) -> None:
    st.title("RssRo - Config-Driven RSS Extractor")
    st.caption(f"RSS API base URL: {settings.api_base_url}")

    configs = ctx.repo.list_configs()
    cfg_options = {f"{c['id']} - {c['name']}": c for c in configs}
    selected_label = st.selectbox("Select config", options=["<new>"] + list(cfg_options.keys()))
    selected = cfg_options.get(selected_label) if selected_label != "<new>" else None

    st.subheader("Auto detect selectors")
    auto_url = st.text_input("URL for auto-detect", value=(selected.get("url") if selected else ""))
    auto_mode = st.selectbox("Auto-detect mode", options=["css", "xpath"], key="auto_detect_mode")
    if st.button("Detect selectors automatically"):
        if not auto_url.strip():
            st.warning("Please enter URL first.")
        else:
            result = suggest_selectors(auto_url.strip(), selector_mode=auto_mode)
            st.session_state["autofill_selectors"] = result.get("selectors", {})
            st.session_state["autofill_url"] = auto_url.strip()
            st.session_state["autodetect_logs"] = result.get("logs", [])
            if result.get("ok"):
                st.success("Selectors detected and prefilled in form. Review and save.")
            else:
                st.warning("Auto-detect completed but some required selectors may still need manual edits.")

    if st.session_state.get("autodetect_logs"):
        st.code(json.dumps(st.session_state["autodetect_logs"], indent=2, ensure_ascii=True), language="json")

    prefilled = dict(selected or {})
    autofill = st.session_state.get("autofill_selectors", {})
    if autofill:
        prefilled.update({k: v for k, v in autofill.items() if v is not None})
        if st.session_state.get("autofill_url"):
            prefilled["url"] = st.session_state["autofill_url"]

    st.subheader("Configuration")
    with st.form("config_form"):
        payload = _config_form_values(prefilled)
        submitted = st.form_submit_button("Save config")
    if submitted:
        if selected:
            ctx.repo.update_config(selected["id"], payload)
            st.success("Config updated.")
        else:
            new_id = ctx.repo.create_config(payload)
            st.success(f"Config created with id {new_id}.")
        ctx.scheduler.reload_jobs()
        st.rerun()

    if selected:
        col1, col2, col3 = st.columns(3)
        confirm_delete = col1.checkbox("Confirm delete RSS", key=f"confirm_delete_{selected['id']}")
        if col1.button("Delete config and feed data", type="secondary", disabled=not confirm_delete):
            ctx.repo.delete_config(selected["id"])
            ctx.scheduler.reload_jobs()
            st.success("RSS config and related data deleted.")
            st.rerun()
        if col2.button("Manual run now"):
            result = ctx.scheduler.trigger_now(selected["id"])
            st.json(result)
        if col3.button("Test extraction preview"):
            preview = extract_preview(selected)
            st.code(json.dumps(preview, indent=2, ensure_ascii=True), language="json")
            ctx.repo.log_event(
                "DEBUG",
                "ui_preview",
                "preview_run",
                "manual preview executed",
                config_id=selected["id"],
                payload={"stats": preview["stats"], "fetch_logs": preview["logs"]},
            )

        st.subheader("Last run")
        refreshed = ctx.repo.get_config(selected["id"])
        feed_slug = _slugify(refreshed.get("name", "") if refreshed else selected.get("name", ""))
        st.write(
            {
                "last_run_status": refreshed.get("last_run_status"),
                "last_run_at": refreshed.get("last_run_at"),
                "rss_endpoint": f"{settings.api_base_url}/rss/{feed_slug}.xml",
            }
        )

        st.subheader("Latest items")
        st.dataframe(ctx.repo.list_items(selected["id"], limit=25), width="stretch")

        st.subheader("Debug logs")
        st.dataframe(ctx.repo.list_logs(config_id=selected["id"], limit=300), width="stretch")

    st.subheader("Global logs")
    st.dataframe(ctx.repo.list_logs(config_id=None, limit=100), width="stretch")
