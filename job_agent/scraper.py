import requests
import feedparser
from bs4 import BeautifulSoup

SALES_KEYWORDS = [
    "sales", "account executive", "ae ", " ae,", "sdr", "bdr",
    "business development", "account manager", "revenue", "closing",
    "quota", "commission", "enterprise sales", "saas sales",
]

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobRankingAgent/1.0)"}


def _is_sales_job(text: str) -> bool:
    lower = text.lower()
    return any(kw in lower for kw in SALES_KEYWORDS)


def scrape_remoteok() -> list[dict]:
    try:
        resp = requests.get("https://remoteok.com/api", headers=HEADERS, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        jobs = []
        for item in data[1:]:
            if not isinstance(item, dict):
                continue
            title = item.get("position", "")
            tags = " ".join(item.get("tags", []))
            desc_html = item.get("description", "")
            desc = BeautifulSoup(desc_html, "lxml").get_text(" ", strip=True)
            if not _is_sales_job(title + " " + tags + " " + desc[:300]):
                continue
            salary = item.get("salary", "") or ""
            if isinstance(salary, (int, float)):
                salary = f"${salary:,}"
            jobs.append({
                "title": title,
                "company": item.get("company", "Unknown"),
                "location": "Remote",
                "salary": str(salary),
                "description": desc[:1200],
                "url": item.get("url", f"https://remoteok.com/l/{item.get('id', '')}"),
                "source": "RemoteOK",
                "date": item.get("date", ""),
            })
        return jobs
    except Exception as e:
        print(f"[scraper] RemoteOK error: {e}")
        return []


def scrape_weworkremotely() -> list[dict]:
    urls = [
        "https://weworkremotely.com/categories/remote-sales-jobs.rss",
        "https://weworkremotely.com/categories/remote-business-development-jobs.rss",
    ]
    jobs = []
    for url in urls:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:25]:
                title = entry.get("title", "")
                summary_html = entry.get("summary", "")
                desc = BeautifulSoup(summary_html, "lxml").get_text(" ", strip=True)
                company = ""
                # WWR title format: "Company: Job Title"
                if ": " in title:
                    company, title = title.split(": ", 1)
                jobs.append({
                    "title": title,
                    "company": company or entry.get("author", "Unknown"),
                    "location": "Remote",
                    "salary": "",
                    "description": desc[:1200],
                    "url": entry.get("link", ""),
                    "source": "WeWorkRemotely",
                    "date": entry.get("published", ""),
                })
        except Exception as e:
            print(f"[scraper] WeWorkRemotely error ({url}): {e}")
    return jobs


def scrape_hn_hiring() -> list[dict]:
    try:
        # Find the latest "Who's Hiring" post
        search_url = (
            "https://hn.algolia.com/api/v1/search"
            "?query=Ask+HN+Who+is+hiring&tags=story"
            "&restrictSearchableAttributes=title&hitsPerPage=5"
        )
        resp = requests.get(search_url, timeout=10)
        resp.raise_for_status()
        hits = resp.json().get("hits", [])
        hiring_post = next(
            (h for h in hits if "hiring" in h.get("title", "").lower()),
            None,
        )
        if not hiring_post:
            return []

        post_id = hiring_post["objectID"]
        resp = requests.get(
            f"https://hn.algolia.com/api/v1/items/{post_id}", timeout=15
        )
        resp.raise_for_status()
        item = resp.json()

        jobs = []
        for child in (item.get("children") or [])[:300]:
            text_html = child.get("text") or ""
            text = BeautifulSoup(text_html, "lxml").get_text(" ", strip=True)
            if len(text) < 50 or not _is_sales_job(text[:500]):
                continue
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            company_line = lines[0][:120] if lines else "Unknown"
            jobs.append({
                "title": "Sales Role",
                "company": company_line,
                "location": "See description",
                "salary": "",
                "description": text[:1200],
                "url": f"https://news.ycombinator.com/item?id={child.get('id', '')}",
                "source": "HackerNews (Who's Hiring)",
                "date": "",
            })
            if len(jobs) >= 20:
                break
        return jobs
    except Exception as e:
        print(f"[scraper] HackerNews error: {e}")
        return []


def fetch_all_jobs() -> list[dict]:
    sources = [scrape_remoteok, scrape_weworkremotely, scrape_hn_hiring]
    all_jobs = []
    for fn in sources:
        all_jobs.extend(fn())
    # Deduplicate by URL
    seen = set()
    unique = []
    for job in all_jobs:
        key = job["url"] or (job["company"] + job["title"])
        if key not in seen:
            seen.add(key)
            unique.append(job)
    return unique
