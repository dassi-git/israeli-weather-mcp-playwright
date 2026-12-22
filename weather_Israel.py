from mcp.server.fastmcp import FastMCP
from playwright.async_api import TimeoutError as PlaywrightTimeout
from playwright.async_api import async_playwright
from typing import Any


mcp = FastMCP("weather-Israel")

FORECAST_URL = "https://www.weather2day.co.il/forecast"
CITY_INPUT = "#city_search_forecast"
# The site renders suggestions as <div>s in ".autocomplete-items"; the other
# selectors cover the older markup.
SUGGESTIONS = "#weather-location .autocomplete-items > div, #weather-location a, ul.autocomplete a, ul.ui-autocomplete li"

playwright_instance: Any = None
browser: Any = None
page: Any = None
pending_city_path: str | None = None
pending_city_name: str | None = None
typed_city: str | None = None


async def get_page():
    global playwright_instance, browser, page

    if page is None or page.is_closed():
        playwright_instance = await async_playwright().start()
        browser = await playwright_instance.chromium.launch(headless=False)
        page = await browser.new_page()
        await page.goto(FORECAST_URL, wait_until="domcontentloaded")
        await page.wait_for_load_state("networkidle", timeout=15000)
    return page


async def best_suggestion(suggestions):
    """The first suggestion can be a place inside the city (e.g. a beach in
    Haifa), so prefer the city itself: an exact match, then a name that starts
    with the typed text (e.g. "תל אביב - יפו"), and only then the first one."""
    if typed_city:
        texts = [t.strip() for t in await suggestions.all_inner_texts()]
        wanted = typed_city.strip()
        for match in (lambda t: t == wanted, lambda t: t.startswith(wanted)):
            for i, text in enumerate(texts):
                if match(text):
                    return suggestions.nth(i)
    return suggestions.first


@mcp.tool()
async def open_weather_forecast_israel() -> str:
    """Open the Israeli weather forecast website in a browser."""
    try:
        current_page = await get_page()
        return f"Israeli forecast page is open: {current_page.url}"
    except Exception as error:
        return f"Could not open the forecast page: {error}"


@mcp.tool()
async def enter_weather_forecast_city_israel(city: str) -> str:
    """Enter an Israeli city name in the forecast search field."""
    try:
        current_page = await get_page()
        city_input = current_page.locator(CITY_INPUT)
        global typed_city
        typed_city = city
        await city_input.fill("")
        await city_input.press_sequentially(city, delay=50)
        suggestions = current_page.locator(SUGGESTIONS)
        try:
            await suggestions.first.wait_for(state="visible", timeout=10000)
            return f"City search entered: {city}. Suggestions are available."
        except PlaywrightTimeout:
            global pending_city_path, pending_city_name
            city_match = await current_page.evaluate(
                """async (city) => {
                    const response = await fetch('/cities.js');
                    const cities = JSON.parse(await response.text());
                    const normalize = value => String(value)
                        .replace(/[\\u0591-\\u05C7]/g, '')
                        .replace(/[-–—]/g, ' ')
                        .replace(/\\s+/g, ' ')
                        .trim();
                    const normalizedCity = normalize(city);
                    const entries = Object.entries(cities);
                    const match = entries.find(([, name]) =>
                        normalize(name).split(',')[0] === normalizedCity
                    ) || entries.find(([, name]) =>
                        normalize(name).startsWith(`${normalizedCity} `)
                    ) || entries.find(([, name]) =>
                        normalize(name).includes(normalizedCity)
                    );
                    return match ? {path: `/${match[0]}`, name: match[1]} : null;
                }""",
                city,
            )
            if city_match:
                pending_city_path = city_match["path"]
                pending_city_name = city_match["name"]
                return f"City search entered: {city}. The first matching city is ready to select."
            return f"No city suggestions appeared for '{city}'. Check the spelling and try again."
    except PlaywrightTimeout:
        return f"No city suggestions appeared for '{city}'. Check the spelling and try again."
    except Exception as error:
        return f"Could not enter city '{city}': {error}"


@mcp.tool()
async def select_weather_forecast_city_israel() -> str:
    """Select the suggestion matching the entered city (or the first one) and open its forecast page."""
    try:
        current_page = await get_page()
        global pending_city_path, pending_city_name
        suggestion = await best_suggestion(current_page.locator(SUGGESTIONS))
        if await suggestion.count() and await suggestion.is_visible():
            selected_city = (await suggestion.inner_text()).strip()
            await suggestion.click()
        elif pending_city_path:
            selected_city = pending_city_name or pending_city_path.rsplit("/", 1)[-1].replace("-", " ")
            await current_page.goto(f"{current_page.url.split('/forecast')[0]}{pending_city_path}", wait_until="domcontentloaded")
            pending_city_path = None
            pending_city_name = None
        else:
            await suggestion.wait_for(state="visible", timeout=10000)
            selected_city = (await suggestion.inner_text()).strip()
            await suggestion.click()
        await current_page.wait_for_load_state("domcontentloaded")
        return f"Selected {selected_city}. Forecast page: {current_page.url}"
    except PlaywrightTimeout:
        return "No city suggestion is available. Enter a city before selecting one."
    except Exception as error:
        return f"Could not select a city: {error}"


@mcp.tool()
async def read_weather_forecast_israel() -> str:
    """Extract the visible forecast page text for the LLM to answer from."""
    try:
        current_page = await get_page()
        text = await current_page.locator("main").inner_text(timeout=10000)
        cleaned_lines = [line.strip() for line in text.splitlines() if line.strip()]
        return "\n".join(cleaned_lines)
    except PlaywrightTimeout:
        return "The forecast content did not load in time."
    except Exception as error:
        return f"Could not read the forecast page: {error}"


async def cleanup():
    if browser is not None:
        await browser.close()
    if playwright_instance is not None:
        await playwright_instance.stop()



def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
