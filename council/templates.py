"""Council templates: ready made research briefs with their own seats roles,
verdict sections, form fields and evidence plan.

A template turns a few form inputs into one well structured question, picks
the roster (COUNCIL_SEATS_<DOMAIN>) and the evidence domain, and gives the
council roles that fit the job. The MCP server, the CLI and the web UI all
use the same definitions, so a template behaves the same everywhere.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .roles import MONEY_GUARDRAIL, Domain, Role


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    kind: str = "text"  # text, textarea, select, number, url, ticker
    required: bool = False
    options: tuple[str, ...] = ()
    placeholder: str = ""
    default: str = ""
    help: str = ""

    def json(self) -> dict:
        return {"key": self.key, "label": self.label, "kind": self.kind, "required": self.required,
                "options": list(self.options), "placeholder": self.placeholder, "default": self.default,
                "help": self.help}


@dataclass(frozen=True)
class Template:
    key: str
    title: str
    tagline: str
    command: str              # short name for the command line, for example idea
    roster_domain: str        # which COUNCIL_SEATS_<DOMAIN> roster sits at the table
    evidence_domain: str      # which evidence plan build_evidence follows
    domain: Domain            # roles, focus, guardrail and verdict sections
    fields: tuple[Field, ...]
    intro: str                # first line of the built question, {field} placeholders
    checks: tuple[str, ...] = ()
    kind_checks: dict = field(default_factory=dict)  # extra checks keyed by a select value
    default_mode: str = "debate"
    default_rounds: int = 2
    research_default: bool = True
    news: bool | None = None
    search: str = ""          # evidence search query; {field} placeholders. Empty: the intro
    ticker_field: str = ""
    url_field: str = ""
    privacy_note: str = ""
    tags: tuple[str, ...] = ()

    # ---------------------------------------------------------------- inputs

    def clean(self, inputs: dict) -> dict:
        out = {}
        for f in self.fields:
            v = str((inputs or {}).get(f.key, "") or "").strip()
            if not v and f.default:
                v = f.default
            if f.kind == "ticker":
                v = re.sub(r"[^A-Za-z0-9.\-]", "", v).upper()[:15]
            if f.kind == "select" and v and f.options and v not in f.options:
                v = f.options[0]
            out[f.key] = v[:4000]
        return out

    def missing(self, inputs: dict) -> list[str]:
        vals = self.clean(inputs)
        return [f.label for f in self.fields if f.required and not vals.get(f.key)]

    def _fill(self, text: str, vals: dict) -> str:
        return re.sub(r"\{(\w+)\}", lambda m: vals.get(m.group(1), "") or "", text).strip()

    def question(self, inputs: dict) -> str:
        vals = self.clean(inputs)
        lines = [self._fill(self.intro, vals)]
        details = [f"- {f.label}: {vals[f.key]}" for f in self.fields if vals.get(f.key) and f.key not in self._intro_keys()]
        if details:
            lines += ["", "DETAILS FROM THE USER:"] + details
        checks = list(self.checks)
        for fkey, mapping in self.kind_checks.items():
            checks += list(mapping.get(vals.get(fkey, ""), ()))
        if checks:
            lines += ["", "THE COUNCIL MUST COVER:"] + [f"- {c}" for c in checks]
        return "\n".join(lines).strip()

    def _intro_keys(self) -> set[str]:
        return set(re.findall(r"\{(\w+)\}", self.intro))

    def search_query(self, inputs: dict) -> str:
        vals = self.clean(inputs)
        q = self._fill(self.search, vals) if self.search else self._fill(self.intro, vals)
        return " ".join(q.split())[:200]

    def tickers(self, inputs: dict) -> list[str]:
        v = self.clean(inputs).get(self.ticker_field, "") if self.ticker_field else ""
        return [v] if v else []

    def urls(self, inputs: dict) -> list[str]:
        v = self.clean(inputs).get(self.url_field, "") if self.url_field else ""
        return [v] if v.startswith(("http://", "https://")) else []

    def title_for(self, inputs: dict) -> str:
        vals = self.clean(inputs)
        return " ".join(self._fill(self.intro, vals).split())[:140]

    def json(self) -> dict:
        return {
            "key": self.key, "title": self.title, "tagline": self.tagline, "command": self.command,
            "roster_domain": self.roster_domain, "evidence_domain": self.evidence_domain,
            "default_mode": self.default_mode, "default_rounds": self.default_rounds,
            "research_default": self.research_default, "privacy_note": self.privacy_note,
            "roles": [r.name for r in self.domain.roles], "verdict_sections": list(self.domain.verdict_sections),
            "fields": [f.json() for f in self.fields], "tags": list(self.tags),
        }


# ---------------------------------------------------------------------------
# 1. Evaluate a new idea: mobile app, web app, Web3 and more
# ---------------------------------------------------------------------------

IDEA = Template(
    key="idea",
    title="Evaluate a new idea",
    tagline="Mobile app, web app, Web3 or AI product. Demand, competition, economics, build or kill.",
    command="idea",
    roster_domain="product",
    evidence_domain="product",
    domain=Domain(
        key="idea",
        title="New idea evaluation",
        focus="Decide whether this idea deserves to be built, with evidence of demand, competition, "
              "platform realities, distribution and unit economics.",
        guardrail="",
        roles=(
            Role("Market researcher", "Estimate demand with evidence: search interest, communities, spending, comparable products."),
            Role("Target user", "Speak as the intended user. Describe the pain, the current workaround and what would make you switch or pay."),
            Role("Competitor analyst", "Map direct and indirect alternatives, their pricing and moats, and the real gap if there is one."),
            Role("Platform specialist", "Judge the platform realities: app store rules and fees and retention for mobile, SEO and SaaS churn for web, token design, regulation and smart contract security for Web3, model cost and reliability for AI."),
            Role("Failure analyst", "Assume it failed within a year. Give the three most likely reasons and the earliest signal of each."),
            Role("Distribution strategist", "Find the cheapest credible channels to the first 1,000 users and a rough acquisition cost."),
            Role("Monetization analyst", "Test pricing, willingness to pay, margins and retention. Show the unit economics arithmetic."),
        ),
        verdict_sections=(
            "Verdict: build, pivot or drop, with a score from 0 to 10 and the single main reason",
            "The idea in one sentence",
            "Evidence of demand",
            "Competition and the real gap",
            "Platform specific risks",
            "Distribution and unit economics",
            "Kill criteria: what result in the next month would mean stop",
            "Two week validation plan",
            "Confidence (low, medium or high) and why",
        ),
    ),
    fields=(
        Field("kind", "Type", "select", True, ("Mobile app", "Web app / SaaS", "Web3 / crypto", "AI product", "Marketplace", "Other")),
        Field("idea", "The idea", "textarea", True, placeholder="What it does, for whom, and why now"),
        Field("audience", "Target users", placeholder="Small business owners in Israel"),
        Field("market", "Market or country", placeholder="Israel, US, global"),
        Field("model", "How it makes money", placeholder="Subscription 9 USD a month, fee per transaction, token..."),
        Field("stage", "Stage", "select", False, ("Just an idea", "Prototype", "Launched, no revenue", "Has revenue")),
        Field("resources", "Budget and team", placeholder="Solo founder, 3 months, 5K USD"),
    ),
    intro="Evaluate this {kind} idea: {idea}",
    checks=(
        "Who exactly has this problem and how they solve it today",
        "Named competitors or substitutes, with pricing where known",
        "The riskiest assumption and the cheapest test for it",
    ),
    kind_checks={"kind": {
        "Mobile app": ("App Store and Google Play fees, review rules and discovery", "Realistic day 1, 7 and 30 retention for this category", "Paid acquisition cost per install versus lifetime value"),
        "Web app / SaaS": ("Monthly churn and payback period", "SEO and content as a channel versus paid ads", "Why a free tool or spreadsheet is not good enough"),
        "Web3 / crypto": ("Token necessity test: would this work better without a blockchain or a token", "Securities and consumer protection regulation in the target market", "Smart contract and custody security risks and audit cost", "Liquidity, speculation and what happens to users in a bear market"),
        "AI product": ("Model cost per user and margin at scale", "What stops a large AI lab or an incumbent from shipping this as a feature", "Accuracy and liability when the model is wrong"),
        "Marketplace": ("Chicken and egg: which side to seed first and how", "Take rate and disintermediation risk"),
    }},
    default_mode="debate",
    search="{idea} {kind}",
    tags=("product", "startup", "web3"),
)

# ---------------------------------------------------------------------------
# 2. Review a stock position
# ---------------------------------------------------------------------------

POSITION = Template(
    key="position",
    title="Review a stock position",
    tagline="You hold it. Does the thesis still hold, what is priced in, and how big is the risk to you.",
    command="position",
    roster_domain="stock",
    evidence_domain="stock",
    domain=Domain(
        key="position",
        title="Stock position review",
        focus="Review an existing position: whether the original thesis still holds, valuation now, "
              "position specific risk, and the conditions under which adding, holding, trimming or exiting would make sense.",
        guardrail=MONEY_GUARDRAIL + " Never tell the user what to do with the position. For each option (add, hold, trim, exit) "
                  "state the conditions under which it would make sense. Remember that the purchase price does not change "
                  "the forward return of the stock; it matters only for taxes and for the user's psychology.",
        roles=(
            Role("Thesis auditor", "Restate why the user bought and test whether each part of that reason still holds today."),
            Role("Bull case advocate", "Build the strongest honest case for the stock from here, not from the purchase price."),
            Role("Bear case advocate", "Build the strongest honest case against it from here. Find what the holder is not seeing."),
            Role("Valuation analyst", "Work with multiples, growth, margins and cash flow. Show what is priced in, with arithmetic."),
            Role("Position risk analyst", "Cover concentration in the portfolio, drawdown math in money terms, correlation and tax effects of selling."),
            Role("Behavior coach", "Spot anchoring on the cost basis, sunk cost and fear of missing out in the user's own words."),
        ),
        verdict_sections=(
            "Thesis check: does the original reason still hold",
            "Bull case from here",
            "Bear case from here",
            "Valuation and what is priced in",
            "Position risk: concentration, drawdown in money terms, tax notes",
            "Options and their conditions: when adding, holding, trimming or exiting would each make sense",
            "Signals and levels to watch",
            "Confidence (low, medium or high) and why",
        ),
    ),
    fields=(
        Field("ticker", "Ticker", "ticker", True, placeholder="NVDA, TEVA.TA", help="Tel Aviv tickers end with .TA"),
        Field("shares", "Position size", placeholder="120 shares, or 40K USD"),
        Field("avg_cost", "Average cost", "number", placeholder="452.30"),
        Field("weight", "Share of my portfolio (percent)", "number", placeholder="18"),
        Field("horizon", "Horizon", "select", False, ("Under 1 year", "1 to 3 years", "3 to 10 years", "10 years or more"), default="3 to 10 years"),
        Field("why", "Why I bought it", "textarea", placeholder="AI data center growth, CUDA moat..."),
        Field("worry", "What worries me now", "textarea", placeholder="Valuation, customers building their own chips..."),
        Field("risk", "My risk tolerance", "select", False, ("Low", "Medium", "High"), default="Medium"),
    ),
    intro="Review my position in {ticker}",
    checks=(
        "Whether the reason I bought still holds, point by point",
        "What the current price implies about future growth",
        "The risk to me given my position size and horizon",
        "The conditions for each option: add, hold, trim, exit (no recommendation)",
    ),
    default_mode="debate",
    ticker_field="ticker",
    search="{ticker} stock",
    tags=("stocks", "portfolio"),
)

# ---------------------------------------------------------------------------
# 3. My financial situation
# ---------------------------------------------------------------------------

PERSONAL = Template(
    key="personal",
    title="My financial situation",
    tagline="Your income, debts, savings and goals. Priorities, options and tradeoffs, and what to ask a licensed adviser.",
    command="finance",
    roster_domain="longterm",
    evidence_domain="longterm",
    domain=Domain(
        key="personal",
        title="Personal finance review",
        focus="Look at one person's whole financial picture and lay out priorities, options and tradeoffs for "
              "their goals, using the details they gave and the rules of their country.",
        guardrail="This is general financial education based on the details the user gave, not personalized advice from "
                  "a licensed adviser. Give priorities, options and tradeoffs. Name products only as categories (for "
                  "example a broad index fund, a pension track, a fixed rate mortgage), never specific funds, securities or "
                  "providers to buy. Do not issue buy, sell or hold orders. Say clearly what a licensed adviser (in Israel "
                  "a licensed investment adviser or pension adviser) should confirm. Do the arithmetic with the user's numbers "
                  "and state every assumption.",
        roles=(
            Role("Cash flow analyst", "Work out monthly surplus, savings rate and emergency fund coverage in months, with the user's numbers."),
            Role("Debt strategist", "Order the debts by cost and risk and compare paying down versus investing, with the arithmetic."),
            Role("Retirement and pension specialist", "Use the rules of the user's country (in Israel pension funds, keren hishtalmut, kupat gemel) and check whether the user is on track."),
            Role("Investment allocation analyst", "Discuss allocation by goal and horizon in categories, costs and fees, and diversification."),
            Role("Risk and insurance analyst", "Find the gaps: emergency fund, life and disability cover, single points of failure."),
            Role("Behavior coach", "Find the plan this person will actually follow, and the habits or biases most likely to derail it."),
        ),
        verdict_sections=(
            "Where you stand: a snapshot with the key numbers",
            "Priority order: what to handle first, second and third, and why",
            "Options and tradeoffs for each goal",
            "Risks and gaps",
            "Questions to bring to a licensed adviser",
            "Assumptions the council made",
            "Confidence (low, medium or high) and why",
        ),
    ),
    fields=(
        Field("country", "Country", "select", True, ("Israel", "United States", "United Kingdom", "European Union", "Other"), default="Israel"),
        Field("age", "Age", "number", placeholder="34"),
        Field("income", "Monthly net income", placeholder="18,000 ILS"),
        Field("expenses", "Monthly expenses", placeholder="13,500 ILS"),
        Field("cash", "Cash and emergency savings", placeholder="40,000 ILS"),
        Field("debts", "Debts (type, amount, interest)", "textarea", placeholder="Car loan 45,000 at 7 percent; mortgage 900,000 mixed tracks"),
        Field("assets", "Pension, investments and other assets", "textarea", placeholder="Pension 210K, keren hishtalmut 85K, ETFs 30K"),
        Field("dependents", "Dependents", placeholder="Married, 2 kids"),
        Field("goals", "Goals and timelines", "textarea", True, placeholder="Apartment down payment in 4 years; retire at 60"),
        Field("risk", "Risk tolerance", "select", False, ("Low", "Medium", "High"), default="Medium"),
        Field("question", "My specific question", "textarea", placeholder="Should I pay off the car loan or invest the surplus?"),
    ),
    intro="Review my financial situation and help me plan for my goals",
    checks=(
        "Monthly surplus and emergency fund in months, from my numbers",
        "Whether to pay down each debt or invest, with the arithmetic",
        "Whether my pension and long term savings are on track for my age and goals",
        "Country specific accounts, tax benefits and rules that matter here",
    ),
    default_mode="debate",
    default_rounds=2,
    research_default=False,
    search="personal finance {country} emergency fund debt payoff pension savings priorities",
    privacy_note="Your details go to the model providers in your roster and stay in runs/ on this machine. "
                 "Web search is off by default and, when on, searches only a generic query without your numbers. "
                 "Do not enter ID numbers, account numbers or passwords.",
    tags=("personal finance", "planning"),
)

# ---------------------------------------------------------------------------
# 4. Fact check a viral claim (viral: the most shared kind of question)
# ---------------------------------------------------------------------------

VIRAL = Template(
    key="viral",
    title="Fact check a viral claim",
    tagline="A post, a video or a forwarded message. Where it came from, what is true, what is missing.",
    command="viral",
    roster_domain="general",
    evidence_domain="general",
    domain=Domain(
        key="viral",
        title="Viral claim fact check",
        focus="Check a claim that is spreading online: trace its origin, test it against evidence, and explain what is "
              "true, what is missing and what is wrong.",
        guardrail="",
        roles=(
            Role("Source tracer", "Find where the claim originated and how it changed as it spread. Name the original source if possible."),
            Role("Evidence analyst", "Test the core factual claim against the best available evidence and cite it."),
            Role("Skeptic", "Look for manipulation: cropped quotes, old footage, fake screenshots, misread studies."),
            Role("Context finder", "Find the missing context that changes the meaning, and the cherry picked parts."),
            Role("Statistician", "Check the numbers, base rates, units and whether correlation is sold as causation."),
            Role("Steelman", "Make the strongest honest case that the claim is right, then say if it survives."),
        ),
        verdict_sections=(
            "Verdict: true, mostly true, missing context, misleading, false or unverifiable, with one line why",
            "What is actually true",
            "Where the claim came from",
            "What is missing or distorted",
            "Strongest evidence each way",
            "Confidence (low, medium or high) and why",
        ),
    ),
    fields=(
        Field("claim", "The claim", "textarea", True, placeholder="Paste the claim, the caption or the forwarded message"),
        Field("where", "Where I saw it", "select", False, ("TikTok", "Instagram", "X / Twitter", "WhatsApp", "Facebook", "YouTube", "News site", "Other")),
        Field("link", "Link", "url", placeholder="https://..."),
        Field("context", "Why it matters to me", placeholder="My parents forwarded it, should I worry?"),
    ),
    intro="Fact check this claim that is spreading online: {claim}",
    checks=(
        "The original source and date",
        "Whether any image, video or quote is old, edited or out of context",
        "What reliable sources say",
    ),
    default_mode="debate",
    news=True,
    search="{claim}",
    url_field="link",
    tags=("fact check", "news"),
)

# ---------------------------------------------------------------------------
# 5. Will AI replace my job (one of the most asked questions of the year)
# ---------------------------------------------------------------------------

AIJOB = Template(
    key="aijob",
    title="Will AI replace my job?",
    tagline="Task by task exposure, a realistic timeline, and the moves that make you harder to replace.",
    command="aijob",
    roster_domain="general",
    evidence_domain="general",
    domain=Domain(
        key="aijob",
        title="AI and my job",
        focus="Assess how exposed one specific job is to AI, task by task, on a realistic timeline, and what this "
              "person can do in the next 90 days.",
        guardrail="",
        roles=(
            Role("Task automation analyst", "Break the job into tasks and rate each one for what current AI can already do, with examples of real tools."),
            Role("Labor market economist", "Use research on AI exposure, adoption speed and how past automation changed similar jobs."),
            Role("Industry insider", "Describe how companies in this industry are actually adopting AI today, not in demos."),
            Role("Hype skeptic", "Separate demos from deployment. Point out where reliability, liability and regulation slow things down."),
            Role("Optimist", "Find where AI makes this person more valuable and which new tasks appear."),
            Role("Career strategist", "Turn the analysis into concrete moves, skills and positioning for the next 90 days and the next 3 years."),
        ),
        verdict_sections=(
            "Exposure score from 0 to 10 with a task by task breakdown",
            "Tasks AI already does well and tasks it still does poorly",
            "Timeline: 1, 3 and 5 years",
            "What protects you",
            "Moves for the next 90 days",
            "Signals to watch",
            "Confidence (low, medium or high) and why",
        ),
    ),
    fields=(
        Field("job", "Job title", required=True, placeholder="Paralegal, frontend developer, accountant"),
        Field("tasks", "What I actually do most days", "textarea", placeholder="Draft contracts, review documents, client calls"),
        Field("industry", "Industry", placeholder="Law firm, fintech, public sector"),
        Field("country", "Country", placeholder="Israel"),
        Field("years", "Years of experience", "number", placeholder="6"),
        Field("skills", "Skills I have", placeholder="Excel, Hebrew and English writing, negotiation"),
        Field("worry", "What worries me", "textarea", placeholder="My company just bought an AI tool that does half my work"),
    ),
    intro="Will AI replace my job as a {job}?",
    checks=(
        "A task by task view of my job, not a generic answer",
        "Real tools that already do parts of it",
        "Concrete steps for the next 90 days",
    ),
    default_mode="debate",
    news=True,
    search="{job} jobs AI automation impact research",
    tags=("career", "ai"),
)

TEMPLATES: dict[str, Template] = {t.key: t for t in (IDEA, POSITION, PERSONAL, VIRAL, AIJOB)}
BY_COMMAND: dict[str, Template] = {t.command: t for t in TEMPLATES.values()}


def get(key: str) -> Template | None:
    k = (key or "").strip().lower()
    return TEMPLATES.get(k) or BY_COMMAND.get(k)


async def evidence_for(t: Template, inputs: dict, research: bool | None = None, depth: str = "") -> str:
    """The evidence pack for a template run. Searches use the template's own
    query (never raw personal details), plus its ticker and link fields."""
    from . import scrapers

    research = t.research_default if research is None else research
    return await scrapers.build_evidence(
        t.evidence_domain, t.search_query(inputs), t.tickers(inputs), t.urls(inputs), research=research, news=t.news,
        depth=depth,
    )


def worker_research(t: Template, research: bool) -> bool:
    """Swarm workers search with their own sub questions. A template that
    carries personal details never lets those reach a search engine."""
    return bool(research) and not t.privacy_note


async def run(t: Template, inputs: dict, mode: str = "", rounds: int = 0, workers: int = 6,
              research: bool | None = None, review: bool = True, cross_exam: bool = True,
              log=None, detail: str = "auto", depth: str = "") -> str:
    """Run a template end to end and return the transcript (MCP and CLI)."""
    from . import engine, scrapers

    missing = t.missing(inputs)
    if missing:
        raise ValueError("missing required fields: " + ", ".join(missing))
    mode = (mode or t.default_mode).lower()
    rounds = rounds or t.default_rounds
    research = t.research_default if research is None else research
    q = t.question(inputs)
    dk = "deep" if mode == "deep" else scrapers.depth_key(depth)
    if mode == "swarm":
        ev = await evidence_for(t, inputs, False, dk) if (t.tickers(inputs) or t.urls(inputs)) else ""
        return await engine.swarm(q, t.key, workers, ev, worker_research(t, research), review, True, log, detail, dk)
    ev = await evidence_for(t, inputs, research, dk)
    if mode == "deep":
        return await engine.deep(q, t.key, workers, rounds, ev, worker_research(t, research), review, cross_exam,
                                 log, detail, dk)
    if mode == "research":
        return ev or "No evidence gathered."
    return await engine.debate(q, t.key, rounds, ev, True, log, cross_exam, detail, dk,
                               followup=worker_research(t, research) and dk == "deep")
