from __future__ import annotations

import re
import unicodedata


def deduplicate_leads(leads: list[dict]) -> tuple[list[dict], int]:
    seen: set[tuple[str, str]] = set()
    unique: list[dict] = []

    for lead in leads:
        name = _normalize(lead.get("nome_empresa", ""))
        address = _normalize(lead.get("endereco", ""))
        key = (name, address)

        if not name:
            unique.append(lead)
            continue

        if key in seen:
            continue

        seen.add(key)
        unique.append(lead)

    return unique, len(leads) - len(unique)


def _normalize(value: object) -> str:
    text = str(value or "").strip().lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()
