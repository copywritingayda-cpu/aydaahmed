import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from scraper import fetch_all_jobs
from ranker import rank_jobs

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Job Ranking Agent",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    .grade-A { background:#16a34a; color:#fff; padding:2px 10px; border-radius:6px; font-weight:700; }
    .grade-B { background:#2563eb; color:#fff; padding:2px 10px; border-radius:6px; font-weight:700; }
    .grade-C { background:#d97706; color:#fff; padding:2px 10px; border-radius:6px; font-weight:700; }
    .grade-D { background:#dc2626; color:#fff; padding:2px 10px; border-radius:6px; font-weight:700; }
    .grade-F { background:#6b7280; color:#fff; padding:2px 10px; border-radius:6px; font-weight:700; }
    .job-card { border:1px solid #e5e7eb; border-radius:10px; padding:16px; margin-bottom:12px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🎯 Job Ranking Agent")
    st.caption("High-ticket remote sales edition")
    st.divider()

    api_key = st.text_input(
        "Anthropic API Key",
        type="password",
        value=os.getenv("ANTHROPIC_API_KEY", ""),
        help="Get your key at console.anthropic.com",
    )

    st.subheader("Your Preferences")
    min_ote = st.number_input("Minimum OTE ($)", value=150000, step=10000)
    remote_only = st.checkbox("Remote only", value=True)
    preferred_industry = st.text_input(
        "Preferred industry / product type",
        value="B2B SaaS, tech, AI",
        help="e.g. B2B SaaS, fintech, healthcare tech",
    )
    preferred_role = st.text_input(
        "Target role keywords",
        value="Account Executive, Enterprise AE, Sales Director",
    )
    min_score = st.slider("Minimum score to show", 0, 100, 50)

    st.divider()
    st.subheader("Sources to scrape")
    use_remoteok = st.checkbox("RemoteOK", value=True)
    use_wwr = st.checkbox("We Work Remotely", value=True)
    use_hn = st.checkbox("Hacker News – Who's Hiring", value=True)

    fetch_btn = st.button("🔍 Fetch & Rank Jobs", use_container_width=True, type="primary")

# ── Main area ─────────────────────────────────────────────────────────────────
st.title("AI Job Ranking Agent")
st.markdown("Finds and ranks **high-ticket remote sales** jobs using Claude AI.")

if not fetch_btn:
    st.info("Configure your preferences in the sidebar, then click **Fetch & Rank Jobs**.")
    st.markdown(
        """
        **How it works:**
        1. Scrapes live job postings from RemoteOK, We Work Remotely, and HN Hiring
        2. Filters for sales-related roles
        3. Claude scores each job 0–100 across compensation, deal size, remote flexibility, company quality, and seniority
        4. Results are ranked highest → lowest
        """
    )
    st.stop()

if not api_key:
    st.error("Please enter your Anthropic API Key in the sidebar.")
    st.stop()

# ── Fetch jobs ────────────────────────────────────────────────────────────────
with st.status("Scraping job boards…", expanded=True) as status:
    from scraper import scrape_remoteok, scrape_weworkremotely, scrape_hn_hiring

    all_jobs = []
    if use_remoteok:
        st.write("Fetching RemoteOK…")
        jobs = scrape_remoteok()
        st.write(f"  → {len(jobs)} sales jobs found")
        all_jobs.extend(jobs)
    if use_wwr:
        st.write("Fetching We Work Remotely…")
        jobs = scrape_weworkremotely()
        st.write(f"  → {len(jobs)} sales jobs found")
        all_jobs.extend(jobs)
    if use_hn:
        st.write("Fetching Hacker News Who's Hiring…")
        jobs = scrape_hn_hiring()
        st.write(f"  → {len(jobs)} sales mentions found")
        all_jobs.extend(jobs)

    # Deduplicate
    seen, unique_jobs = set(), []
    for job in all_jobs:
        key = job["url"] or (job["company"] + job["title"])
        if key not in seen:
            seen.add(key)
            unique_jobs.append(job)

    st.write(f"Total unique jobs to rank: **{len(unique_jobs)}**")
    status.update(label=f"Scraped {len(unique_jobs)} jobs. Now ranking with Claude…", state="running")

if not unique_jobs:
    st.warning("No jobs found. Try enabling more sources or check your connection.")
    st.stop()

# ── Rank jobs ─────────────────────────────────────────────────────────────────
user_prefs = {
    "Minimum OTE": f"${min_ote:,}",
    "Remote only": "Yes" if remote_only else "No",
    "Preferred industry / product": preferred_industry,
    "Target role": preferred_role,
}

progress_bar = st.progress(0, text="Ranking jobs with Claude AI…")
progress_text = st.empty()


def on_progress(done: int, total: int):
    frac = done / total
    progress_bar.progress(frac, text=f"Ranked {done}/{total} jobs…")
    progress_text.caption(f"Scoring job {done} of {total}")


with st.spinner("Claude is evaluating each job…"):
    ranked = rank_jobs(unique_jobs, api_key=api_key, user_prefs=user_prefs, progress_callback=on_progress)

progress_bar.empty()
progress_text.empty()

# ── Filter & display ──────────────────────────────────────────────────────────
filtered = [j for j in ranked if j.get("score", 0) >= min_score]

st.success(f"Ranked {len(ranked)} jobs — showing {len(filtered)} with score ≥ {min_score}")

if not filtered:
    st.warning(f"No jobs scored above {min_score}. Try lowering the minimum score filter.")
    st.stop()

# Summary metrics
col1, col2, col3, col4 = st.columns(4)
scores = [j.get("score", 0) for j in filtered]
col1.metric("Jobs Found", len(ranked))
col2.metric("Shown (filtered)", len(filtered))
col3.metric("Top Score", max(scores) if scores else 0)
col4.metric("Avg Score", f"{sum(scores)/len(scores):.0f}" if scores else 0)

st.divider()

# Grade filter
grade_filter = st.multiselect(
    "Filter by grade",
    options=["A", "B", "C", "D", "F"],
    default=["A", "B", "C"],
)
if grade_filter:
    filtered = [j for j in filtered if j.get("grade", "F") in grade_filter]

# ── Job cards ─────────────────────────────────────────────────────────────────
for i, job in enumerate(filtered, 1):
    score = job.get("score", 0)
    grade = job.get("grade", "F")
    color = {"A": "#16a34a", "B": "#2563eb", "C": "#d97706", "D": "#dc2626"}.get(grade, "#6b7280")

    with st.container():
        header_col, score_col = st.columns([5, 1])
        with header_col:
            st.markdown(f"### {i}. {job['title']}")
            st.caption(
                f"🏢 **{job['company']}** &nbsp;|&nbsp; 📍 {job['location']} "
                f"&nbsp;|&nbsp; 📡 {job['source']}"
                + (f" &nbsp;|&nbsp; 💰 {job['salary']}" if job.get("salary") else "")
            )
        with score_col:
            st.markdown(
                f"<div style='text-align:center;'>"
                f"<div style='font-size:2rem;font-weight:700;color:{color};'>{score}</div>"
                f"<span class='grade-{grade}'>{grade}</span>"
                f"</div>",
                unsafe_allow_html=True,
            )

        st.markdown(f"_{job.get('summary', '')}_")
        st.progress(score / 100)

        detail_col, flag_col = st.columns(2)
        with detail_col:
            highlights = job.get("highlights") or []
            if highlights:
                st.markdown("**Highlights**")
                for h in highlights:
                    st.markdown(f"- ✅ {h}")
        with flag_col:
            red_flags = job.get("red_flags") or []
            if red_flags:
                st.markdown("**Watch out**")
                for f in red_flags:
                    st.markdown(f"- ⚠️ {f}")

        with st.expander("Full job description"):
            st.text(job.get("description", "No description available."))

        st.link_button("View Job Posting →", job["url"], use_container_width=False)
        st.divider()
