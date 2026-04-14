from dataclasses import dataclass

from app.config import settings
from app.db.repository import Repository
from app.runtime.runner import RunService
from app.runtime.scheduler import SchedulerService


@dataclass
class AppContext:
    repo: Repository
    runner: RunService
    scheduler: SchedulerService


def build_context() -> AppContext:
    repo = Repository(settings.db_path)
    runner = RunService(repo)
    scheduler = SchedulerService(repo, runner)
    return AppContext(repo=repo, runner=runner, scheduler=scheduler)
