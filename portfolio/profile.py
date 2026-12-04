"""Load the candidate profile: one Markdown file per topic in profile/.

The profile is small (a few thousand tokens), so every question gets the whole
profile instead of a retrieval step: no chunk can be missed, and the documents
are a stable prefix that prompt caching can reuse across questions.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

MAX_PROFILE_CHARS = 60_000  # guard against accidentally loading something huge


@dataclass(frozen=True)
class ProfileDoc:
    source: str
    title: str
    text: str


def load_profile(folder: str | Path) -> list[ProfileDoc]:
    folder = Path(folder)
    docs = []
    for path in sorted(folder.glob("*.md")):
        text = path.read_text(encoding="utf-8").strip()
        m = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
        title = m.group(1).strip() if m else path.stem.replace("-", " ").title()
        docs.append(ProfileDoc(path.name, title, text))
    if not docs:
        raise ValueError(f"No profile documents found in {folder}")
    total = sum(len(d.text) for d in docs)
    if total > MAX_PROFILE_CHARS:
        raise ValueError(f"Profile is {total} characters; the limit is {MAX_PROFILE_CHARS}")
    return docs
