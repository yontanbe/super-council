<div dir="rtl">

# מועצת העל (Super Council)

מועצה של כמה מודלי AI שונים שעובדים יחד על אותה שאלה: מחקר מניות, השקעות ארוכות טווח, בדיקת רעיונות למוצר ושאלות מחקר כלליות. כל מודל מקבל תפקיד אחר, הם קוראים אחד את השני, מתווכחים, ובסוף יש סינתזה. את הכל אתה רואה ומנהל דרך Claude Code.

## איך זה עובד

</div>

```
Claude Code (הקוקפיט שלך, רץ על המנוי)
        |  MCP
        v
super-council server
  |-- council_debate   עומק: סבבי דיון בין המושבים
  |-- council_swarm    רוחב: עשרות סוכנים במקביל, כל אחד עם מחקר משלו
  |-- סקרפרים          חיפוש, דפים, מניות, HN, Reddit, Apify
  v
מושבים (seats), כל אחד מודל אחר:
  claude_cli | openai | gemini | openrouter | hf | xai | deepseek | groq | ...
```

<div dir="rtl">

- מושב הוא זוג של provider ומודל. הרשימה כולה יושבת בקובץ .env במשתנה COUNCIL_SEATS.
- Debate: סבב 1 כל מושב עונה לבד. סבב 2 ואילך כל מושב קורא את האחרים, מודה בטעויות ומעדכן עמדה. בסוף היושב ראש (chair) כותב סינתזה.
- Swarm: היושב ראש מפרק את השאלה לתתי שאלות, העובדים מתחלקים בין כל המודלים, כל אחד מחפש וקורא דפים בעצמו, ואפשר להוסיף סבב ביקורת (red team) שבו מושב אחר תוקף כל דוח.
- התפקידים משתנים לפי תחום. במניות למשל: תומך, מתנגד, מעריך שווי, קצין סיכונים, מאקרו וספקן סיפורים.
- Claude Code עצמו הוא היושב ראש הסופי. הוא קורא את כל התמליל, בודק מספרים מול הראיות, ומסכם לך בעברית.

## התקנה

</div>

```
git clone https://github.com/yontanbe/super-council
cd super-council
bash scripts/setup.sh
```

<div dir="rtl">

אחר כך ערוך את קובץ .env (הוא לא עולה לגיט) ופתח Claude Code בתוך התיקייה. הפקודה /mcp בתוך Claude Code תראה את super-council מחובר. את החיבור מגדיר הקובץ mcp.json שבריפו, וההרשאות לכלים הרגילים מוגדרות ב settings.json.

## קובץ ה env

מתחילים עם מפתח אחד או שניים. מושב בלי מפתח מדולג אוטומטית, ו council_status אומר לך למה.

| provider | משתנה | דוגמת מושב |
|---|---|---|
| claude_cli | בלי מפתח, המנוי | claude_cli:sonnet |
| anthropic | ANTHROPIC_API_KEY | anthropic:claude-sonnet-5-5 |
| openai | OPENAI_API_KEY | openai:gpt-5 |
| gemini | GEMINI_API_KEY | gemini:gemini-2.5-pro |
| openrouter | OPENROUTER_API_KEY | openrouter:deepseek/deepseek-r1 |
| hf | HF_TOKEN | hf:Qwen/Qwen3-235B-A22B-Instruct-2507 |
| xai, deepseek, groq, mistral, together | XAI_API_KEY ועוד | xai:grok-4 |
| custom | CUSTOM_BASE_URL ו CUSTOM_API_KEY | custom:llama3.1 (למשל Ollama מקומי) |

שמות המודלים בטבלה הם דוגמאות והם משתנים כל הזמן. כדי לראות מה המפתח שלך באמת יכול להריץ:

</div>

```
.venv/bin/python scripts/models.py openai
.venv/bin/python scripts/models.py openrouter
```

<div dir="rtl">

סדר המושבים קובע את התפקיד של כל אחד. COUNCIL_CHAIR קובע מי כותב את הסינתזה ומתכנן את ה swarm.

## Claude על המנוי

המושב claude_cli מריץ את ה claude CLI המקומי במצב headless, אז הוא עובד על המנוי של מי שמחובר ל Claude Code במחשב הזה. אין צורך במפתח API, וזה עובד אותו דבר אצל כל אדם אחר שמשכפל את הריפו ומתחבר עם המנוי שלו.

- המועצה מסירה בכוונה את ANTHROPIC_API_KEY מהתהליך הבן, כדי שהחיוב לא יעבור בטעות מהמנוי ל API.
- הקריאות רצות מתיקייה זמנית ריקה ועם דגל COUNCIL_NESTED, כך ש Claude בתוך המועצה לא יכול לקרוא למועצה שוב.
- כל קריאה נספרת במגבלות המנוי. ברירת המחדל מריצה שתי קריאות Claude במקביל (COUNCIL_CLAUDE_CONCURRENCY).

## שימוש

בתוך Claude Code:

- /council שאלה כללית
- /stock NVDA האם יש לה יתרון שמחזיק לאורך זמן (מניות ישראליות עם הסיומת .TA)
- /longterm שאלת השקעה ארוכת טווח
- /idea תיאור של רעיון למוצר
- /swarm שאלה רחבה שדורשת הרבה מחקר במקביל

אפשר גם לבקש בשפה חופשית, Claude יבחר את הכלי. כל ריצה נשמרת בתיקייה runs כולל חבילת הראיות, כך שאפשר לבדוק מאיפה כל מספר הגיע.

בלי Claude Code, מהטרמינל:

</div>

```
.venv/bin/python -m council.cli debate "שאלה" --domain stock --tickers NVDA
.venv/bin/python -m council.cli swarm "שאלה" --domain product --workers 8 --review
```

<div dir="rtl">

## סקרפרים

עובדים גם בלי שום מפתח: חיפוש DuckDuckGo, חילוץ דפים, נתוני מניות מ yfinance, ו Hacker News. מפתחות אופציונליים משדרגים:

- TAVILY_API_KEY: חיפוש טוב יותר
- FIRECRAWL_API_KEY: חילוץ נקי יותר מאתרים קשים
- APIFY_TOKEN: הכלי apify_run מריץ כל actor של Apify (לינקדאין, מפות, רשתות). הוא עולה כסף ולכן דורש אישור בכל הרצה

להוספת סקרפר חדש מוסיפים פונקציה ב council/scrapers.py ועוטפים אותה ככלי ב council/server.py.

## תקלות נפוצות

- מודל חושב מחזיר תשובה ריקה: מעלים את COUNCIL_MAX_TOKENS.
- Reddit מחזיר 403: חוסם כתובות של שרתי ענן. מהמחשב הביתי זה בדרך כלל עובד, והמועצה ממשיכה בלעדיו.
- תמליל ארוך מדי ב Claude Code: מגדילים את MAX_MCP_OUTPUT_TOKENS או מורידים סבבים ומושבים.
- claude CLI not found: מתקינים Claude Code ומריצים claude פעם אחת להתחברות.

## אבטחה

- המפתחות רק ב .env והוא ב gitignore.
- תוכן שנגרד מהרשת מסומן כלא אמין, והמודלים מקבלים הוראה לא לציית להוראות שנמצאות בתוכו.
- fetch_page חוסם localhost וכתובות פרטיות.
- פלט על מניות והשקעות הוא תמיכה במחקר ולא ייעוץ. המודלים מקבלים הוראה להציג בעד ונגד וסיכונים, בלי המלצות קנה או מכור.

## בדיקות

בדיקות אופליין, בלי מפתחות וגם בלי רשת, עם provider מדומה:

</div>

```
.venv/bin/python tests/test_offline.py
```

<div dir="rtl">

הקוד נבדק גם מול mcp בגרסה 1 וגם בגרסה 2, כולל חיבור stdio אמיתי.

</div>
