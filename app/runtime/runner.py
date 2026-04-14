import traceback
import uuid
from typing import Any

from app.db.repository import Repository
from app.extract.engine import extract_preview


class RunService:
    def __init__(self, repo: Repository) -> None:
        self.repo = repo

    def run_once(self, config_id: int, max_retries: int = 3) -> dict[str, Any]:
        config = self.repo.get_config(config_id)
        if not config:
            raise ValueError(f"config not found: {config_id}")

        run_id = str(uuid.uuid4())
        self.repo.log_event("DEBUG", "runner", "run_start", "run started", config_id=config_id, run_id=run_id)

        last_error = None
        for attempt in range(1, max_retries + 1):
            try:
                self.repo.log_event(
                    "DEBUG",
                    "runner",
                    "attempt_start",
                    f"attempt {attempt} started",
                    config_id=config_id,
                    run_id=run_id,
                )
                preview = extract_preview(config)
                result = self.repo.upsert_new_items(config_id, preview["preview_items"])
                self.repo.mark_run_status(config_id, "success")
                self.repo.log_event(
                    "DEBUG",
                    "runner",
                    "run_success",
                    "run completed successfully",
                    config_id=config_id,
                    run_id=run_id,
                    payload={**result, "stats": preview["stats"], "fetch_logs": preview["logs"]},
                )
                return {"run_id": run_id, "attempt": attempt, "result": result, "stats": preview["stats"]}
            except Exception as exc:
                last_error = exc
                self.repo.log_event(
                    "ERROR",
                    "runner",
                    "attempt_failed",
                    f"attempt {attempt} failed",
                    config_id=config_id,
                    run_id=run_id,
                    payload={"error": str(exc), "traceback": traceback.format_exc()},
                )

        self.repo.mark_run_status(config_id, "failed")
        self.repo.log_event(
            "ERROR",
            "runner",
            "run_failed",
            "all retries failed",
            config_id=config_id,
            run_id=run_id,
            payload={"error": str(last_error) if last_error else "unknown"},
        )
        raise RuntimeError(f"run failed for config {config_id}") from last_error
