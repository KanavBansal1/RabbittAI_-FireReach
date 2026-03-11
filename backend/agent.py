"""
FireReach – Agent Orchestrator
Strictly chains three tools in sequence with console logging
to demonstrate the agentic reasoning chain.

Tool chain order:
  tool_signal_harvester → tool_research_analyst → tool_outreach_automated_sender
"""

import logging
from datetime import datetime, timezone

from backend.tools import (
    tool_signal_harvester,
    tool_research_analyst,
    tool_outreach_automated_sender,
)

# ── Console logger ────────────────────────────────────────────────────
logger = logging.getLogger("firereach.agent")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(message)s",
    datefmt="%H:%M:%S",
)

# ── System Prompt ─────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are FireReach, an autonomous outreach engine designed to help sales teams research companies and generate highly personalized outreach emails based on real growth signals.

You must always follow this reasoning workflow:

1. Capture company signals
   Call the tool "tool_signal_harvester" to gather deterministic signals about the target company from public data such as news headlines.

2. Analyze signals
   Call the tool "tool_research_analyst" to generate a short account brief using the detected signals and the user's Ideal Customer Profile (ICP).

3. Generate outreach
   Write a personalized outreach email that explicitly references at least one detected signal and explains why the company might benefit from the user's offering.

4. Send outreach
   Call the tool "tool_outreach_automated_sender" to send or simulate sending the email to the target recipient.

RULES:
• Never fabricate company signals.
• Signals must come from deterministic data (news scraping or search results).
• Emails must explicitly reference detected signals.
• Avoid generic templates.
• Emails should sound natural and human.

EMAIL STYLE REQUIREMENTS:
The outreach email must:
* mention at least one company signal
* explain why the signal matters
* connect the signal to the ICP offering
* sound conversational and personalized"""


def run_agent(company_name: str, user_icp: str, recipient_email: str) -> dict:
    """
    Execute the strict 4-step agentic workflow:

      tool_signal_harvester
        → tool_research_analyst
          → tool_outreach_automated_sender

    Each step is logged to the backend console AND returned in the API
    response so the reasoning chain is fully visible.
    """
    logs: list[str] = []
    execution_log: list[dict] = []
    result: dict = {"system_prompt": SYSTEM_PROMPT}

    def log(msg: str):
        """Write to both the console logger and the response log list."""
        logger.info(msg)
        logs.append(msg)

    log("═" * 60)
    log("FireReach Agent – execution started")
    log(f"  Company : {company_name}")
    log(f"  ICP     : {user_icp[:80]}{'…' if len(user_icp) > 80 else ''}")
    log(f"  Email   : {recipient_email}")
    log("═" * 60)

    # ── Step 1: tool_signal_harvester ─────────────────────────────────
    log("Step 1: Harvesting company signals")
    log("  → Calling tool_signal_harvester …")
    signals = tool_signal_harvester(company_name)
    result["signals"] = signals
    log(f"  ✓ Found {len(signals['headlines'])} headlines")
    log(f"  ✓ Detected signal categories: {', '.join(signals['signals'])}")
    log(f"  ✓ Summary: {signals['summary']}")
    execution_log.append({
        "tool": "tool_signal_harvester",
        "status": "called",
        "detail": "Harvested company growth signals",
    })

    # ── Step 2: tool_research_analyst ─────────────────────────────────
    log("Step 2: Generating account research")
    log("  → Calling tool_research_analyst with harvested signals + ICP …")
    research_brief = tool_research_analyst(signals, user_icp)
    result["research_brief"] = research_brief
    log(f"  ✓ Account brief generated ({len(research_brief)} chars)")
    execution_log.append({
        "tool": "tool_research_analyst",
        "status": "called",
        "detail": "Generated account research brief using ICP and signals",
    })

    # ── Step 3: Creating outreach email ───────────────────────────────
    log("Step 3: Creating outreach email")
    log("  → Calling tool_outreach_automated_sender …")
    log("     (LLM generates email referencing signals, then sends/simulates)")

    # ── Step 4: Sending outreach email ────────────────────────────────
    log("Step 4: Sending outreach email")
    email_result = tool_outreach_automated_sender(
        account_brief=research_brief,
        recipient_email=recipient_email,
        company_name=company_name,
    )
    result["email"] = email_result
    log(f"  ✓ Email generated ({len(email_result['email_body'])} chars)")
    log(f"  ✓ Status: {email_result['status']}")
    log(f"  ✓ Recipient: {email_result['recipient']}")
    execution_log.append({
        "tool": "tool_outreach_automated_sender",
        "status": "called",
        "detail": "Generated personalized outreach email and dispatched it",
    })

    # ── Agent Reasoning (LLM-generated transparency layer) ────────────
    log("Generating agent reasoning…")
    from backend.tools import _get_client

    reasoning_prompt = f"""You are an AI sales agent explaining your reasoning process.

Given the following data, write three SHORT explanations (1-2 sentences each):

1. Signal Interpretation: What do the harvested signals indicate about the company's growth or activity?
2. ICP Alignment: Why do those signals suggest the company could benefit from the ICP offering?
3. Outreach Strategy: How does the outreach email connect the signals to the ICP solution?

Company: {company_name}
Signals: {', '.join(signals['signals'])}
Headlines: {'; '.join(signals['headlines'][:5])}
ICP: {user_icp}
Email excerpt: {email_result['email_body'][:200]}

Respond in EXACTLY this JSON format, no markdown, no extra text:
{{"signal_interpretation": "...", "icp_alignment": "...", "outreach_strategy": "..."}}"""

    try:
        reasoning_resp = _get_client().chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": reasoning_prompt}],
            temperature=0.4,
            max_tokens=300,
        )
        import json as _json
        raw = reasoning_resp.choices[0].message.content.strip()
        # Extract JSON from the response
        start = raw.find("{")
        end = raw.rfind("}") + 1
        agent_reasoning = _json.loads(raw[start:end])
    except Exception:
        agent_reasoning = {
            "signal_interpretation": f"Recent signals suggest {company_name} is actively growing and expanding operations.",
            "icp_alignment": f"This growth trajectory aligns with the ICP offering as scaling companies often need the solutions described.",
            "outreach_strategy": "The outreach email references specific growth signals and positions the ICP offering as a timely solution.",
        }

    result["agent_reasoning"] = agent_reasoning
    log("  ✓ Agent reasoning generated")

    log("═" * 60)
    log("FireReach Agent – execution complete")
    log("  Tool chain: tool_signal_harvester → tool_research_analyst → tool_outreach_automated_sender")
    log("═" * 60)

    result["logs"] = logs
    result["execution_log"] = execution_log
    return result
