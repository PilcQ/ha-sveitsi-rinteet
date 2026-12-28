/*
 * Sveitsin rinteet -kortti (Hyvinkää).
 * Integraatio sveitsi_rinteet lataa tämän tiedoston automaattisesti, joten erillistä asennusta ei tarvita.
 * Kortti löytyy kojelaudan editorista: Lisää kortti → Sveitsin rinteet.
 */

const CARD_VERSION = "0.8.3";
const DOMAIN = "sveitsi_rinteet";

// Oletusentiteetit (id:t ovat kiinteät) ja vastaavat translation_key:t varahakua varten.
const ENTITIES = {
  open_now: { id: "binary_sensor.sveitsi_auki_nyt", key: "open_now" },
  lifts: { id: "sensor.sveitsi_hissit", key: "lifts" },
  slopes: { id: "sensor.sveitsi_rinteet", key: "slopes" },
  today: { id: "sensor.sveitsi_aukiolo_tanaan", key: "hours_today" },
  tomorrow: { id: "sensor.sveitsi_aukiolo_huomenna", key: "hours_tomorrow" },
  weather: { id: "sensor.sveitsi_lampotila", key: "temperature" },
  feels_like: { id: "sensor.sveitsi_tuntuu_kuin", key: "feels_like" },
  wind: { id: "sensor.sveitsi_tuuli", key: "wind" },
  precipitation: { id: "sensor.sveitsi_sateen_todennakoisyys", key: "precipitation_probability" },
  snow: { id: "sensor.sveitsi_luonnonlumi", key: "natural_snow" },
};

// Home Assistantin sääolosuhde → kuvake.
const WEATHER_ICONS = {
  sunny: "mdi:weather-sunny",
  "clear-night": "mdi:weather-night",
  partlycloudy: "mdi:weather-partly-cloudy",
  "partlycloudy-night": "mdi:weather-night-partly-cloudy",
  cloudy: "mdi:weather-cloudy",
  rainy: "mdi:weather-rainy",
  pouring: "mdi:weather-pouring",
  snowy: "mdi:weather-snowy",
  "snowy-rainy": "mdi:weather-snowy-rainy",
  lightning: "mdi:weather-lightning",
  "lightning-rainy": "mdi:weather-lightning-rainy",
  fog: "mdi:weather-fog",
};

const TEXTS = {
  fi: {
    title: "Sveitsi",
    open_now: "Auki nyt",
    closed_now: "Suljettu nyt",
    closed_today: "Suljettu tänään",
    opens_at: "Avautuu klo {t}",
    lifts: "Hissit",
    slopes: "Rinteet",
    today: "Tänään",
    tomorrow: "Huomenna",
    pill_open: "AUKI",
    pill_open_now: "AUKI NYT",
    pill_opens: "AVAUTUU",
    pill_ended: "PÄÄTTYNYT",
    pill_closed: "SULJETTU",
    pill_unknown: "EI TIETOA",
    closes_in: "sulkeutuu klo {t} ({d})",
    opens_in: "avautuu klo {t} ({d})",
    day_ended: "päivä päättyi klo {t}",
    no_hours: "Ei aukioloa",
    unknown: "Aukioloa ei löytynyt",
    exception: "Poikkeusaukiolo",
    news: "Tiedote",
    week: "Viikko",
    closed_short: "kiinni",
    since_yesterday: "eilisestä",
    since_day: "{d} jälkeen",
    change_info: "Muutos edelliseen aukiolopäivään ({d})",
    hourly: "Näytä sää tunneittain",
    hourly_open: "klo {h}",
    hourly_rain: "Sateen todennäköisyys",
    updated: "Päivitetty {d} sitten",
    just_now: "Päivitetty juuri nyt",
    missing: "Sveitsin rinteet -integraatiota ei löytynyt. Lisää se kohdassa Asetukset → Laitteet ja palvelut.",
    min: "min",
    h: "h",
    d: "pv",
    weather_src: "Sää: Ilmatieteen laitos",
    weather_today: "Sää tänään klo {t}",
    weather_tomorrow: "Sää huomenna klo {t}",
    weather_now: "Sää nyt",
    feels_like: "Tuntuu kuin",
    wind: "Tuuli",
    wind_gust: "Tuuli (puuska)",
    precipitation: "Sade",
    precipitation_info: "Sateen suurin todennäköisyys aukioloaikana",
    uv: "UV-indeksi",
    uv_moderate: "kohtalainen",
    uv_high: "voimakas",
    uv_very_high: "hyvin voimakas",
    uv_moderate_tip: "Suojakerroin suositeltava",
    uv_high_tip: "Suojaudu auringolta",
    uv_very_high_tip: "Vältä keskipäivän aurinkoa",
    snow: "Luonnonlunta",
    snow_info: "Luonnonlumi sääasemalla {s}, ei rinteiden lumi",
    picker_name: "Sveitsin rinteet",
    picker_desc: "Hyvinkään Sveitsin hissit, rinteet ja aukiolot yhdellä kortilla.",
  },
  en: {
    title: "Sveitsi",
    open_now: "Open now",
    closed_now: "Closed now",
    closed_today: "Closed today",
    opens_at: "Opens at {t}",
    lifts: "Lifts",
    slopes: "Slopes",
    today: "Today",
    tomorrow: "Tomorrow",
    pill_open: "OPEN",
    pill_open_now: "OPEN NOW",
    pill_opens: "OPENS",
    pill_ended: "ENDED",
    pill_closed: "CLOSED",
    pill_unknown: "UNKNOWN",
    closes_in: "closes at {t} ({d})",
    opens_in: "opens at {t} ({d})",
    day_ended: "closed at {t}",
    no_hours: "Not open",
    unknown: "No opening hours found",
    exception: "Exception",
    news: "News",
    week: "Week",
    closed_short: "closed",
    since_yesterday: "vs. yesterday",
    since_day: "vs. {d}",
    change_info: "Change from the previous open day ({d})",
    hourly: "Show hourly weather",
    hourly_open: "{h}",
    hourly_rain: "Chance of precipitation",
    updated: "Updated {d} ago",
    just_now: "Updated just now",
    missing: "Sveitsi slopes integration not found. Add it under Settings → Devices & services.",
    min: "min",
    h: "h",
    d: "d",
    weather_src: "Weather: FMI",
    weather_today: "Weather today at {t}",
    weather_tomorrow: "Weather tomorrow at {t}",
    weather_now: "Weather now",
    feels_like: "Feels like",
    wind: "Wind",
    wind_gust: "Wind (gust)",
    precipitation: "Rain/snow",
    precipitation_info: "Highest chance of precipitation during opening hours",
    uv: "UV index",
    uv_moderate: "moderate",
    uv_high: "high",
    uv_very_high: "very high",
    uv_moderate_tip: "Sunscreen recommended",
    uv_high_tip: "Protect yourself from the sun",
    uv_very_high_tip: "Avoid the midday sun",
    snow: "Natural snow",
    snow_info: "Natural snow at weather station {s}, not on the slopes",
    picker_name: "Sveitsi slopes",
    picker_desc: "Lifts, slopes and opening hours of Sveitsi ski centre, Hyvinkää.",
  },
};

const WEEKDAYS = {
  fi: ["su", "ma", "ti", "ke", "to", "pe", "la"],
  en: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
};

const ICONS = {
  open: "mdi:check-bold",
  closed: "mdi:close-thick",
  opens: "mdi:clock-outline",
  ended: "mdi:weather-night",
  unknown: "mdi:help",
  tomorrow: "mdi:calendar-arrow-right",
};

// UV-indeksi näytetään vasta arvosta 3 alkaen. Taso → [raja, värin ja tekstien avain].
const UV_LEVELS = [[8, "very_high"], [6, "high"], [3, "moderate"]];

/** Lämpötila-anturin UV-indeksi ja sen taso, tai null kun UV on alle 3 tai tieto puuttuu. */
function uvInfo(st) {
  if (!st || ["unknown", "unavailable"].includes(st.state)) return null;
  const raw = st.attributes && st.attributes.uv_index;
  const value = typeof raw === "number" || (typeof raw === "string" && raw !== "") ? Math.round(Number(raw)) : NaN;
  if (!Number.isFinite(value)) return null;
  const level = UV_LEVELS.find(([min]) => value >= min);
  return level ? { value, level: level[1] } : null;
}

function lang(hass) {
  const language = (hass && hass.language) || "fi";
  return language.startsWith("fi") ? "fi" : "en";
}

function fmt(str, vars) {
  return str.replace(/\{(\w+)\}/g, (_, k) => (vars[k] !== undefined ? vars[k] : ""));
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

let TIME_ZONE;

function clockText(iso) {
  // "16" tai "16.30" suomalaiseen tapaan, Home Assistantin aikavyöhykkeellä.
  let h;
  let m;
  try {
    const parts = new Intl.DateTimeFormat("fi-FI", { hour: "numeric", minute: "2-digit", hourCycle: "h23", timeZone: TIME_ZONE })
      .formatToParts(new Date(iso));
    h = Number(parts.find((p) => p.type === "hour").value);
    m = Number(parts.find((p) => p.type === "minute").value);
  } catch (e) {
    const d = new Date(iso);
    h = d.getHours();
    m = d.getMinutes();
  }
  return m ? `${h}.${String(m).padStart(2, "0")}` : String(h);
}

function durationText(ms, t) {
  const mins = Math.max(1, Math.round(ms / 60000));
  if (mins < 60) return `${mins} ${t.min}`;
  const h = Math.floor(mins / 60);
  if (h >= 24) return `${Math.floor(h / 24)} ${t.d}`;
  const m = mins % 60;
  return m ? `${h} ${t.h} ${m} ${t.min}` : `${h} ${t.h}`;
}

function dayLabel(isoDate, l) {
  if (!isoDate) return "";
  const [y, m, d] = isoDate.split("-").map(Number);
  const wd = WEEKDAYS[l][new Date(y, m - 1, d).getDay()];
  return `${wd} ${d}.${m}.`;
}

class SveitsiRinteetCard extends HTMLElement {
  static getStubConfig() {
    return { title: "Sveitsi" };
  }

  static getConfigForm() {
    const entity = (domain) => ({ entity: { filter: { domain, integration: DOMAIN } } });
    return {
      schema: [
        { name: "title", selector: { text: {} } },
        {
          type: "grid",
          name: "",
          schema: [
            { name: "show_counters", selector: { boolean: {} } },
            { name: "show_week", selector: { boolean: {} } },
            { name: "show_week_weather", selector: { boolean: {} } },
            { name: "show_weather", selector: { boolean: {} } },
            { name: "show_conditions", selector: { boolean: {} } },
          ],
        },
        {
          type: "expandable",
          name: "entities",
          title: "Entiteetit / Entities",
          schema: [
            { name: "open_now", selector: entity("binary_sensor") },
            { name: "lifts", selector: entity("sensor") },
            { name: "slopes", selector: entity("sensor") },
            { name: "today", selector: entity("sensor") },
            { name: "tomorrow", selector: entity("sensor") },
            { name: "weather", selector: entity("sensor") },
          ],
        },
      ],
      computeLabel: (s) =>
        ({
          title: "Otsikko / Title",
          show_counters: "Hissit ja rinteet / Lifts and slopes",
          show_week: "Viikon aukiolot / Week",
          show_week_weather: "Viikon sääennuste / Week forecast",
          show_weather: "Sää / Weather",
          show_conditions: "Tuuli, sade ja lumi / Wind, rain and snow",
          weather: "Lämpötila / Temperature",
          open_now: "Auki nyt / Open now",
          lifts: "Hissit / Lifts",
          slopes: "Rinteet / Slopes",
          today: "Aukiolo tänään / Hours today",
          tomorrow: "Aukiolo huomenna / Hours tomorrow",
        })[s.name],
    };
  }

  setConfig(config) {
    if (!config) throw new Error("Invalid configuration");
    this._config = { show_counters: true, show_week: true, show_week_weather: true, show_weather: true, show_conditions: true, ...config, entities: { ...(config.entities || {}) } };
    this._signature = null;
    if (this._hass) this._render();
  }

  set hass(hass) {
    this._hass = hass;
    const ids = this._ids();
    // Piirretään uudelleen vain, kun omat entiteetit muuttuvat (tai minuutti vaihtuu laskureita varten).
    const sig = Object.values(ids).map((id) => hass.states[id]).concat(Math.floor(Date.now() / 60000), hass.language);
    if (this._signature && sig.every((v, i) => v === this._signature[i])) return;
    this._signature = sig;
    this._render();
  }

  getCardSize() {
    return 7;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  _ids() {
    const hass = this._hass;
    const out = {};
    for (const [name, def] of Object.entries(ENTITIES)) {
      const configured = this._config.entities[name] || this._config[name];
      if (configured) {
        out[name] = configured;
      } else if (hass.states[def.id]) {
        out[name] = def.id;
      } else {
        const found = Object.values(hass.entities || {}).find(
          (e) => e.platform === DOMAIN && e.translation_key === def.key,
        );
        out[name] = found ? found.entity_id : def.id;
      }
    }
    return out;
  }

  _moreInfo(entityId) {
    const ev = new Event("hass-more-info", { bubbles: true, composed: true });
    ev.detail = { entityId };
    this.dispatchEvent(ev);
  }

  _todayStatus(st, t) {
    if (!st || st.state === "unavailable" || st.state === "unknown") {
      return { kind: "unknown", pill: t.pill_unknown, sub: t.unknown };
    }
    const a = st.attributes;
    if (a.open === false) return { kind: "closed", pill: t.pill_closed, sub: t.no_hours };
    if (!a.opens || !a.closes) return { kind: "unknown", pill: t.pill_unknown, sub: esc(st.state) };
    const now = Date.now();
    const opens = new Date(a.opens).getTime();
    const closes = new Date(a.closes).getTime();
    if (now < opens) {
      return { kind: "opens", pill: t.pill_opens, sub: fmt(t.opens_in, { t: clockText(a.opens), d: durationText(opens - now, t) }) };
    }
    if (now < closes) {
      return { kind: "open", pill: t.pill_open_now, sub: fmt(t.closes_in, { t: clockText(a.closes), d: durationText(closes - now, t) }) };
    }
    return { kind: "ended", pill: t.pill_ended, sub: fmt(t.day_ended, { t: clockText(a.closes) }) };
  }

  _tomorrowStatus(st, t) {
    if (!st || st.state === "unavailable" || st.state === "unknown") {
      return { kind: "unknown", pill: t.pill_unknown, sub: t.unknown };
    }
    const a = st.attributes;
    if (a.open === false) return { kind: "closed", pill: t.pill_closed, sub: t.no_hours };
    return { kind: "tomorrow", pill: t.pill_open, sub: "" };
  }

  _dayRow(name, label, st, status, l, t) {
    const a = (st && st.attributes) || {};
    const hours = st && a.open !== false && !["unknown", "unavailable"].includes(st.state) ? st.state : null;
    const chips = [];
    if (hours) chips.push(`<span class="chip"><ha-icon icon="mdi:clock-outline"></ha-icon>${esc(hours)}</span>`);
    if (a.source === "poikkeus") chips.push(`<span class="chip warn"><ha-icon icon="mdi:alert-circle-outline"></ha-icon>${t.exception}</span>`);
    // esc() ei estä javascript:-osoitetta, ja kortille voi valita minkä tahansa entiteetin.
    const link = typeof a.link === "string" && a.link.startsWith("https://") ? a.link : null;
    const note = a.note
      ? `<div class="note">${esc(a.note)}${link ? ` · <a href="${esc(link)}" target="_blank" rel="noopener">${t.news} ›</a>` : ""}</div>`
      : "";
    const icon = status.kind === "tomorrow" ? ICONS.tomorrow : ICONS[status.kind];
    return `
      <div class="row" data-entity="${esc(st ? st.entity_id : "")}">
        <div class="status ${status.kind}"><ha-icon icon="${icon}"></ha-icon></div>
        <div class="main">
          <div class="line">
            <span class="name">${label} <span class="date">${dayLabel(a.date, l)}</span></span>
            <span class="pill ${status.kind}">${status.pill}</span>
          </div>
          ${status.sub ? `<div class="sub"><span class="dot ${status.kind}"></span>${status.sub}</div>` : ""}
          ${chips.length ? `<div class="chips">${chips.join("")}</div>` : ""}
          ${note}
        </div>
      </div>`;
  }

  // Muutos edelliseen aukiolopäivään. Suljettuna päivänä ja muuttumattomana sitä ei näytetä.
  _change(st, today, l, t) {
    const { change, change_since: since } = st.attributes;
    const date = today && today.attributes.date;
    if (!change || !since || !date || today.attributes.open !== true) return "";
    const days = Math.round((Date.parse(date) - Date.parse(since)) / 86400000);
    const label = dayLabel(since, l);
    return `
      <div class="change ${change > 0 ? "up" : "down"}" title="${esc(fmt(t.change_info, { d: label }))}">
        <b>${change > 0 ? "+" : "−"}${Math.abs(change)}</b><span>${days === 1 ? t.since_yesterday : fmt(t.since_day, { d: label })}</span>
      </div>`;
  }

  _counter(name, label, icon, st, today, l, t) {
    const ok = st && !["unknown", "unavailable"].includes(st.state);
    const open = ok ? Number(st.state) : 0;
    const total = ok && st.attributes.total ? Number(st.attributes.total) : null;
    const segs = total
      ? Array.from({ length: total }, (_, i) => `<span class="seg${i < open ? " on" : ""}"></span>`).join("")
      : "";
    return `
      <div class="counter" data-entity="${esc(st ? st.entity_id : "")}">
        <div class="counter-head"><ha-icon icon="${icon}"></ha-icon><span>${label}</span></div>
        <div class="counter-line">
          <div class="counter-value">${ok ? open : "–"}<span class="of">${total ? ` / ${total}` : ""}</span></div>
          ${ok ? this._change(st, today, l, t) : ""}
        </div>
        <div class="segs">${segs}</div>
      </div>`;
  }

  _week(st, l, t) {
    const week = (st && st.attributes.week) || [];
    if (!week.length) return "";
    const showWx = this._config.show_week_weather && week.some((d) => d.weather);
    const wx = showWx
      ? week
          .map((d) => {
            const w = d.weather;
            if (!w) return `<div class="wx"></div>`;
            const icon = WEATHER_ICONS[w.condition] || "mdi:thermometer";
            const tip = [w.description, `${Math.round(w.temp_min)}…${Math.round(w.temp_max)} °C`].filter(Boolean).join(", ");
            return `<div class="wx" title="${esc(tip)}"><ha-icon icon="${esc(icon)}"></ha-icon><span>${Math.round(w.temperature)}°</span></div>`;
          })
          .join("")
      : "";
    const days = week
      .map((d, i) => {
        const closed = !d.hours || d.hours.toLowerCase().startsWith("suljettu");
        const [, m, dd] = (d.date || "").split("-").map(Number);
        const wd = dayLabel(d.date, l).split(" ")[0];
        const hourly = showWx && d.hourly && d.hourly.length > 0;
        const selected = hourly && d.date === this._day;
        const button = hourly
          ? ` role="button" tabindex="0" data-day="${esc(d.date)}" aria-expanded="${selected}" title="${esc([d.note, t.hourly].filter(Boolean).join(" · "))}"`
          : ` title="${esc(d.note || "")}"`;
        return `
          <div class="day${i === 0 ? " current" : ""}${closed ? " closed" : ""}${d.note ? " special" : ""}${selected ? " selected" : ""}"${button}>
            <span class="wd">${esc(wd)}</span>
            <span class="dd">${dd}.${m}.</span>
            <span class="hh">${closed ? t.closed_short : esc(d.hours)}</span>
            ${hourly ? `<ha-icon class="more" icon="${selected ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon>` : ""}
          </div>`;
      })
      .join("");
    return `<div class="week" aria-label="${esc(t.week)}">${wx}${days}</div>${showWx ? this._hourly(week.find((d) => d.date === this._day), l, t) : ""}`;
  }

  // Valitun päivän sää tunneittain aukioloajalta (suljettuna päivänä klo 10–18).
  _hourly(d, l, t) {
    if (!d || !d.hourly || !d.hourly.length) return "";
    const closed = !d.hours || d.hours.toLowerCase().startsWith("suljettu");
    const heading = [`${dayLabel(d.date, l)} ${closed ? t.closed_short : fmt(t.hourly_open, { h: d.hours })}`, d.note].filter(Boolean).join(" · ");
    const hours = d.hourly
      .map((h) => {
        const temp = Math.round(h.temperature);
        const rain = typeof h.precipitation_probability === "number" ? Math.round(h.precipitation_probability) : null;
        return `
          <div class="hour">
            <span class="hour-time">${clockText(h.time)}</span>
            <ha-icon icon="${esc(WEATHER_ICONS[h.condition] || "mdi:thermometer")}"></ha-icon>
            <span class="hour-temp${temp < 0 ? " frost" : ""}">${String(temp === 0 ? 0 : temp).replace("-", "−")}°</span>
            <span class="hour-rain${rain >= 50 ? " wet" : ""}" title="${t.hourly_rain}">${rain === null ? "" : `${rain}%`}</span>
          </div>`;
      })
      .join("");
    return `<div class="hourly"><div class="hourly-title">${esc(heading)}</div><div class="hours">${hours}</div></div>`;
  }

  _toggleDay(date) {
    this._day = this._day === date ? null : date;
    this._render();
    const day = this.shadowRoot.querySelector(`[data-day="${date}"]`);
    if (day) day.focus({ preventScroll: true });
  }

  _uvPill(st, id, t) {
    const uv = this._config.show_weather && uvInfo(st);
    if (!uv) return "";
    return `
      <div class="uv ${uv.level}" data-entity="${esc(id)}" title="${esc(`${t.uv}: ${uv.value} (${t[`uv_${uv.level}`]})`)}">
        <ha-icon icon="mdi:sun-wireless"></ha-icon><span>UV ${uv.value}</span>
      </div>`;
  }

  _weather(st, id) {
    if (!this._config.show_weather || !st || ["unknown", "unavailable"].includes(st.state)) return "";
    const value = Number(st.state);
    if (Number.isNaN(value)) return "";
    const a = st.attributes;
    const icon = WEATHER_ICONS[a.condition] || a.icon || "mdi:thermometer";
    const unit = a.unit_of_measurement || "°C";
    return `
      <div class="weather" data-entity="${esc(id)}" title="${esc(a.description || "")}">
        <ha-icon icon="${esc(icon)}"></ha-icon>
        <span class="temp">${Math.round(value)}<span class="unit">${esc(unit)}</span></span>
      </div>`;
  }

  // Aukioloaikana näytetään kuluvan tunnin sää, muulloin seuraavan avaamishetken (tänään tai huomenna).
  _conditions(s, ids, t) {
    if (!this._config.show_conditions) return "";
    const HOUR = 3600000;
    const now = Date.now();
    const ok = (st) => st && !["unknown", "unavailable"].includes(st.state);
    const forecast = ((ok(s.weather) && s.weather.attributes.forecast) || []).map((f) => ({ ...f, at: new Date(f.time).getTime() }));
    const nearest = (at) => {
      const hour = forecast.reduce((a, b) => (a && Math.abs(a.at - at) <= Math.abs(b.at - at) ? a : b), null);
      return hour && Math.abs(hour.at - at) <= 1.5 * HOUR ? hour : null;
    };
    const day = (st, heading) => {
      const a = (st && st.attributes) || {};
      return a.opens && a.closes ? { opens: new Date(a.opens).getTime(), closes: new Date(a.closes).getTime(), iso: a.opens, heading } : null;
    };
    // Seuraava aukiolo. Jos ennuste ei yllä sinne asti, näytetään nykyhetki.
    let next = [day(s.today, t.weather_today), day(s.tomorrow, t.weather_tomorrow)].find((d) => d && now < d.closes);
    if (next && now < next.opens && !nearest(next.opens)) next = null;
    const before = next && now < next.opens;
    const target = before ? next.opens : now;
    const hour = nearest(target);
    const num = (v) => (typeof v === "number" && Number.isFinite(v) ? Math.round(v) : null);
    const minus = (v) => String(v === 0 ? 0 : v).replace("-", "−");
    const tiles = [];
    const tile = (icon, value, label, id, info) =>
      tiles.push(`
        <div class="cond" data-entity="${esc(id)}" title="${esc(info || label)}">
          <ha-icon icon="${icon}"></ha-icon><span class="cond-value">${value}</span><span class="cond-label">${label}</span>
        </div>`);
    if (hour) {
      const feels = num(hour.feels_like);
      const wind = num(hour.wind);
      const gust = num(hour.gust);
      if (feels !== null) tile("mdi:thermometer", `${minus(feels)}°`, t.feels_like, ids.feels_like);
      if (wind !== null) {
        tile("mdi:weather-windy", `${wind}<small>${gust !== null ? ` (${gust})` : ""} m/s</small>`, gust !== null ? t.wind_gust : t.wind, ids.wind);
      }
      // Sateesta kerrotaan suurin todennäköisyys jäljellä olevana aukioloaikana.
      const rain = forecast
        .filter((f) => (next ? f.at > target - HOUR && f.at < next.closes : f === hour))
        .map((f) => num(f.precipitation_probability))
        .filter((v) => v !== null);
      if (rain.length) {
        tile("mdi:umbrella-outline", `${Math.max(...rain)}<small> %</small>`, t.precipitation, ids.precipitation, next ? t.precipitation_info : "");
      }
    }
    if (ok(s.snow) && num(Number(s.snow.state)) !== null) {
      tile("mdi:snowflake", `${num(Number(s.snow.state))}<small> ${esc(s.snow.attributes.unit_of_measurement || "cm")}</small>`, t.snow, ids.snow,
        fmt(t.snow_info, { s: s.snow.attributes.station || "" }));
    }
    const uv = uvInfo(s.weather);
    if (!tiles.length && !uv) return "";
    const heading = before ? fmt(next.heading, { t: clockText(next.iso) }) : t.weather_now;
    const uvNote = uv
      ? `<div class="uv-note ${uv.level}" data-entity="${esc(ids.weather)}"><ha-icon icon="mdi:sun-wireless"></ha-icon><span>${t.uv}: ${uv.value} (${t[`uv_${uv.level}`]}) · ${t[`uv_${uv.level}_tip`]}</span></div>`
      : "";
    return `<div class="section-title">${heading}</div>${tiles.length ? `<div class="conds">${tiles.join("")}</div>` : ""}${uvNote}`;
  }

  _badge(openNow, today, t) {
    if (openNow && openNow.state === "on") return { cls: "open", text: t.open_now, icon: "mdi:ski" };
    const a = (today && today.attributes) || {};
    if (a.open === false) return { cls: "closed", text: t.closed_today, icon: "mdi:close-circle-outline" };
    if (a.opens && Date.now() < new Date(a.opens).getTime()) {
      return { cls: "soon", text: fmt(t.opens_at, { t: clockText(a.opens) }), icon: "mdi:clock-outline" };
    }
    return { cls: "closed", text: t.closed_now, icon: "mdi:weather-night" };
  }

  _render() {
    if (!this._config || !this._hass) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const hass = this._hass;
    TIME_ZONE = (hass.config && hass.config.time_zone) || undefined;
    const l = lang(hass);
    const t = TEXTS[l];
    const ids = this._ids();
    const s = Object.fromEntries(Object.entries(ids).map(([k, id]) => [k, hass.states[id]]));
    const title = esc(this._config.title ?? t.title);

    if (!s.lifts && !s.today && !s.open_now) {
      this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card><div class="missing">${t.missing}</div></ha-card>`;
      return;
    }

    const badge = this._badge(s.open_now, s.today, t);
    const updatedSrc = s.lifts || s.today;
    let updated = "";
    if (updatedSrc && updatedSrc.last_updated) {
      const ago = Date.now() - new Date(updatedSrc.last_updated).getTime();
      updated = ago < 60000 ? t.just_now : fmt(t.updated, { d: durationText(ago, t) });
    }

    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <div class="header${uvInfo(s.weather) && this._config.show_weather ? " has-uv" : ""}">
          <div class="title"><ha-icon icon="mdi:ski"></ha-icon><span>${title}</span></div>
          ${this._weather(s.weather, ids.weather)}
          ${this._uvPill(s.weather, ids.weather, t)}
          <div class="side"><div class="badge ${badge.cls}" data-entity="${esc(ids.open_now)}"><ha-icon icon="${badge.icon}"></ha-icon>${badge.text}</div></div>
          <svg class="wave" viewBox="0 0 400 24" preserveAspectRatio="none"><path d="M0 24 L0 14 Q100 2 200 12 T400 8 L400 24 Z"></path></svg>
        </div>
        <div class="body">
          ${this._config.show_counters ? `<div class="counters">${this._counter("lifts", t.lifts, "mdi:gondola", s.lifts, s.today, l, t)}${this._counter("slopes", t.slopes, "mdi:ski", s.slopes, s.today, l, t)}</div>` : ""}
          ${this._dayRow("today", t.today, s.today, this._todayStatus(s.today, t), l, t)}
          ${this._dayRow("tomorrow", t.tomorrow, s.tomorrow, this._tomorrowStatus(s.tomorrow, t), l, t)}
          ${this._config.show_week ? this._week(s.today, l, t) : ""}
          ${this._conditions(s, ids, t)}
          <div class="footer">
            <a href="https://sveitsinhiihtokeskus.fi/rinteet/" target="_blank" rel="noopener">sveitsinhiihtokeskus.fi</a>
            <span>${updated}${(s.weather || s.snow) && (this._config.show_weather || this._config.show_conditions) ? ` · ${t.weather_src}` : ""}</span>
          </div>
        </div>
      </ha-card>`;

    this.shadowRoot.querySelectorAll("[data-day]").forEach((el) => {
      el.addEventListener("click", () => this._toggleDay(el.dataset.day));
      el.addEventListener("keydown", (e) => {
        if (e.key !== "Enter" && e.key !== " ") return;
        e.preventDefault();
        this._toggleDay(el.dataset.day);
      });
    });
    this.shadowRoot.querySelectorAll("[data-entity]").forEach((el) => {
      if (!el.dataset.entity) return;
      el.addEventListener("click", (e) => {
        if (e.target.closest("a")) return;
        this._moreInfo(el.dataset.entity);
      });
    });
  }
}

const STYLE = `
  :host { display: block; }
  ha-card { overflow: hidden; container-type: inline-size; }
  ha-icon { --mdc-icon-size: 18px; display: inline-flex; }
  .header {
    position: relative;
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 16px 18px 28px;
    background: linear-gradient(120deg, #0b3a82 0%, #1565c0 55%, #2a8be0 100%);
    color: #fff;
  }
  .title { flex: 1 1 0; display: flex; align-items: center; gap: 10px; font-size: 1.35em; font-weight: 600; min-width: 0; }
  .weather {
    flex: 0 0 auto; display: flex; align-items: center; gap: 6px; cursor: pointer;
    padding: 2px 10px; border-radius: 999px; background: rgba(255,255,255,0.12);
  }
  .weather ha-icon { --mdc-icon-size: 26px; color: #fff; filter: drop-shadow(0 1px 2px rgba(0,0,0,0.25)); }
  .weather .temp { font-size: 1.3em; font-weight: 600; letter-spacing: -0.01em; }
  .weather .unit { font-size: 0.6em; font-weight: 500; opacity: 0.85; margin-left: 2px; vertical-align: top; }
  .uv {
    flex: 0 0 auto; display: flex; align-items: center; gap: 4px; cursor: pointer; white-space: nowrap;
    padding: 3px 9px 3px 7px; border-radius: 999px; font-size: 0.85em; font-weight: 700;
    box-shadow: 0 1px 2px rgba(0,0,0,0.18);
  }
  .uv ha-icon { --mdc-icon-size: 18px; }
  .uv.moderate { background: #fff3c4; color: #4a3500; }
  .uv.moderate ha-icon { color: #f29900; }
  .uv.high { background: #ff9800; color: #2e1600; }
  .uv.high ha-icon { color: #5c2b00; }
  .uv.very_high { background: #d32f2f; color: #fff; }
  .uv.very_high ha-icon { color: #ffe082; }
  .title span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .title ha-icon { --mdc-icon-size: 26px; color: #ffd54f; }
  .side { flex: 1 1 0; display: flex; justify-content: flex-end; min-width: 0; }
  .badge {
    display: inline-flex; align-items: center; gap: 5px; flex-shrink: 0; cursor: pointer;
    padding: 4px 11px; border-radius: 999px; font-size: 0.85em; font-weight: 600;
    background: rgba(255,255,255,0.18); border: 1px solid rgba(255,255,255,0.28);
  }
  .badge ha-icon { --mdc-icon-size: 16px; }
  .badge.open { background: rgba(46, 204, 113, 0.9); border-color: transparent; }
  .badge.soon { background: rgba(255,255,255,0.22); }
  .badge.closed { background: rgba(229, 57, 53, 0.85); border-color: transparent; }
  .wave { position: absolute; left: 0; right: 0; bottom: -1px; width: 100%; height: 18px; }
  .wave path { fill: var(--ha-card-background, var(--card-background-color, #fff)); }
  .body { padding: 4px 16px 12px; }

  .counters { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 4px 0 6px; }
  .counter {
    cursor: pointer; padding: 10px 12px; border-radius: 12px;
    background: var(--secondary-background-color, rgba(127,127,127,0.08));
  }
  .counter-head { display: flex; align-items: center; gap: 6px; color: var(--secondary-text-color); font-size: 0.85em; font-weight: 500; }
  .counter-head ha-icon { color: #1e88e5; --mdc-icon-size: 18px; }
  .counter-value { font-size: 1.7em; font-weight: 700; line-height: 1.2; margin-top: 2px; color: var(--primary-text-color); }
  .counter-line { display: flex; align-items: center; justify-content: space-between; gap: 4px; }
  .counter-value { white-space: nowrap; }
  .change { display: flex; flex-direction: column; align-items: flex-end; min-width: 0; line-height: 1.15; text-align: right; }
  .change b { font-size: 0.95em; }
  .change span { font-size: 0.68em; color: var(--secondary-text-color); }
  .change.up b { color: #1fa65a; }
  .change.down b { color: #e53935; }
  .counter-value .of { font-size: 0.55em; font-weight: 500; color: var(--secondary-text-color); }
  .segs { display: flex; gap: 3px; margin-top: 6px; }
  .seg { flex: 1; height: 6px; border-radius: 3px; background: var(--divider-color, rgba(127,127,127,0.25)); }
  .seg.on { background: #2ecc71; }

  .row { display: flex; gap: 14px; padding: 12px 0; cursor: pointer; border-bottom: 1px solid var(--divider-color, rgba(127,127,127,0.2)); }
  .status {
    flex-shrink: 0; width: 40px; height: 40px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
  }
  .status ha-icon { --mdc-icon-size: 22px; }
  .status.open { background: rgba(46,204,113,0.16); color: #1fa65a; }
  .status.closed { background: rgba(229,57,53,0.14); color: #e53935; }
  .status.opens, .status.tomorrow { background: rgba(30,136,229,0.14); color: #1e88e5; }
  .status.ended, .status.unknown { background: rgba(127,127,127,0.14); color: var(--secondary-text-color); }
  .main { flex: 1; min-width: 0; }
  .line { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .name { font-weight: 600; font-size: 1.05em; color: var(--primary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .date { font-weight: 400; color: var(--secondary-text-color); font-size: 0.9em; margin-left: 2px; }
  .pill {
    flex-shrink: 0; padding: 2px 9px; border-radius: 999px; font-size: 0.72em; font-weight: 700; letter-spacing: 0.04em;
    border: 1px solid currentColor;
  }
  .pill.open { color: #1fa65a; background: rgba(46,204,113,0.12); border-color: rgba(46,204,113,0.35); }
  .pill.closed { color: #e53935; background: rgba(229,57,53,0.1); border-color: rgba(229,57,53,0.3); }
  .pill.opens, .pill.tomorrow { color: #1e88e5; background: rgba(30,136,229,0.1); border-color: rgba(30,136,229,0.3); }
  .pill.ended, .pill.unknown { color: var(--secondary-text-color); background: rgba(127,127,127,0.1); border-color: rgba(127,127,127,0.3); }
  .sub { display: flex; align-items: center; gap: 6px; margin-top: 3px; font-size: 0.9em; color: var(--secondary-text-color); }
  .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--secondary-text-color); flex-shrink: 0; }
  .dot.open { background: #2ecc71; }
  .dot.closed { background: #e53935; }
  .dot.opens, .dot.tomorrow { background: #1e88e5; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
  .chip {
    display: inline-flex; align-items: center; gap: 4px; padding: 3px 9px; border-radius: 8px; font-size: 0.82em;
    color: var(--primary-text-color); background: var(--secondary-background-color, rgba(127,127,127,0.1));
    border: 1px solid var(--divider-color, rgba(127,127,127,0.2));
  }
  .chip ha-icon { --mdc-icon-size: 15px; color: var(--secondary-text-color); }
  .chip.warn ha-icon { color: #f39c12; }
  .note {
    margin-top: 8px; padding: 2px 0 2px 10px; border-left: 3px solid #1e88e5;
    font-size: 0.88em; color: var(--secondary-text-color);
  }
  .note a { color: var(--primary-color, #1e88e5); text-decoration: none; }

  .section-title { margin: 12px 0 6px; font-size: 0.78em; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: var(--secondary-text-color); }
  .week { display: grid; grid-template-columns: repeat(7, 1fr); gap: 4px; margin-top: 10px; }
  .wx { display: flex; flex-direction: column; align-items: center; min-width: 0; padding-bottom: 2px; line-height: 1.15; }
  .wx ha-icon { --mdc-icon-size: 22px; color: #1e88e5; }
  .wx span { font-size: 0.74em; font-weight: 600; color: var(--primary-text-color); }
  .day {
    display: flex; flex-direction: column; align-items: center; padding: 6px 2px; border-radius: 10px; min-width: 0;
    background: var(--secondary-background-color, rgba(127,127,127,0.08)); position: relative;
  }
  .day .wd { font-size: 0.75em; font-weight: 700; text-transform: capitalize; color: var(--primary-text-color); }
  .day .dd { font-size: 0.68em; color: var(--secondary-text-color); }
  .day .hh { margin-top: 3px; font-size: 0.72em; font-weight: 600; color: var(--primary-text-color); white-space: nowrap; }
  .day.current { box-shadow: inset 0 0 0 2px #1e88e5; }
  .day.closed .hh { color: #e53935; }
  .day.special::after {
    content: ""; position: absolute; top: 5px; right: 5px; width: 6px; height: 6px; border-radius: 50%; background: #f39c12;
  }
  .day[data-day] { cursor: pointer; padding-bottom: 1px; }
  .day[data-day]:focus-visible { outline: 2px solid var(--primary-color, #1e88e5); outline-offset: 1px; }
  .day .more { --mdc-icon-size: 14px; height: 12px; align-items: center; color: var(--secondary-text-color); }
  .day.selected { background: rgba(30,136,229,0.16); }
  .hourly { margin-top: 6px; padding: 8px 6px 6px; border-radius: 12px; background: rgba(30,136,229,0.1); }
  .hourly-title { padding: 0 4px 4px; font-size: 0.8em; font-weight: 600; color: var(--primary-text-color); }
  .hourly-title::first-letter { text-transform: uppercase; }
  .hours { display: flex; overflow-x: auto; scrollbar-width: none; }
  .hour { flex: 1 0 25px; display: flex; flex-direction: column; align-items: center; line-height: 1.3; font-size: 0.74em; color: var(--primary-text-color); }
  .hour ha-icon { --mdc-icon-size: 19px; color: #1e88e5; }
  .hour-time, .hour-rain { font-size: 0.9em; color: var(--secondary-text-color); }
  .hour-temp { font-weight: 600; }
  .hour-temp.frost, .hour-rain.wet { color: var(--primary-color, #1e88e5); }
  .hour-rain.wet { font-weight: 700; }
  .conds { display: flex; padding: 8px 2px; border-radius: 12px; background: var(--secondary-background-color, rgba(127,127,127,0.08)); }
  .cond {
    flex: 1 1 auto; display: flex; flex-direction: column; align-items: center; padding: 0 4px; cursor: pointer; white-space: nowrap;
    border-left: 1px solid var(--divider-color, rgba(127,127,127,0.2));
  }
  .cond:first-child { border-left: 0; }
  .cond ha-icon { --mdc-icon-size: 20px; color: #1e88e5; }
  .cond-value { margin-top: 2px; font-size: 1.02em; font-weight: 600; line-height: 1.3; color: var(--primary-text-color); }
  .cond-value small { font-size: 0.78em; font-weight: 500; color: var(--secondary-text-color); }
  .cond-label { font-size: 0.7em; line-height: 1.3; color: var(--secondary-text-color); }
  .uv-note {
    display: flex; align-items: center; gap: 5px; margin-top: 8px; padding: 0 2px; cursor: pointer;
    font-size: 0.74em; line-height: 1.35; color: var(--secondary-text-color);
  }
  .uv-note span { min-width: 0; }
  .uv-note ha-icon { --mdc-icon-size: 16px; flex-shrink: 0; }
  .uv-note.moderate ha-icon { color: #f29900; }
  .uv-note.high ha-icon { color: #ef6c00; }
  .uv-note.very_high ha-icon { color: #d32f2f; }
  .footer { display: flex; flex-wrap: wrap; gap: 2px 12px; justify-content: space-between; margin-top: 12px; font-size: 0.75em; color: var(--secondary-text-color); }
  .footer a { color: inherit; text-decoration: none; }
  .missing { padding: 16px; color: var(--secondary-text-color); }
  @container (max-width: 410px) {
    .header { gap: 6px; padding-left: 14px; padding-right: 12px; }
    .title { font-size: 1.2em; gap: 6px; }
    .side { flex: 0 0 auto; }
    .weather { padding: 2px 6px; gap: 4px; }
    .weather ha-icon { --mdc-icon-size: 22px; }
    .weather .temp { font-size: 1.1em; }
    .badge { font-size: 0.8em; padding: 4px 9px; }
    .uv { font-size: 0.8em; padding: 3px 7px 3px 5px; gap: 3px; }
    .uv ha-icon { --mdc-icon-size: 16px; }
  }
  @container (max-width: 370px) {
    .header { gap: 5px; padding-left: 12px; padding-right: 10px; }
    .weather { padding: 2px 5px; gap: 3px; }
    .weather ha-icon { --mdc-icon-size: 20px; }
    .badge { gap: 4px; padding: 4px 7px; }
    .badge ha-icon { --mdc-icon-size: 14px; }
  }
  @container (max-width: 350px) {
    .has-uv .title { font-size: 1.1em; }
    .has-uv .title > ha-icon { display: none; }
  }
  @container (max-width: 330px) {
    .has-uv .weather > ha-icon { display: none; }
    .has-uv .badge > ha-icon { display: none; }
  }
  @container (max-width: 330px) {
    .title > ha-icon { display: none; }
    .day .hh { font-size: 0.64em; }
    .wx ha-icon { --mdc-icon-size: 18px; }
    .hour-time, .hour-rain { font-size: 0.82em; }
    .cond { padding: 0 2px; }
    .cond-value { font-size: 0.92em; }
    .cond-label { font-size: 0.64em; }
  }
`;

const registerCard = () => {
  if (customElements.get("sveitsi-rinteet-card")) return;
  customElements.define("sveitsi-rinteet-card", SveitsiRinteetCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "sveitsi-rinteet-card",
    name: "Sveitsin rinteet",
    description: TEXTS.fi.picker_desc,
    preview: true,
    documentationURL: "https://github.com/PilcQ/ha-sveitsi-rinteet#kojelautakortti",
  });
  console.info(`%c SVEITSI-RINTEET-CARD %c ${CARD_VERSION} `, "color:#fff;background:#1565c0;font-weight:700", "color:#1565c0;background:#fff");
};

// Home Assistant vaihtaa window.customElements-rekisterin omaansa käynnistyessään, ja sitä ennen
// määritelty kortti katoaa ("Custom element doesn't exist"). Siksi kortti odottaa sovellusta.
if (document.querySelector("home-assistant") && !customElements.get("home-assistant")) {
  customElements.whenDefined("home-assistant").then(registerCard);
} else {
  registerCard();
}
