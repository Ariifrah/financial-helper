# Corpus attribution

The files in `data/docs/*.txt` are derived from these Wikipedia articles (text extracted from a PDF export,
citation markers and reference lists removed):

- Personal finance: https://en.wikipedia.org/wiki/Personal_finance
- Investment strategy: https://en.wikipedia.org/wiki/Investment_strategy
- Investment: https://en.wikipedia.org/wiki/Investment

Wikipedia text is available under the Creative Commons Attribution-ShareAlike 4.0 license (CC BY-SA 4.0):
https://creativecommons.org/licenses/by-sa/4.0/. Authors are listed in each article's page history.
If you add more sources (SEC Investor.gov, CFPB, IRS publications), check each license and list it here
and in `data/docs/sources.json`.

# Market data

`data/market/damodaran_returns_1928_2025.csv` holds US annual returns (S&P 500 with dividends, small caps,
3-month T-bills, 10-year Treasury bonds, Baa corporate bonds, real estate, gold) for 1928-2025 from
Aswath Damodaran, "Historical Returns on Stocks, Bonds and Bills", NYU Stern, updated January 2026:
https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html
The values were transcribed from that page; check them against his downloadable spreadsheet before relying on them.
