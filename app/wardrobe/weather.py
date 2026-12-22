"""Weather and place search from Open-Meteo (free for non-commercial use, no account needed).

Only a rounded latitude and longitude are ever sent. Results are kept in memory for 30 minutes so a busy
page doesn't call the service again and again. If the service is down we return None and the page lets
the person choose the weather by hand."""
import json
import threading
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
CACHE_SECONDS = 1800
_cache: dict = {}
_lock = threading.Lock()


@dataclass(frozen=True)
class Weather:
    temp: float      # what it feels like over the day, in °C
    rain: bool
    low: float
    high: float


@dataclass(frozen=True)
class Place:
    name: str
    lat: float
    lon: float


def valid_coordinates(lat, lon) -> bool:
    try:
        return -90 <= float(lat) <= 90 and -180 <= float(lon) <= 180
    except (TypeError, ValueError):
        return False


def _get_json(url: str, params: dict):
    request = urllib.request.Request(url + "?" + urllib.parse.urlencode(params), headers={"User-Agent": "DecisionEase/1.0"})
    with urllib.request.urlopen(request, timeout=6) as response:
        return json.loads(response.read(200_000))


def forecast(lat: float, lon: float) -> Weather | None:
    lat, lon = round(float(lat), 2), round(float(lon), 2)
    key = (lat, lon)
    with _lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < CACHE_SECONDS:
            return hit[1]
    try:
        data = _get_json(FORECAST_URL, {
            "latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 1,
            "daily": "apparent_temperature_max,apparent_temperature_min,precipitation_probability_max,precipitation_sum",
        })["daily"]
        high, low = float(data["apparent_temperature_max"][0]), float(data["apparent_temperature_min"][0])
        chance = data["precipitation_probability_max"][0] or 0
        total = data["precipitation_sum"][0] or 0
        result = Weather(temp=round(high * 0.6 + low * 0.4, 1), rain=chance >= 50 or total >= 1.0, low=round(low), high=round(high))
    except Exception:  # network trouble, odd reply: fall back to choosing by hand
        return None
    with _lock:
        _cache[key] = (time.time(), result)
        if len(_cache) > 500:
            _cache.pop(next(iter(_cache)))
    return result


def search_places(name: str) -> list:
    name = " ".join((name or "").split())[:80]
    if len(name) < 2:
        return []
    try:
        results = _get_json(GEOCODE_URL, {"name": name, "count": 5, "language": "en", "format": "json"}).get("results") or []
    except Exception:
        return []
    places = []
    for r in results[:5]:
        try:
            label = ", ".join(x for x in (r.get("name"), r.get("admin1"), r.get("country")) if x)
            if valid_coordinates(r["latitude"], r["longitude"]):
                places.append(Place(label[:120], round(float(r["latitude"]), 2), round(float(r["longitude"]), 2)))
        except (KeyError, TypeError, ValueError):
            continue
    return places


def clear_cache() -> None:
    with _lock:
        _cache.clear()
