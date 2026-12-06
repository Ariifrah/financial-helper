"""Turn the combined Wikipedia PDF into clean per-article .txt files for the RAG corpus.

Usage:  python scripts/prepare_corpus.py path/to/financial-helper-data.pdf
Requires `pdftotext` (poppler-utils).

The PDF contains three concatenated Wikipedia articles. We split on the
"Retrieved from ..." footer, drop the See-also / References tails, strip citation
markers like [12], and write one file per article to data/docs/.
"""
import re
import subprocess
import sys
from pathlib import Path

ARTICLES = {
    "Personal_finance": ("personal_finance.txt", "Accounting software"),
    "Investment_strategy": ("investment_strategy.txt", "See also"),
    "Investment": ("investment.txt", "Capital accumulation"),
}
OUT = Path(__file__).resolve().parent.parent / "data" / "docs"


def main(pdf: str) -> None:
    raw = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True, check=True).stdout
    lines = raw.splitlines()
    articles, cur = [], []
    for line in lines:
        m = re.match(r"Retrieved from \"https://en\.wikipedia\.org/w/index\.php\?title=([^&]+)&", line)
        if m:
            articles.append((m.group(1), cur))
            cur = []
        else:
            cur.append(line)
    OUT.mkdir(parents=True, exist_ok=True)
    for title, body in articles:
        if title not in ARTICLES:
            continue
        fname, end_marker = ARTICLES[title]
        for i, line in enumerate(body):
            if line.strip() == end_marker:
                body = body[:i]
                break
        text = "\n".join(body)
        text = re.sub(r"\[\d+\]|\[no source\]", "", text)
        text = text.replace("\f", "\n")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        (OUT / fname).write_text(text + "\n", encoding="utf-8")
        print(f"{fname}: {len(text.split())} words")


if __name__ == "__main__":
    main(sys.argv[1])
