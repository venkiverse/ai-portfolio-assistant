"""Log every question and answer so the candidate can see what recruiters ask.

NotionLog writes one page per Q&A into a Notion database (the candidate reads them
as a board or table). JsonlLog is the local fallback. Logging runs after the response
is sent and never breaks the answer: failures are printed and dropped.

Notion database properties expected:
    Question (title) · Answer (rich text) · Grounded (checkbox) · Status (rich text)
Visitor IPs are never stored; questions are PII-redacted before they get here.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

import httpx

NOTION_API = "https://api.notion.com/v1/pages"
NOTION_TEXT_LIMIT = 2000  # Notion's per-text-object character limit


class QALog(Protocol):
    def record(self, question: str, answer: str, grounded: bool, status: str) -> None: ...


def _rich(text: str) -> list[dict]:
    return [{"type": "text", "text": {"content": text[:NOTION_TEXT_LIMIT]}}]


class NotionLog:
    def __init__(self, token: str, database_id: str, version: str = "2022-06-28",
                 client: httpx.Client | None = None):
        self.database_id = database_id
        self.client = client or httpx.Client(timeout=10)
        self.headers = {"Authorization": f"Bearer {token}", "Notion-Version": version,
                        "Content-Type": "application/json"}

    def payload(self, question: str, answer: str, grounded: bool, status: str) -> dict:
        return {
            "parent": {"database_id": self.database_id},
            "properties": {
                "Question": {"title": _rich(question)},
                "Answer": {"rich_text": _rich(answer)},
                "Grounded": {"checkbox": grounded},
                "Status": {"rich_text": _rich(status)},
            },
        }

    def record(self, question: str, answer: str, grounded: bool, status: str) -> None:
        try:
            r = self.client.post(NOTION_API, headers=self.headers,
                                 json=self.payload(question, answer, grounded, status))
            r.raise_for_status()
        except httpx.HTTPError as e:
            print(f"[qa_log] Notion write failed: {e}")


class JsonlLog:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def record(self, question: str, answer: str, grounded: bool, status: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        entry = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "question": question, "answer": answer, "grounded": grounded, "status": status}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def from_env() -> QALog:
    token, db = os.getenv("NOTION_TOKEN"), os.getenv("NOTION_DATABASE_ID")
    if token and db:
        return NotionLog(token, db, os.getenv("NOTION_VERSION", "2022-06-28"))
    return JsonlLog(os.getenv("QA_LOG_PATH", "logs/qa.jsonl"))
