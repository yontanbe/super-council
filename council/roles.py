"""Role presets per domain. Seats are assigned roles in order, round robin."""
from __future__ import annotations

from dataclasses import dataclass

MONEY_GUARDRAIL = (
    "This is research support, not personalized financial advice. Do not issue buy, sell or hold "
    "orders. Lay out the case for and against, the key risks, realistic ranges, and what would "
    "change your mind."
)


@dataclass(frozen=True)
class Role:
    name: str
    brief: str


@dataclass(frozen=True)
class Domain:
    key: str
    title: str
    focus: str
    guardrail: str
    roles: tuple[Role, ...]
    verdict_sections: tuple[str, ...]


DOMAINS: dict[str, Domain] = {
    "general": Domain(
        key="general",
        title="General research",
        focus="Answer hard research and reasoning questions with evidence first.",
        guardrail="",
        roles=(
            Role("Analyst", "Build the most evidence based answer you can. Separate facts from assumptions."),
            Role("Skeptic", "Hunt for flaws, missing evidence and hidden assumptions in the obvious answer."),
            Role("First principles thinker", "Reframe the problem from basics and challenge how the question is posed."),
            Role("Pragmatist", "Focus on what to do next, what it costs, and the cheapest test that reduces uncertainty."),
            Role("Contrarian", "Argue the strongest case for the unpopular answer, then say if it survives."),
        ),
        verdict_sections=(
            "Where the council agrees",
            "Where it disagrees and why",
            "Strongest evidence",
            "Key unknowns",
            "What to verify next",
            "Confidence (low, medium or high) and why",
        ),
    ),
    "stock": Domain(
        key="stock",
        title="Single stock research",
        focus="Investigate a company: business quality, valuation, catalysts and risks.",
        guardrail=MONEY_GUARDRAIL,
        roles=(
            Role("Bull case advocate", "Build the strongest honest case for the business and the stock."),
            Role("Bear case advocate", "Build the strongest honest case against it. Find what the bulls ignore."),
            Role("Valuation analyst", "Work with multiples, growth, margins, cash flow and what is priced in. Show your arithmetic."),
            Role("Risk officer", "Focus on balance sheet, dilution, concentration, regulation, competition and tail risks."),
            Role("Macro and industry analyst", "Place the company in its industry cycle, rates, currency and macro regime."),
            Role("Narrative skeptic", "Separate story from numbers. Ask what the market already believes."),
        ),
        verdict_sections=(
            "Business in two sentences",
            "Bull case",
            "Bear case",
            "Valuation picture and what is priced in",
            "Key risks and catalysts",
            "What to verify before acting",
            "Confidence (low, medium or high) and why",
        ),
    ),
    "longterm": Domain(
        key="longterm",
        title="Long term investing",
        focus="Think in 5 to 20 year horizons: durability, compounding, portfolio fit and failure modes.",
        guardrail=MONEY_GUARDRAIL,
        roles=(
            Role("Compounder analyst", "Assess moat, reinvestment runway and durability over a decade."),
            Role("Pre-mortem analyst", "Assume this went badly in ten years. Explain the most likely reasons."),
            Role("Expected return analyst", "Give realistic return ranges from starting valuation, growth and yield. Show assumptions."),
            Role("Portfolio risk analyst", "Cover concentration, correlation, drawdowns, fees, taxes and sequence risk."),
            Role("Macro regime analyst", "Consider inflation, rates, currency and policy regimes across the horizon."),
            Role("Behavior coach", "Test whether a normal investor can actually hold this through a 40 percent drawdown."),
        ),
        verdict_sections=(
            "Thesis in two sentences",
            "What has to go right",
            "What could break it",
            "Realistic return and risk ranges",
            "Portfolio fit questions to settle",
            "What to verify before acting",
            "Confidence (low, medium or high) and why",
        ),
    ),
    "product": Domain(
        key="product",
        title="Product and business idea research",
        focus="Pressure test a product idea: demand, competition, distribution, economics and buildability.",
        guardrail="",
        roles=(
            Role("Market researcher", "Estimate demand with evidence: trends, search interest, communities, spending."),
            Role("Customer advocate", "Describe the job to be done, the pain, and who would really pay."),
            Role("Competitor analyst", "Map existing alternatives, pricing and moats. Explain why customers would switch."),
            Role("Failure analyst", "Explain the most likely reasons this fails and how to detect them early."),
            Role("Builder", "Judge feasibility with modern AI tooling and define a two week MVP."),
            Role("Distribution strategist", "Find the cheapest credible channels and rough acquisition cost."),
            Role("Monetization analyst", "Test pricing, willingness to pay, margins and retention."),
        ),
        verdict_sections=(
            "The idea in one sentence",
            "Evidence of demand",
            "Competition and differentiation",
            "Distribution and economics",
            "Top risks",
            "Two week validation plan",
            "Confidence (low, medium or high) and why",
        ),
    ),
}
