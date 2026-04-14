from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.db.repository import Repository
from app.runtime.runner import RunService


class SchedulerService:
    def __init__(self, repo: Repository, runner: RunService) -> None:
        self.repo = repo
        self.runner = runner
        self.scheduler = BackgroundScheduler()

    def start(self) -> None:
        if not self.scheduler.running:
            self.scheduler.start()
        self.reload_jobs()

    def reload_jobs(self) -> None:
        self.scheduler.remove_all_jobs()
        for config in self.repo.list_configs():
            if not config["enabled"]:
                continue
            self.scheduler.add_job(
                self.runner.run_once,
                trigger=IntervalTrigger(minutes=max(1, int(config["interval_minutes"]))),
                args=[int(config["id"])],
                id=f"config-{config['id']}",
                replace_existing=True,
            )
            self.repo.log_event(
                "DEBUG",
                "scheduler",
                "job_scheduled",
                "job scheduled",
                config_id=int(config["id"]),
                payload={"interval_minutes": int(config["interval_minutes"])},
            )

    def trigger_now(self, config_id: int):
        return self.runner.run_once(config_id)
