from __future__ import annotations

from pathlib import Path
import shutil

import yaml

from utils.paths import app_base_dir, bundled_resource_path


DEFAULT_CONFIG = {
    "palavras_chave": [
        "gráfica digital",
        "serigrafia",
        "embalagem",
        "sinalização",
        "corte acrílico",
        "comunicação visual",
        "brindes personalizados",
        "metalúrgica",
    ],
    "cidades": [
        "São Paulo, SP",
        "Campinas, SP",
        "Santo André, SP",
        "Guarulhos, SP",
        "São Bernardo do Campo, SP",
    ],
    "max_resultados_por_busca": 60,
    "delay_entre_requisicoes": 3,
    "arquivo_saida": "leads_output",
    "output_dir": "output",
    "navegador_headless": True,
    "pausa_captcha_segundos": 60,
    "timeout_ms": 15000,
}


def config_path(path: str | Path | None = None) -> Path:
    return Path(path) if path else app_base_dir() / "config.yaml"


def ensure_config_file(path: str | Path | None = None) -> Path:
    target = config_path(path)
    if target.exists():
        return target

    target.parent.mkdir(parents=True, exist_ok=True)
    bundled = bundled_resource_path("config.yaml")
    if bundled.exists() and bundled.resolve() != target.resolve():
        shutil.copy2(bundled, target)
    else:
        save_config(DEFAULT_CONFIG, target)
    return target


def load_config(path: str | Path | None = None) -> dict:
    target = ensure_config_file(path)
    with target.open("r", encoding="utf-8") as file:
        loaded = yaml.safe_load(file) or {}
    return normalize_config({**DEFAULT_CONFIG, **loaded})


def save_config(config: dict, path: str | Path | None = None) -> Path:
    target = config_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as file:
        yaml.safe_dump(
            normalize_config(config),
            file,
            allow_unicode=True,
            sort_keys=False,
            default_flow_style=False,
        )
    return target


def normalize_config(config: dict) -> dict:
    normalized = dict(DEFAULT_CONFIG)
    normalized.update(config or {})

    normalized["palavras_chave"] = _clean_list(normalized.get("palavras_chave"))
    normalized["cidades"] = _clean_list(normalized.get("cidades"))
    normalized["max_resultados_por_busca"] = max(
        1, _to_int(normalized.get("max_resultados_por_busca"), 60)
    )
    normalized["delay_entre_requisicoes"] = max(
        0.5, _to_float(normalized.get("delay_entre_requisicoes"), 3.0)
    )
    normalized["arquivo_saida"] = str(normalized.get("arquivo_saida") or "leads_output").strip()
    normalized["output_dir"] = str(normalized.get("output_dir") or "output").strip()
    normalized["navegador_headless"] = bool(normalized.get("navegador_headless", True))
    normalized["pausa_captcha_segundos"] = max(
        10, _to_int(normalized.get("pausa_captcha_segundos"), 60)
    )
    normalized["timeout_ms"] = max(5000, _to_int(normalized.get("timeout_ms"), 15000))
    return normalized


def _clean_list(value: object) -> list[str]:
    if isinstance(value, str):
        candidates = value.splitlines()
    elif isinstance(value, list):
        candidates = value
    else:
        candidates = []
    return [str(item).strip() for item in candidates if str(item).strip()]


def _to_int(value: object, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _to_float(value: object, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default
