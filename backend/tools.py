"""
FireReach – Tool Definitions
Three tools that form the agentic reasoning chain:
  1. tool_signal_harvester  – scrape Google News for company signals
  2. tool_research_analyst  – LLM-powered account brief
  3. tool_outreach_automated_sender – LLM-generated email + send/simulate
"""

import os
import re
import requests
from bs4 import BeautifulSoup
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

_client = None


def _get_client() -> Groq:
    """Lazily initialize the Groq client."""
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY", "")
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY not set. Create a .env file with your key "
                "(get one free at https://console.groq.com)."
            )
        _client = Groq(api_key=api_key)
    return _client

SIGNAL_KEYWORDS = {
    "funding": ["funding", "raised", "investment", "series", "capital", "valuation", "investor"],
    "hiring": ["hiring", "hire", "recrui", "engineer", "talent", "team", "workforce", "job"],
    "product_launch": ["launch", "release", "product", "feature", "platform", "update", "rollout"],
    "partnership": ["partner", "collaborat", "alliance", "deal", "agreement", "integrat"],
    "growth": ["growth", "expan", "scale", "revenue", "acquisition", "market", "ipo"],
}


def _classify_signal(headline: str) -> list[str]:
    """Classify a headline into zero or more signal categories."""
    headline_lower = headline.lower()
    matched = []
    for category, keywords in SIGNAL_KEYWORDS.items():
        if any(kw in headline_lower for kw in keywords):
            matched.append(category)
    return matched


def tool_signal_harvester(company_name: str) -> dict:
    """
    Tool 1: Fetch deterministic company signals from Google News.
    Scrapes headlines and categorises them into signal types.
    """
    url = f"https://news.google.com/search?q={requests.utils.quote(company_name)}&hl=en"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    headlines: list[str] = []
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Google News renders article titles inside <a> tags within article elements
        for article in soup.select("article"):
            link = article.find("a")
            if link and link.get_text(strip=True):
                text = link.get_text(strip=True)
                if len(text) > 15:  # skip tiny navigation links
                    headlines.append(text)

        # Fallback: look for any heading-like elements
        if not headlines:
            for tag in soup.find_all(["h3", "h4"]):
                text = tag.get_text(strip=True)
                if len(text) > 15:
                    headlines.append(text)

    except Exception as e:
        # If scraping fails, return a minimal response
        headlines = []

    # De-duplicate while preserving order
    seen = set()
    unique_headlines = []
    for h in headlines:
        if h not in seen:
            seen.add(h)
            unique_headlines.append(h)
    headlines = unique_headlines[:15]  # cap at 15

    # Classify signals
    signal_set: set[str] = set()
    for h in headlines:
        signal_set.update(_classify_signal(h))

    # Build human-readable signal list
    signal_labels = {
        "funding": "Funding / investment activity",
        "hiring": "Hiring & talent expansion",
        "product_launch": "Product or feature launches",
        "partnership": "Partnerships & integrations",
        "growth": "Company growth & expansion",
    }
    signals = [signal_labels[s] for s in signal_set]

    # If no headlines were found, provide a deterministic fallback
    if not headlines:
        headlines = [
            f"{company_name} continues to expand operations",
            f"{company_name} invests in new technology initiatives",
        ]
        signals = ["Company growth & expansion", "Product or feature launches"]

    summary = (
        f"{company_name} shows activity in: {', '.join(signals)}."
        if signals
        else f"Limited recent news found for {company_name}."
    )

    return {
        "company": company_name,
        "signals": signals,
        "headlines": headlines,
        "summary": summary,
    }


def tool_research_analyst(signals: dict, user_icp: str) -> str:
    """
    Tool 2: Generate a concise account brief using LLM.
    Links harvested signals to the user's ICP.
    """
    prompt = f"""You are a senior sales research analyst.

Given the following company signals and the user's Ideal Customer Profile (ICP),
write exactly 2 concise paragraphs:

Paragraph 1 – Summarise what the signals suggest about the company's current state and growth trajectory.
Paragraph 2 – Explain why this company is a strong fit for the ICP's offering.

Company: {signals['company']}
Headlines: {'; '.join(signals['headlines'][:8])}
Detected signals: {', '.join(signals['signals'])}
Signal summary: {signals['summary']}

ICP: {user_icp}

Write in a professional, analytical tone. Reference specific signals. Do NOT fabricate data."""

    response = _get_client().chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.6,
        max_tokens=500,
    )
    return response.choices[0].message.content.strip()


def tool_outreach_automated_sender(account_brief: str, recipient_email: str, company_name: str) -> dict:
    """
    Tool 3: Generate a personalized outreach email and send/simulate.
    """
    prompt = f"""You are an expert sales copywriter for FireReach.

Write a short, personalized outreach email (max 150 words) based on the account brief below.

EMAIL STYLE REQUIREMENTS — you MUST follow all of these:
1. Mention at least one specific company signal from the brief
2. Explain why that signal matters (e.g. what challenge or opportunity it creates)
3. Connect the signal to the ICP offering — why the recipient would benefit
4. Sound conversational, human, and personalized — NOT salesy or templated
5. End with a soft call-to-action (e.g. "Would love to connect…")
6. Sign off as "Best regards,\\nFireReach"

EXAMPLE TONE (do NOT copy verbatim, use as style reference):
"Hi, I noticed your company has recently been expanding and showing growth signals such as increased engineering hiring and product expansion. Companies scaling infrastructure at this stage often face increasing cybersecurity challenges…"

Account Brief:
{account_brief}

Write only the email body, nothing else."""

    response = _get_client().chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=400,
    )
    email_body = (
        response.choices[0].message.content.strip()
        if response.choices
        else "Hi, I noticed your company has been growing recently. Would love to connect."
    )

    # Attempt to send (or simulate)
    from backend.email_service import send_email

    send_result = send_email(
        recipient=recipient_email,
        subject=f"Quick note for the team at {company_name}",
        body=email_body,
    )

    return {
        "status": send_result["status"],
        "recipient": recipient_email,
        "subject": f"Quick note for the team at {company_name}",
        "email_body": email_body,
        "message_preview": email_body[:200],
        "send_detail": send_result.get("detail", ""),
    }
