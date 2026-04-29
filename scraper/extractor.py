from __future__ import annotations

from datetime import datetime
import re

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_fixed

from utils.models import Lead


class MapsExtractor:
    def __init__(self, page, timeout_ms: int = 15000):
        self.page = page
        self.timeout_ms = timeout_ms

    @retry(
        stop=stop_after_attempt(2),
        wait=wait_fixed(1),
        retry=retry_if_exception_type(PlaywrightTimeoutError),
        reraise=True,
    )
    def extract(self, keyword: str, searched_city: str) -> Lead:
        self.page.wait_for_load_state("domcontentloaded", timeout=self.timeout_ms)
        self._wait_for_details_panel()

        name = self._first_text(["h1.DUwDvf", "h1"])
        address = self._first_detail(
            [
                'button[data-item-id="address"]',
                'button[aria-label^="Endereço:"]',
                'button[aria-label^="Address:"]',
                '[data-tooltip="Copiar endereço"]',
                '[data-tooltip="Copy address"]',
            ]
        )
        phone = self._first_detail(
            [
                'button[data-item-id^="phone:tel:"]',
                'button[aria-label^="Telefone:"]',
                'button[aria-label^="Phone:"]',
                '[data-tooltip="Copiar número de telefone"]',
                '[data-tooltip="Copy phone number"]',
            ]
        )
        website = self._first_href(
            [
                'a[data-item-id="authority"]',
                'a[aria-label^="Site:"]',
                'a[aria-label^="Website:"]',
                '[data-tooltip="Abrir website"]',
                '[data-tooltip="Open website"]',
            ]
        )
        category = self._first_detail(
            [
                'button[jsaction*="pane.rating.category"]',
                'button[aria-label^="Categoria:"]',
                'button[aria-label^="Category:"]',
                "button.DkEaL",
            ]
        )
        rating_text = self._rating_source()
        rating = _parse_rating(rating_text)
        reviews = _parse_review_count(rating_text)
        city, state = infer_city_state(address, searched_city)

        return Lead(
            nome_empresa=name,
            telefone=phone,
            endereco=address,
            cidade=city,
            estado=state,
            site=website,
            avaliacao=rating,
            num_avaliacoes=reviews,
            categoria=category,
            palavra_chave_busca=keyword,
            cidade_buscada=searched_city,
            data_extracao=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )

    def _wait_for_details_panel(self) -> None:
        self.page.locator("h1").first.wait_for(timeout=self.timeout_ms)

    def _first_text(self, selectors: list[str]) -> str:
        for selector in selectors:
            locator = self.page.locator(selector).first
            try:
                if locator.count() == 0:
                    continue
                text = locator.inner_text(timeout=1000)
            except Exception:
                continue
            cleaned = _clean_value(text)
            if cleaned:
                return cleaned
        return ""

    def _first_detail(self, selectors: list[str]) -> str:
        for selector in selectors:
            locator = self.page.locator(selector).first
            try:
                if locator.count() == 0:
                    continue
                label = locator.get_attribute("aria-label", timeout=1000) or ""
                text = locator.inner_text(timeout=1000) or ""
                href = locator.get_attribute("href", timeout=500) or ""
            except Exception:
                continue

            if href.startswith("tel:"):
                return _clean_value(href.replace("tel:", ""))

            cleaned = _clean_detail_value(label) or _clean_detail_value(text)
            if cleaned:
                return cleaned
        return ""

    def _first_href(self, selectors: list[str]) -> str:
        for selector in selectors:
            locator = self.page.locator(selector).first
            try:
                if locator.count() == 0:
                    continue
                href = locator.get_attribute("href", timeout=1000) or ""
                text = locator.inner_text(timeout=1000) or ""
            except Exception:
                continue

            if href and not href.startswith("tel:"):
                return href.strip()
            cleaned = _clean_detail_value(text)
            if cleaned.startswith(("http://", "https://")):
                return cleaned
        return ""

    def _rating_source(self) -> str:
        snippets: list[str] = []
        selectors = [
            "div.F7nice",
            'span[role="img"][aria-label*="estrelas"]',
            'span[role="img"][aria-label*="stars"]',
            'span[aria-label*="avaliações"]',
            'span[aria-label*="reviews"]',
        ]

        for selector in selectors:
            locator = self.page.locator(selector).first
            try:
                if locator.count() == 0:
                    continue
                label = locator.get_attribute("aria-label", timeout=500) or ""
                text = locator.inner_text(timeout=500) or ""
            except Exception:
                continue
            snippets.extend([label, text])

        return " ".join(_clean_value(value) for value in snippets if value)


def infer_city_state(address: str, searched_city: str) -> tuple[str, str]:
    city = ""
    state = ""

    matches = re.findall(r",\s*([^,\-]+?)\s*-\s*([A-Z]{2})(?=[,\s]|$)", address or "")
    if matches:
        city, state = matches[-1][0].strip(), matches[-1][1].strip()
    else:
        state_match = re.search(r"(?:-|,)\s*([A-Z]{2})(?:,|$|\s+\d)", address or "")
        if state_match:
            state = state_match.group(1).strip()

    if not city and searched_city:
        city = searched_city.split(",")[0].strip()

    if not state and searched_city:
        state_match = re.search(r"\b([A-Z]{2})\b", searched_city)
        if state_match:
            state = state_match.group(1).strip()

    return city, state


def _parse_rating(text: str) -> str:
    match = re.search(r"(?<!\d)([0-5](?:[,.]\d)?)(?!\d)", text or "")
    return match.group(1).replace(",", ".") if match else ""


def _parse_review_count(text: str) -> str:
    text = text or ""
    patterns = [
        r"\(([\d.,]+)\)",
        r"([\d.,]+)\s+(?:avaliações|reviews)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return re.sub(r"\D", "", match.group(1))
    return ""


def _clean_detail_value(value: str) -> str:
    text = _clean_value(value)
    prefixes = [
        "Endereço:",
        "Address:",
        "Telefone:",
        "Phone:",
        "Site:",
        "Website:",
        "Categoria:",
        "Category:",
    ]
    lower = text.lower()
    for prefix in prefixes:
        if lower.startswith(prefix.lower()):
            return _clean_value(text[len(prefix) :])
    return text


def _clean_value(value: str) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text
