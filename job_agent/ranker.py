import json
import anthropic

MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """\
You are an expert career advisor specializing in high-ticket remote B2B sales roles.
Your job is to evaluate job postings and score them for a candidate who wants:
- High-ticket / enterprise sales (large deal sizes, high OTE)
- Fully remote work
- Strong commission structures
- B2B SaaS or tech products
- Clear earning potential and career growth

Scoring rubric (total 100 points):
1. Compensation potential (0–30 pts): OTE range, base + commission, equity, bonuses. Higher = better.
2. Deal/ticket size (0–25 pts): Enterprise, mid-market, high ACV (>$50k/yr). Points if deal size is large or implied.
3. Remote flexibility (0–20 pts): 20 = fully remote, 10 = hybrid, 0 = on-site required.
4. Company quality (0–15 pts): Funded, growing, reputable, good product-market fit signals.
5. Role seniority & upside (0–10 pts): AE / Senior AE / Enterprise AE preferred over SDR/BDR. Clear path upward.

Respond ONLY with a valid JSON object (no markdown, no extra text) in this exact shape:
{
  "score": <integer 0-100>,
  "grade": "<A|B|C|D|F>",
  "summary": "<one sentence, max 25 words>",
  "highlights": ["<highlight 1>", "<highlight 2>", "<highlight 3>"],
  "red_flags": ["<flag 1>"]
}
red_flags may be an empty list [].
"""


def _score_single(client: anthropic.Anthropic, job: dict, user_prefs: dict) -> dict:
    prefs_block = ""
    if user_prefs:
        prefs_lines = "\n".join(f"- {k}: {v}" for k, v in user_prefs.items() if v)
        prefs_block = f"\n\nCandidate additional preferences:\n{prefs_lines}"

    prompt = f"""Job Title: {job['title']}
Company: {job['company']}
Location: {job['location']}
Salary/Compensation: {job['salary'] or 'Not specified'}
Source: {job['source']}

Job Description:
{job['description']}
{prefs_block}

Evaluate this job posting and return the JSON score object."""

    response = client.messages.create(
        model=MODEL,
        max_tokens=512,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = response.content[0].text.strip()
    return json.loads(raw)


def rank_jobs(
    jobs: list[dict],
    api_key: str,
    user_prefs: dict | None = None,
    progress_callback=None,
) -> list[dict]:
    """Score each job with Claude and return sorted by score descending."""
    client = anthropic.Anthropic(api_key=api_key)
    prefs = user_prefs or {}
    ranked = []

    for i, job in enumerate(jobs):
        try:
            scores = _score_single(client, job, prefs)
            ranked.append({**job, **scores})
        except json.JSONDecodeError as e:
            ranked.append({**job, "score": 0, "grade": "F", "summary": "Parse error", "highlights": [], "red_flags": [str(e)]})
        except Exception as e:
            ranked.append({**job, "score": 0, "grade": "F", "summary": f"Error: {e}", "highlights": [], "red_flags": []})

        if progress_callback:
            progress_callback(i + 1, len(jobs))

    ranked.sort(key=lambda x: x.get("score", 0), reverse=True)
    return ranked
