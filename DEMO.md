# FundScope — 2-Minute Live Demo Script

Total time: **2:00**

## 0:00 – 0:30 · Introduction & Problem (30s)
- Open FundScope (`streamlit run app.py`) on the **Overview** screen.
- Explain the problem: Researchers, students, and startup teams struggle to discover who funds research in a topic and which publications/grants matter without fighting raw JSON APIs.
- Highlight the editorial UI: Midnight-navy navigation sidebar, live OpenAlex status indicator, and clear separation between **Research Publications**, **Recorded Research Awards**, and **Funding Organizations**.

## 0:30 – 1:15 · Live OpenAlex Search (45s)
- Click the **Artificial Intelligence** suggested topic pill (or type it and click **Search Live Data**).
- Point out the compact KPI cards showing sampled counts vs. total matching OpenAlex records.
- Switch to **Research Discovery** -> show clean publication cards (reconstructed abstract, Open Access badge, transparent **Topic Match %**, and DOI/OpenAlex links).
- Switch to **Funding Intelligence** -> highlight the explicit notice (*"These are recorded research award records, not confirmation of currently open grant applications"*), currency-grouped amount summary, and award cards.

## 1:15 – 1:40 · Filtering, Comparison & Visualization (25s)
- Filter awards by funder or sort by highest amount, and select 2–3 records using **Compare this publication / award**.
- Open **Research Trends** -> show the Plotly **Sampled Publications by Year** and **Most Frequent Funders** charts (all grounded in the live dataset).

## 1:40 – 2:00 · Intelligence Brief Export & Edge-Case Handling (20s)
- Open **Compare & Reports** -> inspect the side-by-side comparison table and the 6-section **Research Intelligence Brief** preview, then click **Download Brief (.md)** or **Download Comparison CSV**.
- Finish with an edge-case test on **Overview**: submit an empty/whitespace query or nonsense string (`zxcvbnmqwerty`), showing the friendly actionable alert with zero Python tracebacks.
