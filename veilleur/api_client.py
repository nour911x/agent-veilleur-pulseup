import json
from datetime import datetime, timezone
from typing import Protocol

import httpx

from veilleur.config import API_TOKEN, API_URL, MOCK_DB


class PulseUpAPI(Protocol):
    def active_themes(self) -> list[dict]: ...
    def entities(self, theme: str) -> list[dict]: ...
    def sources(self, theme: str) -> list[dict]: ...
    def opportunity_exists(self, fingerprint: str) -> bool: ...
    def create_opportunity(self, opportunity: dict) -> dict: ...
    def create_question(self, question: dict) -> dict: ...


class MockAPI:
    def __init__(self, path=MOCK_DB):
        self.path = path

    def _load(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _save(self, db: dict) -> None:
        self.path.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")

    def active_themes(self) -> list[dict]:
        return [t for t in self._load()["themes"] if t["active"]]

    def entities(self, theme: str) -> list[dict]:
        return [e for e in self._load()["entities"] if e["theme"] == theme]

    def sources(self, theme: str) -> list[dict]:
        return [s for s in self._load()["sources"] if s["theme"] == theme]

    def opportunity_exists(self, fingerprint: str) -> bool:
        return any(o["fingerprint"] == fingerprint for o in self._load()["opportunities"])

    def _insert(self, table: str, row: dict) -> dict:
        db = self._load()
        row = {"id": len(db[table]) + 1, "created_at": datetime.now(timezone.utc).isoformat(), **row}
        db[table].append(row)
        self._save(db)
        return row

    def create_opportunity(self, opportunity: dict) -> dict:
        return self._insert("opportunities", opportunity)

    def create_question(self, question: dict) -> dict:
        return self._insert("questions", question)


class HttpAPI:
    def __init__(self, base_url: str = API_URL, token: str = API_TOKEN):
        self.client = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {token}"},
            timeout=15,
        )

    def _get(self, path: str, **params) -> list[dict]:
        response = self.client.get(path, params=params)
        response.raise_for_status()
        return response.json()

    def _post(self, path: str, payload: dict) -> dict:
        response = self.client.post(path, json=payload)
        response.raise_for_status()
        return response.json()

    def active_themes(self) -> list[dict]:
        return self._get("/themes", active=True)

    def entities(self, theme: str) -> list[dict]:
        return self._get("/entities", theme=theme)

    def sources(self, theme: str) -> list[dict]:
        return self._get("/sources", theme=theme)

    def opportunity_exists(self, fingerprint: str) -> bool:
        return bool(self._get("/opportunities", fingerprint=fingerprint))

    def create_opportunity(self, opportunity: dict) -> dict:
        return self._post("/opportunities", opportunity)

    def create_question(self, question: dict) -> dict:
        return self._post("/questions", question)


def get_api() -> PulseUpAPI:
    return HttpAPI() if API_URL else MockAPI()
