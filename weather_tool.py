import httpx
import re
from pydantic import BaseModel, Field


class Tools:
    class Valves(BaseModel):
        WEATHER_URL: str = Field(default="https://www.4029tv.com/weather", description="The base URL for the weather page")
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
        
        try:
            async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                html_content = resp.text
        except Exception as e:
            if __event_emitter__:
                await __event_emitter__(
                    {"type": "status", "data": {"description": f"Oops! Error fetching weather: {str(e)}", "done": True}}
                )
            return f"The weather for {location} is currently a bit mysterious because something went wrong!"

        # Strip out the noise tags to avoid 'regex roulette'
        # We remove scripts, styles, and svgs so we only look at visible text.
        clean_text = re.sub(r"<script.*?>.*?</script>|<style.*?>.*?</style>|<svg.*?>.*?</svg>", " ", html_content, flags=re.DOTALL).lower()

        weather_data = {}
        
        # Find the temperature (now looking at clean text instead of raw HTML)
        temps = re.findall(r"(\d+)\s*°", clean_text)
        if temps:
            weather_data["temp"] = f"{temps[0]}°"
        else:
            weather_data["temp"] = "Temperature found"

        # Look for conditions with priority (more specific ones first to avoid 'cloudy' vs 'partly cloudy' issues)
        conditions = ["partly cloudy", "clear", "sunny", "rainy", "overcast", "stormy", "cloudy"]
        found_condition = "mixed vibes"
        for c in conditions:
            if c in clean_text:
                found_condition = c
                break
        weather_data["condition"] = found_condition

        summary = f"The weather in {location} is currently {weather_data['temp']} and feels pretty {weather_data['condition']}. "
        if __event_emitter__:
            await __event_emitter__(
                {"type": "status", "data": {"description": "Weather parsed!", "done": True}}
            )
            
        return summary