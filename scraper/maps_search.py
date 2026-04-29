from __future__ import annotations

from collections import OrderedDict
from typing import Callable
from urllib.parse import quote_plus
import re
import time

from loguru import logger
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from scraper.extractor import MapsExtractor


ItemCallback = Callable[[str], None]


class GoogleMapsScraper:
    def __init__(self, page, config: dict, stop_event=None):
        self.page = page
        self.config = config
        self.stop_event = stop_event
        self.timeout_ms = int(config.get("timeout_ms", 15000))
        self.delay_seconds = float(config.get("delay_entre_requisicoes", 3))
        self.pause_captcha_seconds = int(config.get("pausa_captcha_segundos", 60))
        self.extractor = MapsExtractor(page, self.timeout_ms)

    def search(
        self,
        keyword: str,
        city: str,
        max_results: int,
        item_callback: ItemCallback | None = None,
    ) -> list[dict]:
        query = f"{keyword} em {city}"
        logger.info(f'Iniciando busca: "{query}"')

        self.page.goto(
            f"https://www.google.com/maps/search/{quote_plus(query)}",
            wait_until="domcontentloaded",
            timeout=self.timeout_ms,
        )
        self._accept_consent_if_present()
        self._recover_if_blocked()
        self._wait_for_results_or_details()

        place_links = self._collect_result_links(max_results)
        if not place_links and self._is_details_page():
            place_links = [(self.page.url, "")]

        logger.info(f"-> {len(place_links)} resultados encontrados")
        leads: list[dict] = []

        for index, (url, seed_name) in enumerate(place_links, start=1):
            if self._should_stop():
                break

            try:
                self.page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
                self._accept_consent_if_present()
                self._recover_if_blocked()
                lead = self.extractor.extract(keyword=keyword, searched_city=city)
                if not lead.nome_empresa and seed_name:
                    lead.nome_empresa = seed_name
                leads.append(lead.to_dict())
                display_name = lead.nome_empresa or "empresa sem nome"
                logger.info(f"{index}/{len(place_links)} capturado: {display_name}")
                if item_callback is not None:
                    item_callback(display_name)
            except PlaywrightTimeoutError as exc:
                logger.warning(f"Timeout ao extrair item {index}: {exc}")
            except Exception as exc:
                logger.warning(f"Erro ao extrair item {index}: {exc}")

            self._interruptible_sleep(self.delay_seconds)

        return leads

    def _collect_result_links(self, max_results: int) -> list[tuple[str, str]]:
        seen: OrderedDict[str, str] = OrderedDict()
        unchanged_rounds = 0

        for _ in range(30):
            if self._should_stop():
                break

            before = len(seen)
            self._harvest_place_links(seen)

            if len(seen) >= max_results:
                break

            if self._end_of_list_visible():
                break

            self._scroll_results()
            self.page.wait_for_timeout(1200)
            self._harvest_place_links(seen)

            if len(seen) == before:
                unchanged_rounds += 1
            else:
                unchanged_rounds = 0

            if unchanged_rounds >= 4:
                break

        return list(seen.items())[:max_results]

    def _harvest_place_links(self, seen: OrderedDict[str, str]) -> None:
        anchors = self.page.locator('a[href*="/maps/place/"]')
        try:
            count = min(anchors.count(), 250)
        except Exception:
            return

        for index in range(count):
            anchor = anchors.nth(index)
            try:
                href = anchor.get_attribute("href", timeout=500) or ""
                label = anchor.get_attribute("aria-label", timeout=500) or ""
                if not label:
                    label = anchor.inner_text(timeout=500) or ""
            except Exception:
                continue

            href = href.strip()
            if "/maps/place/" not in href:
                continue

            label = re.sub(r"\s+", " ", label).strip()
            if href not in seen:
                seen[href] = label

    def _scroll_results(self) -> None:
        containers = [
            '[role="feed"]',
            'div[aria-label*="Resultados"]',
            'div[aria-label*="Results"]',
        ]

        for selector in containers:
            locator = self.page.locator(selector).first
            try:
                if locator.count() == 0:
                    continue
                locator.evaluate(
                    "(element) => element.scrollBy(0, Math.max(element.clientHeight * 1.5, 900))"
                )
                return
            except Exception:
                continue

        self.page.mouse.wheel(0, 2500)

    def _wait_for_results_or_details(self) -> None:
        try:
            self.page.wait_for_selector('a[href*="/maps/place/"], h1', timeout=self.timeout_ms)
        except PlaywrightTimeoutError:
            logger.warning("Nenhum resultado visível dentro do tempo limite.")

    def _accept_consent_if_present(self) -> None:
        buttons = [
            re.compile(r"aceitar tudo|accept all|concordo|i agree", re.IGNORECASE),
            re.compile(r"rejeitar tudo|reject all", re.IGNORECASE),
        ]
        for name in buttons:
            try:
                button = self.page.get_by_role("button", name=name).first
                if button.count() > 0:
                    button.click(timeout=2000)
                    self.page.wait_for_timeout(1000)
                    return
            except Exception:
                continue

    def _recover_if_blocked(self) -> None:
        if not self._is_blocked():
            return

        logger.warning(
            f"Possível bloqueio/CAPTCHA detectado. Pausando por {self.pause_captcha_seconds}s."
        )
        self._interruptible_sleep(self.pause_captcha_seconds)
        if self._should_stop():
            return

        try:
            self.page.reload(wait_until="domcontentloaded", timeout=self.timeout_ms)
        except Exception:
            return

        if self._is_blocked():
            raise RuntimeError("Bloqueio temporário ainda ativo após a pausa.")

    def _is_blocked(self) -> bool:
        url = self.page.url.lower()
        if "sorry" in url or "captcha" in url:
            return True

        try:
            body = self.page.locator("body").inner_text(timeout=1000).lower()
        except Exception:
            return False

        markers = [
            "captcha",
            "recaptcha",
            "unusual traffic",
            "tráfego incomum",
            "trafego incomum",
        ]
        return any(marker in body for marker in markers)

    def _end_of_list_visible(self) -> bool:
        markers = [
            "Você chegou ao final da lista.",
            "You've reached the end of the list.",
            "Fim dos resultados",
        ]
        for marker in markers:
            try:
                if self.page.get_by_text(marker, exact=False).count() > 0:
                    return True
            except Exception:
                continue
        return False

    def _is_details_page(self) -> bool:
        try:
            return self.page.locator("h1").first.count() > 0
        except Exception:
            return False

    def _interruptible_sleep(self, seconds: float) -> None:
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if self._should_stop():
                return
            time.sleep(min(0.25, deadline - time.monotonic()))

    def _should_stop(self) -> bool:
        return bool(self.stop_event is not None and self.stop_event.is_set())
