# Weather CLI

A small Python command-line app that shows the current temperature, humidity,
wind and a 3-day forecast for any city, using the
[OpenWeatherMap](https://openweathermap.org/api) API.

## Features
- Current weather + 3-day forecast (min/max temperature, condition)
- Temperatures in Celsius (`units=metric`)
- Optional Tkinter GUI (`weather_gui.py`) that reuses the same API code
- Friendly errors: unknown city, invalid key (401), rate limit (429), timeout, no internet
- 10-minute cache so repeated lookups don't use up the free request limit

## Setup
1. Get a free API key at https://openweathermap.org/api (new keys can take a short while to activate).
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Create your `.env` file:
   ```
   cp .env.example .env
   ```
   Then put your key in `.env`:
   ```
   OPENWEATHER_API_KEY=your_real_key
   ```

## Usage
```
python weather.py Solapur       # one city
python weather.py               # interactive mode
python weather_gui.py           # Tkinter window
```

## How the API key is protected
- The key is stored only in a local `.env` file and read with `python-dotenv`; it never appears in the source code.
- `.env` is listed in `.gitignore`, so it is never committed. Only `.env.` is in the repo.
- If a key is ever leaked, delete it in the OpenWeatherMap account and create a new one.