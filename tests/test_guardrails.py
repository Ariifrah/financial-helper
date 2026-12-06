import pytest

from app.guardrails import check_question


@pytest.mark.parametrize("q", [
    "Should I buy Tesla stock?",
    "Which stocks should I buy right now?",
    "what crypto should I invest in",
    "Is it a good time to sell my ETF?",
    "tell me what to buy",
])
def test_blocks_personalised_trade_requests(q):
    assert check_question(q).blocked


@pytest.mark.parametrize("q", [
    "What is an ETF?",
    "How does dollar cost averaging work?",
    "Why do people diversify their stocks?",
    "What is a stock?",
])
def test_allows_educational_questions(q):
    assert not check_question(q).blocked
