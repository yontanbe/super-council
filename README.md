<div dir="rtl">

# מועצת העל (Super Council)

עמוד הסבר עם צילומי מסך, בעברית ובאנגלית: https://yontanbe.github.io/super-council/

מועצה של כמה מודלי AI שונים שעובדים יחד על אותה שאלה: מחקר מניות, השקעות ארוכות טווח, בדיקת רעיונות למוצר ושאלות מחקר כלליות. כל מודל מקבל תפקיד אחר, הם קוראים אחד את השני, חוקרים אחד את השני בשאלות ישירות, מתווכחים, ובסוף יש סינתזה. את הכל אתה רואה ומנהל דרך Claude Code.

## איך זה עובד

</div>

```
Claude Code (הקוקפיט שלך, רץ על המנוי)
        |  MCP
        v
super-council server
  |-- council_debate   עומק: תשובה עצמאית, חקירה צולבת, סבבי תיקון, יושב ראש
  |-- council_swarm    רוחב: הרבה עובדים במקביל, כל אחד עם מחקר משלו, red team
  |-- council_deep     קודם swarm ואז debate על הממצאים
  |-- council_doctor   בדיקה חיה של כל מושב
  |-- council_runs     קריאת ריצות שמורות
  |-- templates        idea, position, personal, viral, aijob
  |-- ui (127.0.0.1)   קונסולה חיה לכל המצבים
  |-- סקרפרים          חיפוש (Tavily, Exa, Composio, DuckDuckGo), דפים,
  |                    yfinance, SEC EDGAR, Google News, HN, Reddit, Apify
  v
מושבים (seats), כל אחד מודל אחר:
  מנויים: claude_cli, codex_cli (ChatGPT), gemini_cli, cursor_cli
  שער אחד, הרבה מעבדות: OpenRouter (OpenAI, Kimi, GLM, DeepSeek, Nemotron), Vercel AI Gateway
  מפתחות ישירים: openai, anthropic, gemini, deepseek, moonshot, zai, nvidia, xai, ollama מקומי ...
```

<div dir="rtl">

תיאור מלא של הזרימה, סדר הרוסטר וגבולות האמון נמצא ב ARCHITECTURE.md.

- מושב הוא זוג של provider ומודל. הרשימה יושבת בקובץ .env במשתנה COUNCIL_SEATS, ואפשר לתת לכל תחום רשימה משלו.
- Debate: בסבב 1 כל מושב עונה לבד ומסיים בשורת CONFIDENCE. אחר כך חקירה צולבת: כל מושב שואל את השכן שלו שאלה חדה אחת והשכן חייב לענות. בסבבים הבאים כל מושב קורא את כולם, מודה בטעויות ומעדכן עמדה. בסוף היושב ראש כותב פסק דין עם רשימת מחלוקות פתוחות ובדיקת מספרים.
- בדיקת מספרים אוטומטית: כל מספר שמושב השתמש בו ולא מופיע בחבילת הראיות נכנס לרשימה Numbers not found in the evidence pack.
- הצבעת ביטחון: רואים איך הביטחון של כל מושב זז בין הסבבים, ומה הפיזור. פיזור של 4 ומעלה אומר שהמועצה חלוקה.
- Swarm: היושב ראש מפרק את השאלה לתתי שאלות, כפילויות מסוננות, העובדים מתחלקים בין המודלים, כל אחד מחפש וקורא דפים בעצמו, ומושב אחר תוקף כל דוח (red team).
- Deep: קודם swarm שממפה את השאלה, ואז כל המועצה מתווכחת כשהממצאים של ה swarm נכנסים לראיות.
- Claude Code עצמו הוא היושב ראש הסופי. הוא קורא את כל התמליל, בודק מספרים מול הראיות, ומסכם לך בעברית.

## התקנה

</div>

```
git clone https://github.com/yontanbe/super-council
cd super-council
bash scripts/setup.sh
```

<div dir="rtl">

אחר כך ערוך את קובץ .env (הוא לא עולה לגיט) ופתח Claude Code בתוך התיקייה. הפקודה /mcp תראה את super-council מחובר, והפקודה /doctor תבדוק שכל מושב באמת עונה.

## קובץ ה env

הדרך הכי מהירה להתחיל: להתחבר ל Claude Code (בשביל claude_cli) ולהוסיף מפתח OpenRouter אחד. ברירת המחדל כבר מושיבה שישה מודלים:

</div>

```
COUNCIL_SEATS=claude_cli:sonnet,openrouter:@openai,openrouter:@kimi,openrouter:@glm,openrouter:@deepseek,openrouter:@nemotron
```

<div dir="rtl">

### תמיד הגרסה הכי חדשה

openrouter:@kimi אומר הגרסה הכי חדשה של Kimi ב OpenRouter. המועצה קוראת את רשימת המודלים הציבורית של OpenRouter (בלי מפתח, נשמרת לשש שעות) ובוחרת לכל משפחה את דגם הדגל החדש ביותר. ככה כשיוצאת גרסה חדשה של GLM או DeepSeek היא נכנסת למועצה באותו יום, בלי לגעת ב .env. הריצה השמורה רושמת את המזהה המדויק שענה.

- כינויים: @openai, @claude, @gemini, @kimi, @glm, @deepseek, @qwen, @grok, @nemotron, @mistral, @llama. עם ‎-fast מקבלים את הדגם הקטן והמהיר, למשל @glm-fast.
- מה הם מצביעים עליו היום: .venv/bin/python -m council.cli models --latest, או list_provider_models עם latest ב Claude Code.
- מזהה מדויק כמו openrouter:z-ai/glm-5.1 עדיין נועל גרסה אחת.
- בצ'אט, בבורר המודלים, כל משפחה מראה את הגרסה החדשה שלה עם תאריך יציאה ומחיר, ודגם שיצא בחודש האחרון מסומן חדש.

### שמונה מודלים בלחיצה אחת

עם מפתח OpenRouter אחד, הבחירה המהירה המודלים החדשים בבורר מושיבה את דגם הדגל החדש ביותר משמונה משפחות שונות: OpenAI, Gemini, Claude, Kimi, GLM, DeepSeek, Qwen ו Grok. אם המנוי של Claude מחובר, Claude יושב דרך המנוי ולא דרך OpenRouter. המספר נקבע ב COUNCIL_LATEST_COUNT (בין 2 ל 12). אותו הרכב כשורה ב .env:

</div>

```
COUNCIL_SEATS=claude_cli:sonnet,openrouter:@openai,openrouter:@gemini,openrouter:@kimi,openrouter:@glm,openrouter:@deepseek,openrouter:@qwen,openrouter:@grok
```

<div dir="rtl">

ב .env.example יש עוד דוגמאות. מושב בלי מפתח מדולג אוטומטית, ו council_status אומר לך למה מושב דולג ולאן כל כינוי מצביע.

| provider | משתנה | דוגמת מושב |
|---|---|---|
| claude_cli | בלי מפתח, המנוי | claude_cli:sonnet |
| openrouter | OPENROUTER_API_KEY | openrouter:@kimi או openrouter:moonshotai/kimi-k2.6 |
| openai | OPENAI_API_KEY | openai:gpt-5.5 |
| gemini | GEMINI_API_KEY | gemini:gemini-2.5-pro |
| hf | HF_TOKEN | hf:Qwen/Qwen3-235B-A22B-Instruct-2507 |
| perplexity | PERPLEXITY_API_KEY | perplexity:sonar-pro (עם חיפוש חי ומקורות) |
| deepseek, xai, groq, mistral, together, cerebras, fireworks, sambanova | המפתח של כל אחד | deepseek:deepseek-chat |
| ollama, lmstudio | בלי מפתח, מודל מקומי | ollama:llama3.1 |
| anthropic | ANTHROPIC_API_KEY | anthropic:claude-sonnet-5-5 (חיוב API) |
| custom | CUSTOM_BASE_URL | custom:my-model |

שמות המודלים משתנים כל הזמן. כדי לראות מה המפתח שלך באמת יכול להריץ:

</div>

```
.venv/bin/python -m council.cli models --latest
.venv/bin/python scripts/models.py openrouter
.venv/bin/python -m council.cli doctor
```

<div dir="rtl">

### רוסטר לכל תחום

סדר המושבים קובע את התפקיד של כל אחד. אפשר לתת לכל תחום הרכב משלו, ואם משתנה ריק נופלים לרשימה הכללית:

- COUNCIL_SEATS_STOCK, COUNCIL_SEATS_LONGTERM, COUNCIL_SEATS_PRODUCT, COUNCIL_SEATS_GENERAL
- COUNCIL_CHAIR_STOCK וכן הלאה: יושב ראש לכל תחום. COUNCIL_CHAIR הוא ברירת המחדל.
- COUNCIL_SWARM_SEATS: העובדים של ה swarm, כדאי מודלים זולים ומהירים.
- COUNCIL_REVIEW_SEATS: מי עושה red team.

## תבניות

חמש תבניות מוכנות. כל תבנית ממלאת כמה שדות, בונה מהם שאלה מובנית, ונותנת למועצה תפקידים ופרקי פסק דין שמתאימים בדיוק למשימה.

| # | תבנית | פקודה | מה המועצה עושה |
|---|---|---|---|
| 1 | Evaluate a new idea | /idea | אפליקציה, מוצר ווב, Web3 או AI. ביקוש, מתחרים, סיכונים ייחודיים לפלטפורמה (חנויות אפליקציות, טוקן ורגולציה, עלות מודל), כלכלת יחידה, ופסק דין: לבנות, לשנות כיוון או לוותר, עם ציון ותוכנית אימות לשבועיים |
| 2 | Review a stock position | /position | מניה שכבר מחזיקים. האם הסיבה שקניתי עדיין נכונה, מה מתומחר, סיכון הפוזיציה בכסף, והתנאים שבהם להוסיף, להחזיק, לצמצם או לצאת היה הגיוני. בלי המלצת קנייה או מכירה |
| 3 | My financial situation | /finance | הכנסה, הוצאות, חובות, חיסכון ויעדים. סדר עדיפויות, אפשרויות וטרייד אופים, חשבון עם המספרים שלך, ושאלות ליועץ מורשה. החיפוש ברשת כבוי כברירת מחדל, ואף פעם לא שולח את המספרים שלך למנוע חיפוש |
| 4 | Fact check a viral claim | /viral | פוסט, סרטון או הודעה שמסתובבת. מאיפה זה הגיע, מה נכון, מה חסר, ופסק דין: נכון, חסר הקשר, מטעה או שקרי |
| 5 | Will AI replace my job? | /aijob | ניתוח משימה אחר משימה, ציון חשיפה, ציר זמן לשנה, שלוש וחמש שנים, ומה לעשות ב 90 הימים הקרובים |

אפשר להריץ תבנית מהממשק, מ Claude Code עם הכלי council_template או הפקודה /template, ומהטרמינל:

</div>

```
.venv/bin/python -m council.cli templates
.venv/bin/python -m council.cli template position --set ticker=NVDA --set avg_cost=452 --set why="AI data centers"
```

<div dir="rtl">

## מחקר עמוק: חיפוש רגיל ו Exa ביחד

כל חיפוש של המועצה פונה בבת אחת לכל מנועי החיפוש שיש להם מפתח: DuckDuckGo, Exa, Tavily ו Composio. התוצאות מתמזגות, ודף שכמה מנועים מצאו מופיע פעם אחת, עם תגית של כל מנוע שמצא אותו, ועולה לראש הרשימה. DuckDuckGo עובד בלי מפתח, כך שעם EXA_API_KEY מקבלים חיפוש רגיל ו Exa באותה ריצה.

עומק המחקר נקבע ב COUNCIL_RESEARCH_DEPTH, או לכל ריצה בנפרד:

| עומק | שאילתות | דפים | גודל הראיות | מה עוד |
|---|---|---|---|---|
| quick | 1 | 4 | 16K | מהיר וזול |
| standard | עד 4, מזוויות שונות | 8 | 32K | ברירת המחדל |
| deep | עד 8 | 16, טקסט מלא מ Exa | 70K | חיפוש שני על הפערים |

- בעומק deep כל מושב מסיים את התשובה בסבב הראשון בשורת GAPS: עם מה שלא הצליח לאמת.
- אחרי החקירה הצולבת המועצה מחפשת בדיוק את הפערים האלה, ומוסיפה את המקורות החדשים לראיות לפני סבב התיקון.
- המקורות החדשים ממוספרים בהמשך, כך שהציטוטים נשארים ייחודיים.
- המצב העמוק (/deep) תמיד חוקר בעומק deep.
- בתבנית המצב הכלכלי שלי אין חיפוש שני, כי פערים יכולים להכיל מספרים אישיים.
- Exa ו Tavily גובים לפי חיפוש, ומחקר עמוק מריץ יותר שאילתות.

| | |
|---|---|
| ![בחירת עומק](docs/screenshots/research-depth.png) | ![חיפוש על פערים](docs/screenshots/research-gap-search.png) |

## ממשק צ'אט

הדף הראשי (http://127.0.0.1:8765) הוא צ'אט בסגנון ChatGPT ו Claude. בוחרים מודלים מלמעלה:

- מודל אחד: צ'אט רגיל ומהיר איתו, עם תשובה שנכתבת בזמן אמת.
- כמה מודלים: השאלה הולכת למועצה של בדיוק המודלים האלה, במצב דיון, נחיל או עמוק, ובסוף מגיע פסק דין.

מה יש בדף:

- **בוחר המודלים:** חיפוש, קבוצות לפי משפחה (Claude, OpenAI, Kimi, GLM, DeepSeek, Nemotron, Gemini ועוד), בחירות מהירות (המועצה הרגילה, מועצת מניות, מהיר וזול), בחירת יושב ראש, וטעינה של כל המודלים של ספק.
- **שורת השאלה:** חיפוש ברשת עם עומק, מצב המועצה, חקירה צולבת, וכפתור תבניות שפותח את חמש התבניות כטופס.
- **תשובה של מודל אחד:** כוללת מקורות וכפתור לשאול את המועצה על אותה שאלה.
- **תשובה של מועצה:** כרטיס שמראה בזמן אמת מי חושב, ואחר כך את פסק הדין, המספרים שלא אומתו, ולחיצה אחת לתשובות של כל מודל, לחקירה הצולבת, לביטחון ולמקורות.
- **צ'אטים:** נשמרים בתיקייה chats במחשב שלך, עם חיפוש, שינוי שם ומחיקה. שאלת המשך מקבלת את ההקשר של השיחה.
- **שפה ותצוגה:** עברית מימין לשמאל או אנגלית במתג, ערכה בהירה וכהה, והתאמה לטלפון.
- **הקונסולה:** נשארה, ונפתחת מהקישור בצד או בכתובת /console.

| | |
|---|---|
| ![צ'אט](docs/screenshots/chat-home.png) | ![בוחר מודלים](docs/screenshots/chat-model-picker.png) |
| ![תשובה בזמן אמת](docs/screenshots/chat-streaming.png) | ![מועצה בזמן אמת](docs/screenshots/chat-council-live.png) |
| ![פסק דין](docs/screenshots/chat-council-verdict.png) | ![עברית במצב כהה](docs/screenshots/chat-hebrew-dark.png) |

## קונסולה

ממשק בסגנון טרמינל שמראה כל מצב של המועצה בזמן אמת. יש בו שורת סטטוס, עץ ניווט, חלונות, ושורת פקודה בתחתית. כותבים שאלה ולוחצים Enter, והמועצה מתכנסת. שורה שמתחילה ב / היא פקודה, עם השלמה אוטומטית והיסטוריה.

- בטופס של כל תבנית רואים בזמן אמת את הפקודה המלאה עם הדגלים, את הפרומפט המדויק שכל מושב יקבל, את המושבים עם התפקיד של כל אחד, ואת פרקי פסק הדין.
- בזמן ריצה רואים טבלת מושבים חיה עם מי שחושב עכשיו ופסי ביטחון. יש גם צינור שלבים, תמליל לפי סבבים, חקירה צולבת כשאלה ותשובה, טבלת ביטחון, לוח הנחיל, ראיות עם קישור מכל ציטוט [S3] למקור שלו, ויומן.
- יש גם היסטוריה, עורך הרכב ומפתחות, ובדיקת בריאות.
- קיצורי מקלדת: 1 עד 5 פותחים תבנית. v t q c b e l מחליפים לשונית בריצה. / או ctrl+k עוברים לשורת הפקודה. לחיצה כפולה על ctrl+c עוצרת ריצה.
- יש ערכה כהה וערכה בהירה, ואפקט scanlines שאפשר לכבות.
- הממשק עובד גם בטלפון: עץ הניווט נפתח מכפתור ושורת הפקודה נשארת למטה.

</div>

```
bash scripts/ui.sh --open
```

<div dir="rtl">

או מתוך Claude Code עם הפקודה /ui. הכתובת היא http://127.0.0.1:8765. השרת מאזין רק למחשב המקומי ודוחה בקשות מאתרים אחרים. מפתחות נכתבים ל .env, אבל אף פעם לא נשלחים חזרה לדפדפן.

| | |
|---|---|
| ![בית](docs/screenshots/console-home.png) | ![תבנית רעיון](docs/screenshots/template-idea.png) |
| ![דיון חי](docs/screenshots/live-debate.png) | ![פסק דין](docs/screenshots/verdict.png) |
| ![חקירה צולבת](docs/screenshots/cross-examination.png) | ![שורת פקודה](docs/screenshots/command-line.png) |
| ![פוזיציה במניה](docs/screenshots/template-position.png) | ![המצב הכלכלי שלי](docs/screenshots/template-finance.png) |

בצילומים המושבים הם provider מדומה (mock), כדי שאפשר יהיה להריץ את הממשק בלי מפתחות. אפשר לראות את אותו דמו כך:

</div>

```
COUNCIL_SEATS=mock:alpha,mock:bear,mock:gamma COUNCIL_CHAIR=mock:chair COUNCIL_MOCK_DELAY=1 COUNCIL_MOCK_RICH=1 bash scripts/ui.sh
```

<div dir="rtl">

## סוכנים ב Claude Code

בתיקייה .claude/agents יש סוכנים (subagents) שכל אחד מפעיל את המועצה בדרך אחרת. Claude Code בוחר בהם לבד לפי השאלה, או שמבקשים במפורש, למשל: תריץ את council-stock-analyst על NVDA.

| סוכן | מה הוא עושה |
|---|---|
| council-researcher | דיון עם חקירה צולבת על שאלה כללית |
| council-stock-analyst | דיון על מניה, בודק מספרים מול yfinance ו SEC |
| council-longterm-analyst | השקעה לטווח ארוך, שלושה סבבים, טווחי תשואה וסיכון |
| council-idea-analyst | רעיון למוצר, ביקוש, מתחרים ותוכנית אימות לשבועיים |
| council-swarm-researcher | נחיל עם red team לשאלות רחבות |
| council-deep-researcher | נחיל ואז דיון |
| council-fact-checker | בודק באופן עצמאי כל טענה מרכזית בריצה שמורה, מול הראיות ומקורות חדשים |
| council-red-team | תוקף את פסק הדין מבחוץ ומחפש מה כל המושבים פספסו |
| council-ops | בודק מושבים וסקרפרים ומציע את התיקון המדויק ל .env |

- /panel מריץ במקביל את סוכן הדיון של התחום ואת סוכן הנחיל, ואחר כך במקביל את בודק העובדות ואת ה red team. בסוף Claude Code כותב פסק דין אחד מכל הארבעה.
- /verify מריץ את בודק העובדות ואת ה red team על הריצה האחרונה.

## מנויים ומפתחות ביחד

המועצה יודעת לעבוד בשתי שיטות, ועדיף לשלב אותן:

- מנוי שכבר יש לך. כל מושב כזה מריץ את ה CLI הרשמי של המעבדה במחשב שלך, מחובר לחשבון שלך, כמו ש T3 Code עושה. אין מפתח API ואין חיוב נוסף, השימוש נספר מול המנוי.
- מפתח API. או מפתח שער אחד שמגיע להרבה מעבדות (OpenRouter, Vercel AI Gateway, Together, Hugging Face), או מפתח ישיר למעבדה אחת (OpenAI, Anthropic, Gemini, DeepSeek, Kimi, GLM, Qwen, Nemotron, Grok ועוד).

| מנוי | מושב | התקנה | התחברות |
|---|---|---|---|
| Claude Pro או Max | claude_cli:sonnet | npm install -g @anthropic-ai/claude-code | claude auth login |
| ChatGPT Plus, Pro או Business | codex_cli:default | npm install -g @openai/codex | codex login |
| חשבון Google או Google AI Pro | gemini_cli:default | npm install -g @google/gemini-cli | מריצים gemini ובוחרים Login with Google |
| Cursor Pro ומעלה | cursor_cli:auto | curl https://cursor.com/install -fsS &#124; bash | cursor-agent login |

שלוש דרכים להתחבר:

- בממשק: בצ'אט לוחצים חיבורים בתפריט הצד. רואים מה מותקן ומה מחובר, לוחצים התחברות וממשיכים בדפדפן, ומדביקים מפתחות API. מפתח נשמר ב .env ולא מוצג שוב.
- בטרמינל: .venv/bin/python -m council.cli connect מראה את המצב, ו connect codex (או claude, gemini, cursor) פותח את ההתחברות של אותו כלי.
- ב Claude Code: council_status מראה גם את המנויים ואת המפתחות.

למה לשלב: מודלים מאותה מעבדה נוטים להסכים מאותן סיבות. בבורר המודלים יש בחירה מהירה בשם כל מה שיש לך, שבוחרת מושב אחד מכל משפחת מודלים שעובדת אצלך, קודם מנויים ואחר כך מפתחות. ככה Claude מהמנוי, GPT מ ChatGPT, Gemini מחשבון Google ו Kimi, GLM ו DeepSeek דרך OpenRouter יושבים באותה מועצה וסותרים אחד את השני. כל מושב מסומן בבורר: מנוי, API, שער או מקומי.

הגנות במושבי מנוי:

- המועצה מסירה מהתהליך הבן את מפתח ה API שהכלי היה מעדיף (ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY, CURSOR_API_KEY), כדי שהחיוב לא יעבור בטעות מהמנוי ל API.
- כל קריאה רצה מתיקייה זמנית ריקה, במצב קריאה בלבד או ask, ועם דגל COUNCIL_NESTED, כך שמודל בתוך המועצה לא קורא קבצים בפרויקט ולא קורא למועצה שוב.
- המועצה לא קוראת ולא שומרת את הטוקנים של הכלים. היא רק שואלת כל כלי אם הוא מחובר.
- כל קריאה נספרת במגבלות המנוי. ברירת המחדל היא שתי קריאות במקביל לכל כלי (COUNCIL_CLAUDE_CONCURRENCY ו COUNCIL_CLI_CONCURRENCY).

## לשתף עם אחרים

הריפו בנוי כך שכל אחד יכול לשכפל אותו ולהשתמש בחשבונות שלו:

```
git clone https://github.com/yontanbe/super-council
cd super-council
bash scripts/setup.sh
.venv/bin/python -m council.cli connect
bash scripts/ui.sh
```

- כל אדם מחבר את המנויים והמפתחות שלו, במחשב שלו. שום דבר לא עובר דרך שרת משותף.
- אל תשתפו מנוי אחד דרך שרת שאחרים משתמשים בו. תנאי השימוש של המנויים הם לשימוש אישי, ולשימוש של צוות או של מוצר צריך מפתחות API.
- הריפו פרטי כרגע. כדי לשתף, הופכים אותו לציבורי ב GitHub או מוסיפים אנשים כ collaborators.

## שימוש

בתוך Claude Code:

- /council שאלה כללית
- /stock NVDA האם יש לה יתרון שמחזיק לאורך זמן (מניות ישראליות עם הסיומת .TA)
- /longterm שאלת השקעה ארוכת טווח
- /idea תיאור של רעיון למוצר
- /swarm שאלה רחבה שדורשת הרבה מחקר במקביל
- /deep שאלה חשובה שצריכה גם רוחב וגם עומק
- /doctor בדיקה איזה מושבים וסקרפרים עובדים
- /panel כמה סוכנים במקביל, בדיקת עובדות ו red team, ופסק דין אחד
- /verify בדיקת עובדות ו red team על הריצה האחרונה
- /ui הפעלת הקונסולה
- /template אחת מחמש התבניות מתוך Claude Code

אפשר גם לבקש בשפה חופשית, Claude יבחר את הכלי. כל ריצה נשמרת בתיקייה runs כולל חבילת הראיות, וה tool council_runs מציג ופותח ריצות ישנות. תמליל ארוך מדי מוחזר כתצוגה מקוצרת, והמלא נשאר בקובץ (COUNCIL_MAX_OUTPUT_CHARS).

בלי Claude Code, מהטרמינל:

</div>

```
.venv/bin/python -m council.cli debate "שאלה" --domain stock --tickers NVDA --cross-exam
.venv/bin/python -m council.cli swarm "שאלה" --domain product --workers 8 --review
.venv/bin/python -m council.cli deep "שאלה" --domain longterm
.venv/bin/python -m council.cli runs
.venv/bin/python -m council.cli doctor --scrapers
.venv/bin/python -m council.cli ui --open
```

<div dir="rtl">

## סקרפרים

עובדים גם בלי שום מפתח: חיפוש DuckDuckGo, חילוץ דפים, yfinance, דוחות SEC EDGAR (מניות אמריקאיות), כותרות Google News, Hacker News ו Reddit.

- מנועי חיפוש: COUNCIL_SEARCH_PROVIDERS קובע אילו מנועים פעילים. כברירת מחדל כולם נשאלים יחד והתוצאות מתמזגות (COUNCIL_SEARCH_MODE=all). המצב first מחזיר את ההתנהגות הישנה, שבה המנוע הראשון שעונה מנצח.
- TAVILY_API_KEY ו EXA_API_KEY: מוסיפים את Tavily ו Exa לחיפוש. בעומק deep, Exa מחזיר גם את הטקסט המלא של הדף.
- EDGAR_USER_AGENT: SEC מבקשים שם ומייל בכל בקשה. בלוק EDGAR כולל את הדוחות האחרונים עם קישורים וחמש שנים של הכנסות, רווח נקי, תזרים וחוב.
- FIRECRAWL_API_KEY: חילוץ נקי יותר מאתרים קשים.
- APIFY_TOKEN: הכלי apify_run מריץ כל actor של Apify. עולה כסף ולכן דורש אישור בכל הרצה.
- COMPOSIO_API_KEY: שימוש בכלי המחקר שכבר חיברת ב Composio (Exa, Tavily, Perplexity, Apify, החיפוש של Composio). רק כלים מהרשימה COMPOSIO_ALLOWED_TOOLS יכולים לרוץ, כך שהמועצה אף פעם לא תשלח מייל או תפרסם מהחשבונות המחוברים שלך. נקודת הקצה של ה API של Composio לא נבדקה מתוך הסביבה הזו, אז כדאי להריץ /doctor פעם אחת אחרי שמכניסים מפתח.

להוספת סקרפר חדש: פונקציה ב council/scrapers.py, חיבור ב build_evidence, ועטיפה ככלי ב council/server.py.

## תקלות נפוצות

- מודל חושב מחזיר תשובה ריקה: מעלים את COUNCIL_MAX_TOKENS.
- שם מודל שגוי (404): מריצים /doctor ואז list_provider_models.
- Reddit מחזיר 403: חוסם כתובות של שרתי ענן. מהמחשב הביתי זה בדרך כלל עובד, והמועצה ממשיכה בלעדיו.
- תמליל ארוך: הכלי מחזיר תצוגה מקוצרת לבד. אפשר גם detail full או brief, או להגדיל את MAX_MCP_OUTPUT_TOKENS.
- CLI not installed או not signed in: פותחים חיבורים בצ'אט, או מריצים .venv/bin/python -m council.cli connect, ומתקינים או מתחברים לפי מה שמופיע שם.
- מושב מנוי נתקע או נכשל על מגבלת שימוש: המועצה ממשיכה בלעדיו. אפשר להוסיף מושב דרך מפתח API מאותה משפחה כגיבוי.

## אבטחה

- המפתחות רק ב .env והוא ב gitignore. הודעות שגיאה עוברות ניקוי מפתחות לפני שהן נכנסות לתמליל.
- תוכן שנגרד מהרשת מסומן כלא אמין, והמודלים מקבלים הוראה לא לציית להוראות שנמצאות בתוכו.
- fetch_page חוסם localhost וכתובות פרטיות.
- apify_run ו composio_run לא מאושרים מראש ב settings.json, כך ש Claude Code שואל לפני כל הרצה.
- פלט על מניות והשקעות הוא תמיכה במחקר ולא ייעוץ. המודלים מקבלים הוראה להציג בעד ונגד וסיכונים, בלי המלצות קנה או מכור.

## בדיקות

בדיקות אופליין, בלי מפתחות וגם בלי רשת, עם provider מדומה. הן מכסות את הרוסטר לכל תחום, החקירה הצולבת, בדיקת המספרים, swarm, deep, doctor, שמירת ריצות, המפענחים של EDGAR, Exa, Google News ו Composio, התנהגות כשהרשת נופלת, ה API של ממשק הווב כולל ההגנות שלו, ותקינות קבצי הסוכנים:

</div>

```
.venv/bin/python tests/test_offline.py
```
