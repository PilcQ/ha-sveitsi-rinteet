<img src="https://raw.githubusercontent.com/PilcQ/ha-sveitsi-rinteet/main/custom_components/sveitsi_rinteet/brand/icon.png" alt="Sveitsin rinteet -kuvake" width="96" align="right">

# Sveitsin rinteet (Hyvinkää) – Home Assistant

[![Validate](https://github.com/PilcQ/ha-sveitsi-rinteet/actions/workflows/validate.yml/badge.svg)](https://github.com/PilcQ/ha-sveitsi-rinteet/actions/workflows/validate.yml)
[![Tests](https://github.com/PilcQ/ha-sveitsi-rinteet/actions/workflows/tests.yml/badge.svg)](https://github.com/PilcQ/ha-sveitsi-rinteet/actions/workflows/tests.yml)
[![Marketplace](https://img.shields.io/badge/Marketplace-Default-41BDF5?logo=home-assistant&logoColor=white)](https://www.hacs.xyz/docs/marketplace/)
[![Release](https://img.shields.io/github/v/release/PilcQ/ha-sveitsi-rinteet)](https://github.com/PilcQ/ha-sveitsi-rinteet/releases/latest)
[![License](https://img.shields.io/github/license/PilcQ/ha-sveitsi-rinteet)](LICENSE)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5?logo=home-assistant&logoColor=white)](https://www.home-assistant.io/)
[![Asennuksia](https://img.shields.io/badge/dynamic/json?color=41BDF5&logo=home-assistant&logoColor=white&label=asennuksia&cacheSeconds=15600&url=https%3A%2F%2Fanalytics.home-assistant.io%2Fcustom_integrations.json&query=%24.sveitsi_rinteet.total)](https://analytics.home-assistant.io/)
[![Last commit](https://img.shields.io/github/last-commit/PilcQ/ha-sveitsi-rinteet)](https://github.com/PilcQ/ha-sveitsi-rinteet/commits/main)
[![Issues](https://img.shields.io/github/issues/PilcQ/ha-sveitsi-rinteet)](https://github.com/PilcQ/ha-sveitsi-rinteet/issues)
[![Stars](https://img.shields.io/github/stars/PilcQ/ha-sveitsi-rinteet?style=flat)](https://github.com/PilcQ/ha-sveitsi-rinteet/stargazers)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-pilcq-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/pilcq)

Näyttää Hyvinkään [Sveitsin hiihtokeskuksen](https://sveitsinhiihtokeskus.fi/rinteet/) rinnetilanteen
Home Assistantissa: avoimet hissit (x/5) ja rinteet (x/10), tämän ja huomisen päivän aukioloajat,
tiedon, onko rinne juuri nyt auki, sekä rinteiden sään Ilmatieteen laitokselta: lämpötila, tuntuu kuin,
tuuli, sateen todennäköisyys ja Hyvinkään luonnonlumi.
*Shows the open lifts, open slopes and opening hours of Sveitsi ski centre in Hyvinkää, Finland. English summary below.*

> Tämä on epävirallinen yhteisöprojekti, eikä Sveitsin hiihtokeskus ole tehnyt tai hyväksynyt sitä.

> [!TIP]
> **Sama näkymä puhelimeen ilman Home Assistantia:** [pilcq.github.io/sveitsi-rinteet-app/](https://pilcq.github.io/sveitsi-rinteet-app/)
>
> Ilmainen, ei vaadi sovelluskauppaa eikä kirjautumista. Näin saat sen aloitusnäytölle:
>
> - **iPhone ja iPad:** avaa osoite Safarissa, valitse **Jaa** (neliö ja nuoli ylös; uudemmissa
>   iOS-versioissa valikon **⋯** takana) → **Lisää Koti-valikkoon** → **Lisää**.
> - **Android:** avaa osoite Chromessa ja valitse **Asenna**, jos sivu ehdottaa sitä. Muuten valikko **⋮** →
>   **Lisää aloitusnäytölle** → **Asenna**.
>
> Lisätietoja: [sveitsi-rinteet-app](https://github.com/PilcQ/sveitsi-rinteet-app)

> 🌐 **Esittely kuvien kanssa:** [mitä integraatio tekee ja miten saat sen käyttöön](https://www.kulppalabs.fi/home-assistant/sveitsin-rinteet/) (Kulppa Labs)

## Asennus

### Marketplace (suositeltu, Home Assistant 2026.11 tai uudempi)

Home Assistantissa on nykyään sisäänrakennettu **Marketplace** (aiemmin HACS), eikä mitään
tarvitse asentaa ensin.

[![Avaa Sveitsin rinteet Marketplacessa](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=PilcQ&repository=ha-sveitsi-rinteet&category=integration)

1. Avaa integraatio yllä olevalla napilla tai avaa **Asetukset → Marketplace** ja hae `Sveitsin rinteet`.
2. Avaa **Sveitsin rinteet (Hyvinkää)**, valitse **Install** ja vahvista **Install**.

Integraatio on Marketplacen yleisessä katalogissa, joten linkkiä tai GitHub-tiliä ei tarvita.
Jos lisäsit sen aiemmin linkillä, sinun ei tarvitse tehdä mitään.
Päivitykset tulevat kohtaan **Asetukset → Päivitykset**. Päivityksen jälkeen Home Assistant
pyytää uudelleenkäynnistystä Korjaukset-kohdassa.

### HACS (Home Assistant 2026.10 tai vanhempi)

1. Avaa HACS ja hae `Sveitsin rinteet`.
2. Avaa **Sveitsin rinteet (Hyvinkää)**, valitse **Download** ja käynnistä Home Assistant uudelleen.

### Käsin

Kopioi `custom_components/sveitsi_rinteet` Home Assistantin `config/custom_components/`-kansioon ja käynnistä uudelleen.

## Käyttöönotto

**Asetukset → Laitteet ja palvelut → Lisää integraatio → Sveitsin rinteet (Hyvinkää)** ja vahvista.
Asetuksia ei ole.

## Entiteetit

Entiteettien id:t ovat samat Home Assistantin kielestä riippumatta.

| Entiteetti | Tila | Attribuutit |
|---|---|---|
| `sensor.sveitsi_hissit` | avoimien hissien määrä, esim. `2` | `total` (5), `text` (`2/5`), `change` (muutos edelliseen aukiolopäivään, esim. `1`, tai `null`), `change_since` (vertailupäivä) |
| `sensor.sveitsi_rinteet` | avoimien rinteiden määrä, esim. `2` | `total` (10), `text` (`2/10`), `change`, `change_since` |
| `sensor.sveitsi_aukiolo_tanaan` | `16–20` tai `Suljettu` | `open`, `opens`, `closes`, `note` (esim. `Jouluaatto`), `source`, `link`, `week` (7 päivää, jokaisella päivällä `weather`: `condition`, `description`, `temperature`, `temp_min`, `temp_max`, ja `hourly`: sama aukioloaika tunneittain) |
| `sensor.sveitsi_aukiolo_huomenna` | `10–18` tai `Suljettu` | kuten yllä, ilman `week` |
| `sensor.sveitsi_lampotila` | lämpötila (°C) rinteiden kohdalla, esim. `-5.2` | `condition` (esim. `snowy`), `description` (esim. `Heikkoa lumisadetta`), `symbol`, `forecast_time`, `uv_index` (UV-indeksi kokonaislukuna Helsinki Kumpulan mittauksesta, tai `null`), `forecast` (seuraavat 24 tuntia, ei tallennu historiaan) |
| `sensor.sveitsi_tuntuu_kuin` | kuluvan tunnin "tuntuu kuin" -lämpötila (°C) | |
| `sensor.sveitsi_tuuli` | tuulen nopeus (m/s) | |
| `sensor.sveitsi_tuulen_puuska` | tunnin kovin puuska (m/s) | |
| `sensor.sveitsi_sateen_todennakoisyys` | kuluvan tunnin sateen todennäköisyys (%) | |
| `sensor.sveitsi_luonnonlumi` | luonnonlumen syvyys (cm) Hyvinkäänkylän sääasemalla. **Ei kerro rinteiden lumesta**, joilla on usein myös tykkilunta. | `station`, `observation_time` |
| `sensor.sveitsi_tiedote` | hiihtokeskuksen uusimman tiedotteen otsikko, esim. `Isomäki ja alppimaa auki 16.12.` | `published`, `link` |
| `binary_sensor.sveitsi_auki_nyt` | `on`, kun rinne on auki juuri nyt | `hours_today` |
| `sensor.sveitsi_meininki` | sivun "Meininki"-mittari (oletuksena pois päältä) | `total`, `text` |

Hissi- ja rinnemäärillä on historia, joten niistä saa kaavion kauden etenemisestä.

## Kojelautakortti

Integraatiossa on oma valmis kortti, joka ladataan automaattisesti: erillistä asennusta tai
resurssin lisäystä ei tarvita.

<img src="https://raw.githubusercontent.com/PilcQ/ha-sveitsi-rinteet/main/images/card-preview.png" alt="Sveitsin rinteet -kortti tummassa teemassa: hissit, rinteet, aukioloajat, viikko ja sää" width="320">

Lisää kortti kojelautaan: **Muokkaa → Lisää kortti → Sveitsin rinteet**. Kortti näyttää:

- onko rinne auki juuri nyt, ja milloin se sulkeutuu tai avautuu
- lämpötilan ja sääkuvakkeen (aurinko, pilvi, lumisade, räntä…) otsikkopalkissa
- UV-indeksin otsikkopalkissa ja säätietojen alla, kun se on vähintään 3 (ks. [UV-indeksi](#uv-indeksi))
- avoimet hissit ja rinteet palkkeina (esim. 3/5 ja 4/10) ja muutoksen edelliseen aukiolopäivään (esim. *+1 eilisestä*)
- tämän ja huomisen päivän aukiolon sekä poikkeusaukiolot (esim. *Jouluaatto*) linkkeineen tiedotteeseen
- koko viikon aukiolot, jossa poikkeuspäivät on merkitty pisteellä, ja jokaisen päivän yllä sääkuvake ja
  keskilämpötila aukioloajalta (suljettuna päivänä klo 10–18) Ilmatieteen laitoksen ennusteesta
- päivän sään tunneittain, kun napautat viikkonäkymän päivää: kuvake, lämpötila ja sateen todennäköisyys
- tuntuu kuin, tuuli ja puuska, sade ja luonnonlumi. Aukioloaikana näkyy kuluvan tunnin sää (*Sää nyt*),
  muulloin seuraavan avaamishetken (*Sää tänään klo 16* tai *Sää huomenna klo 10*). Sade on suurin todennäköisyys
  aukioloaikana.

Kortin rivejä klikkaamalla aukeaa entiteetin tiedot. Kortti seuraa Home Assistantin teemaa
(vaalea ja tumma) ja kieltä (suomi, muilla kielillä englanti).

```yaml
type: custom:sveitsi-rinteet-card
title: Sveitsi
show_counters: true   # hissit ja rinteet
show_week: true       # viikon aukiolot
show_week_weather: true  # viikon päiväkohtainen sääkuvake ja lämpötila
show_weather: true    # lämpötila ja sää otsikossa
show_conditions: true # tuntuu kuin, tuuli, sade ja luonnonlumi
```

Kortti löytää integraation entiteetit itse. Jos olet vaihtanut entiteettien id:t, voit antaa ne
editorin *Entiteetit*-kohdassa tai YAML:ssa (`entities:` → `open_now`, `lifts`, `slopes`, `today`, `tomorrow`, `weather`,
`feels_like`, `wind`, `precipitation`, `snow`).

Jos kortti ei näy valikossa heti päivityksen jälkeen, käynnistä Home Assistant uudelleen ja päivitä selainikkuna.
Home Assistant -mobiilisovelluksessa tyhjennä välimuisti: **Asetukset → Mobiilisovellus (Companion app) →
Vianetsintä (Debugging) → Reset frontend cache**, ja avaa sovellus uudelleen.

### UV-indeksi

UV-indeksi kertoo, kuinka voimakasta auringon ihoa polttava säteily on. Mitä suurempi luku, sitä nopeammin iho palaa.
Lumi heijastaa säteilyä, joten aurinkoisena kevätpäivänä rinteessä sitä saa enemmän kuin luku kertoo.

| UV-indeksi | Kortissa | Taso | Kortin ohje |
|---|---|---|---|
| 0–2 | ei näy | heikko | |
| 3–5 | keltainen | kohtalainen | Suojakerroin suositeltava |
| 6–7 | oranssi | voimakas | Suojaudu auringolta |
| 8 tai yli | punainen | hyvin voimakas | Vältä keskipäivän aurinkoa |

Keskitalvella ja illalla UV on yleensä alle 3, joten se ei näy kortissa. Luku on Ilmatieteen laitoksen **mittaus**
Helsingin Kumpulasta, noin 50 km rinteiltä, eikä ennuste. Pilvisyys voi siis olla Hyvinkäällä erilainen.
Yli tunnin vanhaa mittausta ei näytetä. Automaatioissa luku on `sensor.sveitsi_lampotila`-entiteetin attribuutti `uv_index`.

## Ilmoitus uudesta tiedotteesta

Blueprint lähettää puhelimeen ilmoituksen, kun hiihtokeskus julkaisee uuden tiedotteen. Napautus avaa koko tiedotteen.

[![Tuo blueprint Home Assistantiin](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-sveitsi-rinteet%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsveitsi_rinteet%2Fuusi_tiedote.yaml)

Tuo blueprint, valitse **Luo automaatio**, valitse puhelin ja tallenna. Kohtaan *Vain nämä sanat* voi kirjoittaa esimerkiksi
`auki, aukiolo, suljettu, rinne`, jos et halua ilmoituksia muista aiheista. Voit kokeilla ilmoitusta automaation
valikosta (⋮) kohdasta **Suorita toiminnot**. Jos Home Assistant on sammuksissa, kun tiedote julkaistaan, siitä ei tule ilmoitusta.

Blueprint: [`uusi_tiedote.yaml`](blueprints/automation/sveitsi_rinteet/uusi_tiedote.yaml)

<a id="ilmoitus-uudesta-rinteestä-tai-hissistä"></a>

## Ilmoitus rinteiden ja hissien muutoksista

Tämä blueprint lähettää puhelimeen ilmoituksen, kun Sveitsissä avataan tai suljetaan rinteitä tai hissejä, esimerkiksi
*Rinteitä auki 5/10 (+1)*. Illan sulkemisesta ja samojen rinteiden avaamisesta aamulla ei ilmoiteta.
Tarvitset integraation version 0.8.0 tai uudemman.

[![Tuo blueprint Home Assistantiin](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-sveitsi-rinteet%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fsveitsi_rinteet%2Fuusi_rinne.yaml)

Tuo blueprint, valitse **Luo automaatio**, valitse puhelin ja tallenna. Jos toit blueprintin ennen 24.12.2026, tuo se
uudelleen samalla painikkeella, niin saat ilmoitukset myös sulkeutumisista.

Blueprint: [`uusi_rinne.yaml`](blueprints/automation/sveitsi_rinteet/uusi_rinne.yaml)

## Muut korttiesimerkit

Jos haluat koota näkymän Home Assistantin omista korteista, lisää kortti kohdassa **Muokkaa → Lisää kortti → Manuaalinen**, ja liitä YAML.

```yaml
type: entities
title: Sveitsi
entities:
  - entity: binary_sensor.sveitsi_auki_nyt
  - type: attribute
    entity: sensor.sveitsi_hissit
    attribute: text
    name: Hissit
    icon: mdi:gondola
  - type: attribute
    entity: sensor.sveitsi_rinteet
    attribute: text
    name: Rinteet
    icon: mdi:ski
  - entity: sensor.sveitsi_aukiolo_tanaan
    name: Tänään
  - entity: sensor.sveitsi_aukiolo_huomenna
    name: Huomenna
```

Viikon aukiolot Markdown-korttina. Liitä alla oleva YAML kortin **koodieditoriin** (*Näytä koodieditori*).
Jos käytät visuaalista editoria, liitä *Sisältö*-kenttään vain `content:`-kohdan rivit ilman sisennystä.
Kortti etsii aukiolosensorin itse, joten se toimii, vaikka entiteetin id olisi eri.

```yaml
type: markdown
title: Sveitsin aukiolot
content: |
  {% set ns = namespace(week=[]) %}
  {% for e in integration_entities('sveitsi_rinteet') if state_attr(e, 'week') %}{% set ns.week = state_attr(e, 'week') %}{% endfor %}
  {% for d in ns.week %}
  - **{{ d.weekday | capitalize }} {{ d.date[8:10] | int }}.{{ d.date[5:7] | int }}.** {{ d.hours or '?' }}{% if d.note %} ({{ d.note }}){% endif %}
  {% else %}
  Aukioloaikoja ei löytynyt.
  {% endfor %}
```

Jos asensit version 0.1.1 tai vanhemman, entiteettien id:t voivat olla muotoa
`sensor.sveitsin_hiihtokeskus_…`. Saat yllä olevat id:t poistamalla integraation ja lisäämällä sen uudelleen,
tai vaihda id:t korttiin.

## Miten data haetaan

Sveitsin hiihtokeskuksella ei ole avointa rajapintaa. Integraatio lukee:

1. **[Rinteet-sivun](https://sveitsinhiihtokeskus.fi/rinteet/)** laskurit *Avoimet hissit* ja *Avoimet rinteet*
   sekä yläkulman *Tänään*-aukiolon, 15 minuutin välein.
2. **[Viikkoaukiolot](https://sveitsinhiihtokeskus.fi/ota-yhteytta/#aukiolot)** (Ma–Su), tunnin välein.
3. **[Tiedotteiden](https://sveitsinhiihtokeskus.fi/ajankohtaista/)** poikkeusaukiolot, kuten
   "24.12. Jouluaatto Suljettu" tai "26.-27.12. 10-18", sekä uusimman tiedotteen otsikko, tunnin välein. Vuokraamon ja parkkipaikan
   aukioloja ei lueta.

4. **[Ilmatieteen laitoksen avoimen datan](https://www.ilmatieteenlaitos.fi/avoin-data)** sääennuste
   rinteiden kohdalle (lämpötila, sääsymboli, tuntuu kuin, tuuli, puuska ja sateen todennäköisyys), puolen tunnin välein.
   Tieto on lähimmän tasatunnin ennuste. Luonnonlumi on **mittaus** Hyvinkäänkylän sääasemalta, noin 5 km rinteiltä.
   [UV-indeksi](#uv-indeksi) on **mittaus** Helsingin Kumpulasta, noin 50 km rinteiltä.
   Lähde: Ilmatieteen laitos, lisenssi [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Päivän aukiolo valitaan tässä järjestyksessä: sivun *Tänään suljettu* → tiedotteen poikkeus →
sivun *Tänään*-kellonajat → viikkoaukiolo. Attribuutti `source` kertoo, mistä tieto tuli
(`sivu`, `poikkeus` tai `viikko`), ja `link` vie tiedotteeseen.

Lähteet haetaan rinnakkain, ja yksi haku kestää enintään 15 sekuntia. Jos muu kuin Rinteet-sivun haku epäonnistuu,
se ei vaikuta muihin tietoihin, ja sitä yritetään uudelleen vartin kuluttua. Jos Rinteet-sivua ei saada, viimeisin
tilanne näytetään enintään tunnin ajan. Sen jälkeen sensorit ovat *ei saatavilla*, kunnes haku taas onnistuu.

Jos laskuria ei löydy, sen sensori näyttää *ei saatavilla*, ja muut toimivat normaalisti.
Jos hiihtokeskus muuttaa sivujensa rakennetta tai kirjoittaa tiedotteen poikkeavasti, tee
[issue](https://github.com/PilcQ/ha-sveitsi-rinteet/issues).

## Vianetsintä

| Ongelma | Mitä tehdä |
|---|---|
| "Sivulle sveitsinhiihtokeskus.fi ei saatu yhteyttä" | Tarkista, että [rinteet-sivu](https://sveitsinhiihtokeskus.fi/rinteet/) avautuu selaimessa, ja yritä uudelleen. |
| Hissien tai rinteiden määrä on *ei saatavilla* | Laskuria ei ole sivulla. Näin voi käydä kauden ulkopuolella. |
| Aukiolo on väärin | Katso attribuutit `source` ja `link`: ne kertovat, mistä tieto luettiin. |
| Lämpötila, tuuli tai lumi puuttuu | Ilmatieteen laitokselta ei saatu tuoretta tietoa. Haku yritetään uudelleen vartin välein. |
| Kortti ei näy | Katso ohje kohdasta [Kojelautakortti](#kojelautakortti). |

Ongelmailmoitukseen kannattaa liittää vianmääritystiedot: integraatiomerkinnän valikko (⋮) →
**Lataa diagnostiikka**. Tiedostossa on vain hiihtokeskuksen sivuilta ja ennusteesta luettuja tietoja.
Ilmoita ongelmasta [GitHubissa](https://github.com/PilcQ/ha-sveitsi-rinteet/issues).

## Poistaminen

1. Poista Sveitsin rinteet -kortit kojelaudoilta.
2. **Asetukset → Laitteet ja palvelut → Sveitsin rinteet (Hyvinkää)**: valitse valikosta (⋮) **Poista**.
3. Poista integraatio Marketplacesta. Jos asensit sen käsin, poista kansio `config/custom_components/sveitsi_rinteet`.
4. Käynnistä Home Assistant uudelleen.

## English

Unofficial integration for [Sveitsi ski centre](https://sveitsinhiihtokeskus.fi) in Hyvinkää, Finland.
On Home Assistant 2026.11+ go to **Settings → Marketplace**, search for `Sveitsin rinteet` and select **Install**.
On older versions search for it in HACS and select **Download**. Then add the integration (no options).
You get the number of open lifts and slopes (with totals), today's and tomorrow's opening hours
(or *Suljettu* = closed, including holiday exceptions read from the centre's news posts), and an
*open now* binary sensor, plus the weather at the slopes from the Finnish Meteorological Institute's open data
(CC BY 4.0): temperature, feels like, wind, gusts and chance of precipitation. Natural snow depth is measured at a
weather station about 5 km away and does not describe the slopes. The UV index is measured in Kumpula, Helsinki
(about 50 km away) and appears on the card from 3 upwards: yellow 3–5 (moderate), orange 6–7 (high), red 8+ (very high). Slope data is scraped from the public website.
A ready-made dashboard card is bundled and loaded automatically: **Add card → Sveitsin rinteet**
(`type: custom:sveitsi-rinteet-card`).
The latest news headline is a sensor too, with a [blueprint](#ilmoitus-uudesta-tiedotteesta) that notifies your phone.
Another [blueprint](#ilmoitus-rinteiden-ja-hissien-muutoksista) notifies you when slopes or lifts open or close.

The same view is also available as a free phone web app without Home Assistant: open
[pilcq.github.io/sveitsi-rinteet-app/](https://pilcq.github.io/sveitsi-rinteet-app/) and add it to your home screen
(iPhone: Safari → **Share** → **Add to Home Screen**; Android: Chrome → **⋮** → **Add to Home screen** → **Install**).

## Kehitys

```bash
pip install -r requirements_test.txt
pytest
```

Uusi versio: päivitä `version` tiedostoon `custom_components/sveitsi_rinteet/manifest.json`, ja
luo samanniminen tagi (esim. `v0.1.1`). Release-workflow tekee GitHub-julkaisun automaattisesti.
Julkaisuun liitetään aina `sveitsi_rinteet.zip` (Marketplace asentaa tästä ja laskee lataukset)
ja kortti erillisenä `sveitsi-rinteet-card.js`-tiedostona. Sama tapahtuu, jos julkaisu tehdään käsin GitHubissa.

## Tue kehitystä / Support

Lisää integraatioita ja puhelinsovelluksia: [Kulppa Labs](https://www.kulppalabs.fi/home-assistant/).

Viat ja toiveet / *Bugs and ideas:* [GitHub Issues](https://github.com/PilcQ/ha-sveitsi-rinteet/issues)

Jos integraatiosta on iloa, voit tarjota kahvit / *If you find this useful, you can buy me a coffee:*

[![Buy me a coffee](https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=&slug=pilcq&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff)](https://buymeacoffee.com/pilcq)

Lisenssi: MIT
