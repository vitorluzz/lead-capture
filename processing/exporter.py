from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill

from utils.models import FIELD_ORDER
from utils.paths import resolve_app_path


def export_leads(leads: list[dict], config: dict) -> tuple[Path, Path, int]:
    output_dir = resolve_app_path(config.get("output_dir", "output"))
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    base_name = _safe_base_name(str(config.get("arquivo_saida") or "leads_output"))
    csv_path = output_dir / f"{base_name}_{timestamp}.csv"
    xlsx_path = output_dir / f"{base_name}_{timestamp}.xlsx"

    df = pd.DataFrame(leads)
    for field in FIELD_ORDER:
        if field not in df.columns:
            df[field] = ""
    df = df[FIELD_ORDER]

    if csv_path.exists():
        existing = pd.read_csv(csv_path, sep=";", encoding="utf-8-sig", dtype=str)
        df = pd.concat([existing, df], ignore_index=True)

    df = df.fillna("")
    df.to_csv(csv_path, index=False, sep=";", encoding="utf-8-sig")
    df.to_excel(xlsx_path, index=False, engine="openpyxl")
    _format_xlsx(xlsx_path)
    return csv_path, xlsx_path, len(df.index)


def _format_xlsx(path: Path) -> None:
    from openpyxl import load_workbook

    workbook = load_workbook(path)
    sheet = workbook.active
    sheet.freeze_panes = "A2"

    header_fill = PatternFill("solid", fgColor="1F6AA5")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in sheet[1]:
        cell.font = header_font
        cell.fill = header_fill

    for column in sheet.columns:
        letter = column[0].column_letter
        max_length = max(len(str(cell.value or "")) for cell in column)
        sheet.column_dimensions[letter].width = min(max(max_length + 2, 12), 55)

    workbook.save(path)


def _safe_base_name(value: str) -> str:
    safe = "".join(char if char.isalnum() or char in ("-", "_") else "_" for char in value)
    return safe.strip("_") or "leads_output"
