import json
from datetime import date
from pathlib import Path

DAILY_LIMIT = 3
DEFAULT_PATH = Path(".usage.json")


def today() -> str:
    return date.today().isoformat()


def read_used(path: Path = DEFAULT_PATH, day: str | None = None) -> int:
    day = day or today()
    if not path.exists():
        return 0
    data = json.loads(path.read_text())
    if data.get("day") != day:
        return 0
    return int(data.get("used", 0))


def remaining(path: Path = DEFAULT_PATH, day: str | None = None) -> int:
    return max(0, DAILY_LIMIT - read_used(path, day))


def record_run(path: Path = DEFAULT_PATH, day: str | None = None) -> int:
    day = day or today()
    used = read_used(path, day)
    if used >= DAILY_LIMIT:
        raise RuntimeError("daily limit reached")
    used += 1
    path.write_text(json.dumps({"day": day, "used": used}))
    return used
