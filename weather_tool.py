from typing import List, Dict
import httpx
from pydantic import BaseModel, Field


class Tools:
    class Valves(BaseModel):
        WEATHER_URL: str = Field(default="https://api.openweathermap.org/data/2.5/forecast", description="The URL to fetch weather data from")
        UNITS: str = Field(default="metric", description="Units of measurement (metric, imperial, standard)")

    def __init__(self):
        self.valves = self.Valves()

    async def get_weather(
        self,
        location: str,
        __event_emitter__: callable = None,
    ) -> str:
        """Fetch the weather for a specific location and return a 7-day forecast summary."""
        if __event_emitter__:
            await __event_emitter__(
                {
                    "type": "status",
                    "data": {"description": f"Fetching weather for {location}...", "done": False},
                }
            )

        # This assumes a standard OpenWeatherMap style query, but works with any URL that accepts 'q' and 'units'
        url = f"{self.valves.WEATHER_URL}?q={location}&units={self.valves.UNITS}"
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()

        # Extracting the 7-day forecast (assuming 'list' contains 3-hour steps, we'll pick one per day)
        forecasts = []
        seen_days = set()
        for entry in data.get("list", []):
            day = entry.get("dt_text").split(" ")[0]
            if day not in seen_days:
                forecasts.append({
                    "day": day,
                    "temp": entry.get("main", {}).get("temp"),
                    "desc": entry.get("weather", [{}])[0].get("description")
                })
                seen_days.add(day)
            if len(forecasts) == 7:
                break

        # Constructing a "graph-like" string summary
        summary = f"Weather for {location}:\n\n"
        for f in forecasts:
            symbol = "☀️" if "clear" in f["desc"].lower() else "☁️" if "cloud" in f["desc"].lower() else "🌧️"
            summary += f"{f['day']}: {symbol} {f['temp']}°C - {f['desc'].capitalize()}\n"

        if __event_emitter__:
            await __event_emitter__(
                {"type": "status", "data": {"description": "Weather fetched!", "done": True}}
            )
            
        return summary