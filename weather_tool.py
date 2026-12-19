from typing import List, Dict
import httpx
from pydantic import BaseModel, Field


class Tools:
    class Valves(BaseModel):
        WEATHER_URL: str = Field(default="http://www.4029tv.com/weather", description="The base URL for the weather page")
        UNITS: str = Field(default="imperial", description="Units of measurement (metric, imperial)")

    def __init__(self):
        self.valves = self.Valves()

    async def get_weather(
        self,
        location: str,
        __event_emitter__: callable = None,
    ) -> str:
        """Fetch the weather for a specific location and return a clean summary by parsing the webpage."""
        if __event_emitter__:
            await __event_emitter__(
                {
                    "type": "status",
                    "data": {"description": f"Grabbing the vibe for {location}...", "done": False},
                }
            )

        # Construct the URL with the location query
        url = f"{self.valves.WEATHER_URL}?q={location}&units={self.valves.UNITS}"
        
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            html_content = resp.text

        # Here's where the magic happens to strip out the 'bullshit' 
        # and keep only what matters for Friday's brain.
        # We look for common weather patterns in the text.
        
        weather_data = {}
        
        # Simple logic to find temperature (looking for numbers followed by °)
        import re
        temps = re.findall(r"(\d+)\s*°", html_content)
        if temps:
            weather_data["temp"] = f"{temps[0]}°"
        else:
            weather_data["temp"] = "Temperature found"

        # Look for conditions (Clear, Cloudy, Rainy, etc.)
        conditions = ["clear", "cloudy", "sunny", "rainy", "partly cloudy", "overcast", "stormy"]
        found_condition = "mixed vibes"
        for c in conditions:
            if c in html_content.lower():
                found_condition = c
                break
        weather_data["condition"] = found_condition

        summary = f"The weather in {location} is currently {weather_data['temp']} and feels pretty {weather_data['condition']}. "
        if __event_emitter__:
            await __event_emitter__(
                {"type": "status", "data": {"description": "Weather parsed!", "done": True}}
            )
            
        return summary