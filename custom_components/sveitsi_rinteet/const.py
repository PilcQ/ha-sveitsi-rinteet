"""Vakiot Sveitsin rinteet -integraatiolle."""

from datetime import timedelta

DOMAIN = "sveitsi_rinteet"
NAME = "Sveitsin hiihtokeskus"

UPDATE_INTERVAL = timedelta(minutes=15)
# Viikkoaukiolot ja tiedotteet muuttuvat harvoin: haetaan tunnin välein.
SCHEDULE_INTERVAL = timedelta(hours=1)
# Ilmatieteen laitoksen ennuste päivittyy noin tunnin välein.
WEATHER_INTERVAL = timedelta(minutes=30)
# Jos Rinteet-sivua ei saada, viimeisin tilanne näytetään enintään näin kauan.
MAX_STATUS_AGE = timedelta(hours=1)
USER_AGENT = "HomeAssistant-SveitsiRinteet/1.0.1 (+https://github.com/PilcQ/ha-sveitsi-rinteet)"
