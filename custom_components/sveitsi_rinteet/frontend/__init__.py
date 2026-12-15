"""Kojelautakortin rekisteröinti: kortti ladataan automaattisesti, erillistä asennusta ei tarvita."""

from __future__ import annotations

import json
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from ..const import DOMAIN

CARD_FILE = "sveitsi-rinteet-card.js"
URL_BASE = f"/{DOMAIN}"
_REGISTERED = f"{DOMAIN}_frontend_registered"


def _version() -> str:
    manifest = Path(__file__).parent.parent / "manifest.json"
    return json.loads(manifest.read_text(encoding="utf-8"))["version"]


async def async_register_card(hass: HomeAssistant) -> str | None:
    """Rekisteröi kortin JS-tiedoston kerran per Home Assistantin käynnistys. Palauttaa kortin URL:n."""
    if url := hass.data.get(_REGISTERED):
        return url
    if hass.http is None or "frontend" not in hass.config.components:
        return None  # esim. testit tai asennus ilman käyttöliittymää
    version = await hass.async_add_executor_job(_version)
    path = Path(__file__).parent / CARD_FILE
    await hass.http.async_register_static_paths([StaticPathConfig(f"{URL_BASE}/{CARD_FILE}", str(path), False)])
    # ?v=… pakottaa selaimen hakemaan uuden kortin päivityksen jälkeen.
    url = f"{URL_BASE}/{CARD_FILE}?v={version}"
    add_extra_js_url(hass, url)
    # Vanhemmat puhelimet (esim. iOS < 18.4 tai vanha Android WebView, myös Home Assistant -sovelluksessa)
    # saavat käyttöliittymän legacy-version, joka lataa vain es5-listan skriptit.
    add_extra_js_url(hass, url, es5=True)
    hass.data[_REGISTERED] = url
    return url
