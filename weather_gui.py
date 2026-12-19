"""Tkinter front-end for the weather app. Reuses the API logic from weather.py."""
import threading
import tkinter as tk
from tkinter import ttk

from weather import WeatherError, get_api_key, get_weather


class WeatherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Weather App")
        self.geometry("420x440")
        self.resizable(False, False)
        self.configure(padx=16, pady=16)

        try:
            self.api_key = get_api_key()
        except WeatherError as e:
            self.api_key = None
            self.key_error = str(e)

        # --- search row ---
        row = ttk.Frame(self)
        row.pack(fill="x")
        self.city_var = tk.StringVar()
        entry = ttk.Entry(row, textvariable=self.city_var, font=("Segoe UI", 12))
        entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        entry.bind("<Return>", lambda e: self.search())
        entry.focus()
        self.button = ttk.Button(row, text="Get Weather", command=self.search)
        self.button.pack(side="right")

        # --- result area ---
        self.city_label = ttk.Label(self, text="", font=("Segoe UI", 16, "bold"))
        self.city_label.pack(pady=(20, 0))
        self.temp_label = ttk.Label(self, text="", font=("Segoe UI", 36))
        self.temp_label.pack()
        self.desc_label = ttk.Label(self, text="", font=("Segoe UI", 12))
        self.desc_label.pack()
        self.details_label = ttk.Label(self, text="", font=("Segoe UI", 11))
        self.details_label.pack(pady=(8, 0))

        ttk.Separator(self).pack(fill="x", pady=14)
        ttk.Label(self, text="Forecast", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.forecast_label = ttk.Label(self, text="", font=("Consolas", 11), justify="left")
        self.forecast_label.pack(anchor="w", pady=(4, 0))

        self.status = ttk.Label(self, text="", foreground="gray")
        self.status.pack(side="bottom", anchor="w")

        if not self.api_key:
            self.show_error(self.key_error)
            self.button.state(["disabled"])
        else:
            self.status.config(text="Enter a city and press Enter.")

    def search(self):
        city = self.city_var.get().strip()
        if not city:
            return
        self.button.state(["disabled"])
        self.status.config(text="Loading...", foreground="gray")
        # run the network call in a thread so the window doesn't freeze
        threading.Thread(target=self._worker, args=(city,), daemon=True).start()

    def _worker(self, city):
        try:
            data, cached = get_weather(city, self.api_key)
            self.after(0, self.show_result, data, cached)
        except WeatherError as e:
            self.after(0, self.show_error, str(e))

    def show_result(self, data, cached):
        c = data["current"]
        self.city_label.config(text=f"{c['city']}, {c['country']}")
        self.temp_label.config(text=f"{c['temp']:.1f} °C")
        self.desc_label.config(text=c["description"])
        self.details_label.config(
            text=f"Feels like {c['feels_like']:.1f} °C   |   "
                 f"Humidity {c['humidity']}%   |   Wind {c['wind']} m/s"
        )
        self.forecast_label.config(text="\n".join(
            f"{f['date']}:  {f['min']:.0f}-{f['max']:.0f} °C  {f['desc']}"
            for f in data["forecast"]
        ))
        self.status.config(text="(cached result)" if cached else "Updated just now",
                           foreground="gray")
        self.button.state(["!disabled"])

    def show_error(self, message):
        for lbl in (self.city_label, self.temp_label, self.desc_label,
                    self.details_label, self.forecast_label):
            lbl.config(text="")
        self.status.config(text=message, foreground="red", wraplength=380)
        if self.api_key:
            self.button.state(["!disabled"])


if __name__ == "__main__":
    WeatherApp().mainloop()