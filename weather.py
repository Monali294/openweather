"""Weather CLI - current conditions + short forecast using OpenWeatherMap."""
import json
import os
import sys
import time
from collections import Counter
import datetime
from pathlib import Path
from dotenv import load_dotenv

import requests

BASE_URL = "https://api.openweathermap.org/data/2.5"
CACHE_FILE = Path(".weather_cache.json")
CACHE_TTL = 600  # seconds (10 minutes)
TIMEOUT = 10     # seconds


class WeatherError(Exception):
    """Friendly, user-facing error."""


def get_api_key():
    load_dotenv()  # reads .env (never committed)
    key = os.getenv("OPENWEATHER_API_KEY")
    if not key:
        raise WeatherError(
            "API key not found. Copy .env.example to .env and add your key."
        )
    return key


# ---------- caching ----------
def load_cache():
    try:
        return json.loads(CACHE_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_cache(cache):
    CACHE_FILE.write_text(json.dumps(cache))


# ---------- API ----------
def fetch(endpoint, city, key):
    params = {"q": city, "appid": key, "units": "metric"}
    try:
        resp = requests.get(f"{BASE_URL}/{endpoint}", params=params, timeout=TIMEOUT)
    except requests.exceptions.Timeout:
        raise WeatherError("The request timed out. Try again.")
    except requests.exceptions.ConnectionError:
        raise WeatherError("No internet connection.")

    if resp.status_code == 401:
        raise WeatherError(
            "Invalid API key (401). New keys can take a while to activate - wait and retry."
        )
    if resp.status_code == 404:
        raise WeatherError(f"City '{city}' not found. Check the spelling.")
    if resp.status_code == 429:
        raise WeatherError("Too many requests (429). Wait a minute and retry.")
    if not resp.ok:
        raise WeatherError(f"API error: HTTP {resp.status_code}")
    return resp.json()


def parse_current(data):
    return {
        "city": data["name"],
        "country": data["sys"]["country"],
        "temp": data["main"]["temp"],
        "feels_like": data["main"]["feels_like"],
        "humidity": data["main"]["humidity"],
        "description": data["weather"][0]["description"].title(),
        "wind": data["wind"]["speed"],
    }


def parse_forecast(data, days=3):
    """Group 3-hourly entries by date -> min/max temp + most common description."""
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    by_day = {}
    for item in data["list"]:
        date = item["dt_txt"].split(" ")[0]
        if date == today:
            continue
        day = by_day.setdefault(date, {"temps": [], "desc": []})
        day["temps"].append(item["main"]["temp"])
        day["desc"].append(item["weather"][0]["description"])

    result = []
    for date in sorted(by_day)[:days]:
        d = by_day[date]
        result.append({
            "date": datetime.datetime.strptime(date, "%Y-%m-%d").strftime("%a %d %b"),
            "min": min(d["temps"]),
            "max": max(d["temps"]),
            "desc": Counter(d["desc"]).most_common(1)[0][0].title(),
        })
    return result


def get_weather(city, key):
    cache = load_cache()
    cache_key = city.strip().lower()
    entry = cache.get(cache_key)
    if entry and time.time() - entry["time"] < CACHE_TTL:
        return entry["data"], True

    try:
        current = parse_current(fetch("weather", city, key))
        forecast = parse_forecast(fetch("forecast", city, key))
    except (KeyError, IndexError, TypeError):
        raise WeatherError("Unexpected response format from the API.")

    data = {"current": current, "forecast": forecast}
    cache[cache_key] = {"time": time.time(), "data": data}
    save_cache(cache)
    return data, False


# ---------- display ----------
def show(data, cached):
    c = data["current"]
    line = "=" * 40
    print(f"\n{line}")
    print(f" Weather in {c['city']}, {c['country']}" + ("  (cached)" if cached else ""))
    print(line)
    print(f" Condition   : {c['description']}")
    print(f" Temperature : {c['temp']:.1f} °C (feels like {c['feels_like']:.1f} °C)")
    print(f" Humidity    : {c['humidity']} %")
    print(f" Wind        : {c['wind']} m/s")
    print("-" * 40)
    print(" Forecast")
    for f in data["forecast"]:
        print(f"  {f['date']}: {f['min']:.0f}-{f['max']:.0f} °C, {f['desc']}")
    print(line + "\n")


def main():
    try:
        key = get_api_key()
    except WeatherError as e:
        sys.exit(f"Error: {e}")

    city = " ".join(sys.argv[1:]).strip()
    interactive = not city
    while True:
        if interactive:
            city = input("Enter city (or 'q' to quit): ").strip()
            if city.lower() in ("q", "quit", "exit"):
                break
        if city:
            try:
                data, cached = get_weather(city, key)
                show(data, cached)
            except WeatherError as e:
                print(f"Error: {e}")
        if not interactive:
            break


if __name__ == "__main__":
    main()