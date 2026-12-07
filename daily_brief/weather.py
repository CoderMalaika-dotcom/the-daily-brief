"""Small local weather strip (free Open-Meteo API, no key needed).

Useful for the gardening advice (frost, rain) and the 'Sunlight' habit.
If the service cannot be reached the box simply says so.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request

API = "https://api.open-meteo.com/v1/forecast"


def fetch_weather(lat: float, lon: float, tz: str) -> dict:
    q = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "timezone": tz, "forecast_days": 1,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset",
    })
    try:
        with urllib.request.urlopen(f"{API}?{q}", timeout=20) as r:
            d = json.loads(r.read())["daily"]
        tmin, tmax = round(d["temperature_2m_min"][0]), round(d["temperature_2m_max"][0])
        rain = d["precipitation_probability_max"][0]
        note = ""
        if tmin <= 2:
            note = "Frost risk tonight: cover tender seedlings."
        elif rain is not None and rain >= 60:
            note = "Rain likely: skip watering today."
        elif tmax >= 38:
            note = "Very hot: water early and shade young plants."
        return {"available": True, "min": tmin, "max": tmax, "rain": rain,
                "sunrise": d["sunrise"][0][-5:], "sunset": d["sunset"][0][-5:], "note": note}
    except Exception as e:
        return {"available": False, "note": f"Forecast unavailable ({type(e).__name__})."}
