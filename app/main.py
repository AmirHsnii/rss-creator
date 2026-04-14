import sys
import socket
import threading
from pathlib import Path

# Ensure `app` package imports work when running `streamlit run app/main.py`.
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st
import uvicorn

from app.api.server import create_api
from app.config import settings
from app.runtime.context import build_context
from app.ui.streamlit_app import render_ui


def _port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def _start_api_once(ctx) -> None:
    if st.session_state.get("api_started"):
        return
    if _port_in_use(settings.api_host, settings.api_port):
        st.session_state["api_started"] = True
        return
    api = create_api(ctx.repo)

    def _run_api():
        try:
            uvicorn.run(api, host=settings.api_host, port=settings.api_port, log_level="warning")
        except OSError:
            # Another process/thread already owns the port.
            pass

    thread = threading.Thread(
        target=_run_api,
        daemon=True,
    )
    thread.start()
    st.session_state["api_started"] = True


def _start_scheduler_once(ctx) -> None:
    if st.session_state.get("scheduler_started"):
        return
    ctx.scheduler.start()
    st.session_state["scheduler_started"] = True


def main() -> None:
    if "ctx" not in st.session_state:
        st.session_state["ctx"] = build_context()
    ctx = st.session_state["ctx"]
    _start_api_once(ctx)
    _start_scheduler_once(ctx)
    render_ui(ctx)


if __name__ == "__main__":
    main()
