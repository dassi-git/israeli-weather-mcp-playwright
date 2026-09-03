# Israeli Weather MCP

MCP Server שמביא תחזית מזג אוויר בישראל דרך דפדפן Playwright ואתר [Weather2day](https://www.weather2day.co.il/forecast).

## מה הפרויקט עושה

ה-Agent יכול להפעיל את כלי ה-MCP הבאים:

- `open_weather_forecast_israel` פותח את אתר התחזית בדפדפן Chromium.
- `enter_weather_forecast_city_israel` מזין שם עיר וממתין לרשימת ההצעות.
- `select_weather_forecast_city_israel` בוחר את העיר הראשונה ברשימה.
- `read_weather_forecast_israel` מחלץ את תוכן אזור התחזית ומחזיר אותו ל-LLM.

## התקנה והרצה

נדרש Python 3.13, `uv` ומפתח `ANTHROPIC_API_KEY`.

```powershell
$env:UV_LINK_MODE="copy"
uv sync
uv run playwright install chromium
Copy-Item .env.example .env
# ערכי את .env והכניסי את מפתח Anthropic שלך
uv run host.py
```

`UV_LINK_MODE=copy` שימושי כאשר תיקיית הפרויקט נמצאת בתיקייה שמסונכרנת בענן ואינה מאפשרת hardlinks.

הדפדפן נפתח במצב גלוי. כדי להפסיק את הצ'אט הקלידי `quit`.

## דוגמאות לשאלות

- מה מזג האוויר היום בתל אביב?
- תני לי תחזית לחיפה.
- מה צפוי בירושלים בימים הקרובים?

כדי לקבל תשובה מלאה, ה-Agent צריך להפעיל את הכלים לפי הסדר: פתיחת האתר, הזנת עיר, בחירת העיר, ולבסוף חילוץ תוכן התחזית.

## מבנה

- `host.py` צ'אט טרמינל שמחבר את Claude לשרתי ה-MCP.
- `client.py` לקוח MCP גנרי בתקשורת stdio.
- `weather_USA.py` שרת הדוגמה המשתמש ב-API של ארה"ב.
- `weather_Israel.py` שרת התחזית הישראלי המשתמש ב-Playwright.
