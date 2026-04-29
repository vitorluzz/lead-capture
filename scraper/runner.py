from __future__ import annotations

from typing import Callable
import threading

from loguru import logger

from processing.deduplication import deduplicate_leads
from processing.exporter import export_leads
from scraper.browser import BrowserSession
from scraper.maps_search import GoogleMapsScraper
from utils.config import normalize_config
from utils.logger import configure_logger
from utils.models import RunResult
from utils.paths import resolve_app_path


ProgressCallback = Callable[[int, int, str], None]
LogCallback = Callable[[str], None]


class ScraperRunner:
    def __init__(
        self,
        config: dict,
        progress_callback: ProgressCallback | None = None,
        log_callback: LogCallback | None = None,
        stop_event: threading.Event | None = None,
    ):
        self.config = normalize_config(config)
        self.progress_callback = progress_callback
        self.log_callback = log_callback
        self.stop_event = stop_event or threading.Event()

    def run(self) -> RunResult:
        output_dir = resolve_app_path(self.config["output_dir"])
        configure_logger(output_dir, self.log_callback)

        keywords = self.config["palavras_chave"]
        cities = self.config["cidades"]
        max_results = self.config["max_resultados_por_busca"]
        total_expected = max(1, len(keywords) * len(cities) * max_results)
        captured_count = 0
        all_leads: list[dict] = []

        logger.info("Rodada iniciada.")
        logger.info(
            f"Configuração: {len(keywords)} palavras-chave, {len(cities)} cidades, "
            f"até {max_results} resultados por busca."
        )

        with BrowserSession(
            headless=self.config["navegador_headless"],
            timeout_ms=self.config["timeout_ms"],
        ) as browser:
            scraper = GoogleMapsScraper(browser.page, self.config, self.stop_event)

            for keyword in keywords:
                for city in cities:
                    if self.stop_event.is_set():
                        break

                    def on_item(name: str) -> None:
                        nonlocal captured_count
                        captured_count += 1
                        self._progress(captured_count, total_expected, f"Capturado: {name}")

                    leads = scraper.search(
                        keyword=keyword,
                        city=city,
                        max_results=max_results,
                        item_callback=on_item,
                    )
                    all_leads.extend(leads)
                    self._progress(
                        captured_count,
                        total_expected,
                        f'Busca concluída: "{keyword} em {city}"',
                    )

                if self.stop_event.is_set():
                    break

        stopped = self.stop_event.is_set()
        if stopped:
            logger.warning("Execução interrompida pelo usuário. Exportando dados já capturados.")

        total_extracted = len(all_leads)
        unique_leads, duplicates_removed = deduplicate_leads(all_leads)
        logger.info(f"Duplicatas removidas: {duplicates_removed}")

        csv_path, xlsx_path, _exported_rows = export_leads(unique_leads, self.config)
        self._progress(total_expected, total_expected, "Rodada concluída.")

        logger.info("Rodada concluída.")
        logger.info(f"Total extraído: {total_extracted} leads")
        logger.info(f"Leads válidos: {len(unique_leads)}")
        logger.info(f"Arquivo CSV salvo: {csv_path}")
        logger.info(f"Arquivo XLSX salvo: {xlsx_path}")

        return RunResult(
            total_extraido=total_extracted,
            duplicatas_removidas=duplicates_removed,
            leads_validos=len(unique_leads),
            csv_path=str(csv_path),
            xlsx_path=str(xlsx_path),
            stopped=stopped,
        )

    def _progress(self, current: int, total: int, message: str) -> None:
        if self.progress_callback is not None:
            self.progress_callback(current, total, message)
