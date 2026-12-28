"""Kojelautakortti ajetaan Nodessa ilman selainta."""

import json
from pathlib import Path
import shutil
import subprocess

import pytest

CARD = Path(__file__).parent.parent / "custom_components/sveitsi_rinteet/frontend/sveitsi-rinteet-card.js"
NODE = shutil.which("node")

# Selaimen osat, joita kortti tarvitsee latautuessaan, ja yhden päivärivin piirto.
SCRIPT = """
const [card, link] = JSON.parse(require("fs").readFileSync(0, "utf8"));
let Card;
globalThis.window = globalThis;
globalThis.HTMLElement = class {};
globalThis.document = { querySelector: () => null };
globalThis.customElements = { get: () => undefined, define: (_name, cls) => { Card = cls; } };
(0, eval)(card);
const st = { entity_id: "sensor.x", state: "Suljettu", attributes: { open: false, date: "2026-12-24", note: "Jouluaatto", link } };
const t = { news: "Tiedote" };
console.log(Card.prototype._dayRow("today", "Tänään", st, { kind: "closed", pill: "Suljettu", sub: "" }, "fi", t));
"""


@pytest.mark.skipif(NODE is None, reason="Node puuttuu")
@pytest.mark.parametrize(
    ("link", "shown"),
    [
        ("https://sveitsinhiihtokeskus.fi/x/", True),
        ("javascript:alert(1)", False),
        (" javascript:alert(1)//https://", False),
        ("http://sveitsinhiihtokeskus.fi/x/", False),
        ("data:text/html,x", False),
        (None, False),
    ],
)
def test_note_link_must_be_https(link: str | None, shown: bool) -> None:
    data = json.dumps([CARD.read_text(encoding="utf-8"), link])
    html = subprocess.run([NODE, "-e", SCRIPT], input=data, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert "Jouluaatto" in html
    assert ("<a href=" in html) is shown
