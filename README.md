# Israeli Weather MCP — Claude Reads the Forecast Through a Real Browser

Ask in plain language, in Hebrew or in English ("What's the weather in Haifa today?"). Claude answers by driving a real browser, step by step, through MCP tools on an Israeli forecast site.

Israel has no free public weather API like the US National Weather Service. So instead of calling an API, this project gives the model **browser tools** built with Playwright. The model decides when to open the site, search for the city, choose it and read the page, and then answers from what it read.

<p align="center">
  <img src="docs/demo.gif" alt="Claude answers a Hebrew question about the weather in Haifa by calling the browser tools, shown next to the browser" width="900">
</p>
<p align="center"><sub>Demo with Hebrew and English subtitles · <a href="docs/demo.webm">sharper video (webm)</a></sub></p>

## How it works

```mermaid
flowchart LR
    U[Question in the terminal] --> H[host.py<br/>chat loop]
    H <--> C[Claude<br/>claude-haiku-4-5]
    H <-- stdio --> IL[weather_Israel.py<br/>MCP server]
    H <-- stdio --> US[weather_USA.py<br/>MCP server]
    IL --> B[Chromium via Playwright<br/>weather2day.co.il]
    US --> N[api.weather.gov]
```

1. `host.py` starts both MCP servers as child processes and collects their tools. Each tool name is prefixed with its server name, so tools from different servers can never collide.
2. The question and the tool list go to Claude. When Claude asks for a tool, the host runs it on the right server and sends the result back. This loop repeats until Claude answers without calling a tool.
3. The Israeli server keeps a single browser page open between calls, so the four tools work as consecutive steps on the same page.

### The tools

| Server | Tool | What it does |
|---|---|---|
| Israel | `open_weather_forecast_israel` | Opens the forecast site in Chromium |
| Israel | `enter_weather_forecast_city_israel` | Types the city name and waits for suggestions |
| Israel | `select_weather_forecast_city_israel` | Picks the suggestion that matches the city (or the first one) and opens its forecast |
| Israel | `read_weather_forecast_israel` | Returns the forecast text for the model to answer from |
| USA | `get_alerts_in_USA` | Active weather alerts for a US state (NWS API) |
| USA | `get_forecast_in_USA` | Forecast for a latitude and longitude (NWS API) |

The US server follows the official MCP quickstart example and serves as a reference for a server built on an API. The Israeli server is the browser-based counterpart.

### Making the browser steps reliable

- **When the site shows no suggestions.** Typing a city sometimes produces no suggestion list. In that case the tool looks the name up in the city list the site itself loads (`/cities.js`), ignoring niqqud, hyphens and extra spaces. The next step then navigates straight to that city's page.
- **Errors come back as text.** Every tool catches timeouts and returns a short message, such as "Check the spelling and try again", so the model can recover instead of the conversation breaking.

## Run it

Requirements: Python 3.13, [uv](https://docs.astral.sh/uv/) and an Anthropic API key.

```bash
uv sync
uv run playwright install chromium
cp .env.example .env        # add your ANTHROPIC_API_KEY
uv run host.py
```

The browser opens in visible mode, so you can watch every step. Type `quit` to exit.

Try:

- מה מזג האוויר היום בתל אביב?
- What's the forecast for Haifa?
- Are there any weather alerts in California?

> If the project lives in a cloud-synced folder that doesn't allow hard links, run `uv sync` with `UV_LINK_MODE=copy`.
> Behind a network that inspects TLS traffic, set `ALLOW_INSECURE_SSL=1` in `.env`. Certificate checks are on by default.

## Project structure

```
host.py            chat loop: connects Claude to the MCP servers and runs the tool-use loop
client.py          generic MCP client over stdio (one per server)
weather_Israel.py  MCP server: Playwright tools for the Israeli forecast site
weather_USA.py     MCP server: US forecasts and alerts from the NWS API
```

## Limitations

- The Israeli tools depend on the site's current HTML (the search field ID and the suggestion list). A redesign of the site would require updating the selectors.
- Only one browser page is shared across all calls, so the server handles one conversation at a time.

## Tech stack

Python 3.13 · MCP (Python SDK, FastMCP) · Anthropic API (tool use) · Playwright · httpx · uv

---

Built by Hadassa Miller.
