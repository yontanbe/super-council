---
description: Council research on a stock (research support, not advice)
argument-hint: TICKER [extra question]
---
Research this stock with the council: $ARGUMENTS

1. Take the first word as the ticker (Tel Aviv tickers end with .TA). The rest is the question. If there is no extra question, ask about business quality, valuation and main risks.
2. Call council_debate with domain stock, the ticker in tickers, rounds 2 and cross_exam true.
3. If the output is the short view, read the full run with council_runs. Check figures against the stock snapshot and the SEC EDGAR block in the evidence, and flag any number that looks invented. Numbers under Numbers not found in the evidence pack are unverified.
4. Answer me in Hebrew: bull case, bear case, what is priced in, key risks, what to verify. Present this as research, not as a buy or sell call.
