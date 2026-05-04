# How to Run a Blameless Post-Mortem That Actually Changes Something

**Channel:** Company Blog | **Tone:** Educational, professional | **Word count:** ~900

---

Post-mortems are one of the most valuable and most poorly executed rituals in software engineering. Done well, they build psychological safety and prevent incident recurrence. Done poorly, they become blame sessions that teach people to hide problems until they explode.

Here's a framework that works, grounded in how high-reliability organizations like aviation and nuclear power approach failure analysis.

## The Fundamental Principle: Systems, Not People

Every blameless post-mortem starts from one assumption: **a reasonable person made a reasonable decision given the information and tools they had at the time.** If the outcome was bad, it means the system — the monitoring, the process, the tooling, the incentives — created conditions for failure.

This isn't about being soft on mistakes. It's about identifying the correct intervention point. Blaming an engineer changes one variable (that engineer's behavior, temporarily). Fixing the system changes behavior for everyone, permanently.

## The Five-Section Format

### 1. Timeline (10 minutes)
Construct a factual, timestamped sequence of events from first signal to resolution. No judgments, no "should haves" — only what happened and when. Use your incident management tool, commit history, and Slack logs.

### 2. Root Cause Analysis (15 minutes)
Apply the "Five Whys" method, but stop at **systemic causes**, not human ones. If your fifth "why" is "because the engineer didn't check X", you haven't gone far enough. Ask: why was it possible for the engineer to not check X without being alerted?

### 3. Impact Quantification (5 minutes)
Be specific: affected users, revenue impact (estimated), engineering hours spent on response. Vague impact assessments lead to vague prioritization of follow-up actions.

### 4. Contributing Factors (10 minutes)
List every factor that made the incident worse or harder to detect. Common categories:
- Monitoring gaps (the alert didn't fire)
- Deployment process gaps (no canary, no rollback plan)
- Documentation gaps (no runbook for this failure mode)
- Communication gaps (wrong people notified, unclear escalation path)

### 5. Action Items (15 minutes)
Each action item must have:
- A specific owner (a person, not a team)
- A due date (within 2 weeks for critical items)
- A measurable definition of done

"Improve monitoring" is not an action item. "Add alert for database connection pool exhaustion with threshold >80%, owned by @alex, due by Friday" is.

## The Most Common Failure Mode

Post-mortems produce a list of 8–12 action items and then nothing happens. The fix is brutal prioritization: **choose 1–2 items with the highest impact-to-effort ratio and track them to completion before writing the next post-mortem.**

In Nexora's analysis of engineering teams that run regular post-mortems, teams that complete >70% of their action items within 30 days have 40% fewer repeat incidents than teams that complete <30%.

## What to Do With the Document

Share the post-mortem with the whole engineering organization, not just the team involved. High-reliability organizations treat incident knowledge as a shared asset. The team that deploys on Fridays should know about the Friday deploy incident in team B.

Index post-mortems by failure category (database, deployment, third-party API, auth) so future responders can search for precedent. A post-mortem library is one of the highest-leverage forms of institutional knowledge in an engineering organization.

---

*Nexora automatically imports incident timelines from PagerDuty and generates draft post-mortem timelines, so your team can focus on analysis instead of reconstruction.*
