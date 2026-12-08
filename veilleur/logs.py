import json
import uuid
from datetime import datetime, timezone

from veilleur.config import LOG_DIR, RUN_LOG


class RunLogger:
    def __init__(self):
        LOG_DIR.mkdir(exist_ok=True)
        self.run_id = uuid.uuid4().hex[:8]
        self.tokens = 0

    def log(self, action: str, reason: str, sources: list[str] | None = None, unclear: str | None = None, tokens: int = 0, **extra) -> None:
        self.tokens += tokens
        entry = {
            "time": datetime.now(timezone.utc).isoformat(),
            "run_id": self.run_id,
            "action": action,
            "reason": reason,
            "sources": sources or [],
            "unclear": unclear,
            "tokens": tokens,
            **extra,
        }
        with RUN_LOG.open("a", encoding="utf-8") as file:
            file.write(json.dumps(entry, ensure_ascii=False) + "\n")
        print(f"[{entry['run_id']}] {action} : {reason}")
