"""Vakiot Sveitsin rinteet -integraatiolle."""

from datetime import timedelta

DOMAIN = "sveitsi_rinteet"
NAME = "Sveitsin hiihtokeskus"

UPDATE_INTERVAL = timedelta(minutes=15)
# Viikkoaukiolot ja tiedotteet muuttuvat harvoin: haetaan tunnin välein.
SCHEDULE_INTERVAL = timedelta(hours=1)
USER_AGENT = "HomeAssistant-SveitsiRinteet/0.1.1 (+https://github.com/PilcQ/ha-sveitsi-rinteet)"
