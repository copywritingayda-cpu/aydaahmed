# AI Job Ranking Agent

Scrapes live job postings and ranks them for **high-ticket remote sales** roles using Claude AI.

## Sources
- **RemoteOK** – public JSON API
- **We Work Remotely** – RSS feeds (Sales & Business Dev categories)
- **Hacker News – Who's Hiring** – monthly thread via Algolia API

## Scoring criteria (Claude-powered, 0–100)
| Category | Points |
|---|---|
| Compensation potential (OTE, commission, base) | 0–30 |
| Deal / ticket size (enterprise, high ACV) | 0–25 |
| Remote flexibility | 0–20 |
| Company quality & growth stage | 0–15 |
| Role seniority & upside | 0–10 |

## Setup

```bash
cd job_agent
pip install -r requirements.txt

# Copy and fill in your API key
cp ../.env.example ../.env
# Edit .env: ANTHROPIC_API_KEY=sk-ant-...

streamlit run app.py
```

Then open http://localhost:8501 in your browser.

## Usage
1. Enter your Anthropic API key (or set it in `.env`)
2. Set your preferences (min OTE, remote-only, target role)
3. Choose which sources to scrape
4. Click **Fetch & Rank Jobs**
5. Review ranked results with scores, grades (A–F), highlights, and red flags
