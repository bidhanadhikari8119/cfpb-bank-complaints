# How the Big 4 US Banks Handle Customer Complaints

![Dashboard](images/dashboard.png)

## The problem

One day I saw a transaction on my card that I didn't make. I called my bank, waited in a queue, got cut off, called again, and finally heard back an hour later. (It turned out to be harmless. My card was saved on someone's Amazon account by mistake.)

That hour made me curious: **when customers complain, how fast do banks respond, and how often do they actually give money back?**

This project answers that for the four largest US banks, from the point of view of a **Head of Complaint Operations** who wants to know where their bank stands against its peers.

## Data

- **Source:** [CFPB Consumer Complaint Database](https://www.consumerfinance.gov/data-research/consumer-complaints/), pulled through its public API
- **Banks:** Bank of America, Citibank, JPMorgan Chase, Wells Fargo
- **Period:** Jan 1, 2022 to Dec 4, 2026
- **Size:** 344,478 complaints after cleaning

**What "timely" means:** the CFPB sends each complaint to the bank, and the bank has **15 calendar days to respond**. "Responded within 15 days" in this project is the CFPB's *Timely response* field.

## Approach

1. **Extract:** Python pulls complaints from the CFPB API, one bank and one year at a time, with retry logic for rate limits.
2. **Clean:** pandas removes duplicates, fixes dates, groups renamed product names, and loads the result into PostgreSQL.
3. **Model:** Power BI star schema (1 fact table, 6 dimensions, a proper `CALENDAR()` date table).
4. **Measure:** DAX measures compare banks on **rates**, not raw counts, because bigger banks naturally get more complaints.

## Key findings

| Bank | Complaints | Responded within 15 days | Closed with money back* |
|---|---|---|---|
| Bank of America | 84,810 | 98.1% | **24.6%** |
| Citibank | 75,825 | 100.0% | 19.1% |
| Wells Fargo | 87,465 | 99.99% | 8.3% |
| JPMorgan Chase | 96,378 | 100.0% | **7.9%** |

*Share of closed complaints that ended with monetary relief.

1. **Almost every late response is from one bank.** 1,580 of the 1,588 late responses (99.5%) came from Bank of America. It improved a lot (570 late in 2022 → 78 in 2025), but late responses went back up to 155 in 2026.
2. **Bank of America gives money back 3x more often than JPMorgan** (24.6% vs 7.9% of closed complaints).
3. **For "a purchase on my statement I didn't make," the gap is even bigger.** Bank of America refunded 55.8% of those complaints, Citibank 44.0%, JPMorgan 19.0%, Wells Fargo 18.9%.
4. **Complaints are growing fast.** Up 30.8% in 2025 vs 2024. 2026 has already passed 2025 (92,976 vs 82,886) with a month still to go.
5. **1 in 5 complaints is about managing an account** (20.4%), the most common issue for all four banks.
6. **Wells Fargo had a one-month spike:** 5,538 complaints in Jan 2023, 4x the month before.

## Recommendations

For a Head of Complaint Operations:

1. **Bank of America: fix the 15-day response gap first.** It's the only bank missing the deadline at any scale, and late responses get extra attention from the CFPB. Set an internal alert at day 10 for any open complaint.
2. **JPMorgan and Wells Fargo: review how unauthorized-charge disputes are decided.** Refund rates under 20% against 44–56% at peers could mean customers are being under-refunded, or that peers are too generous. Either way, sample 100 closed cases and check the decisions.
3. **All banks: plan staffing for growth.** Volume is rising about 30% a year. A team sized for 2024 is already behind.
4. **Fix account servicing at the source.** "Managing an account" drives 20% of complaints. Clearer self-service for common account tasks would cut volume more than faster complaint handling.
5. **Set up spike alerts.** A 4x jump like Wells Fargo's in Jan 2023 should trigger a same-week review, not a quarterly one.

**Limits:** the CFPB data has no customer counts, so complaint totals can't show which bank has *more problems per customer*. That's why every comparison here uses rates. A refund also doesn't prove the bank was wrong.

## Data quality issues I found and fixed

- **Timezone shift:** the API returns UTC timestamps. Converting them to Eastern time moved **15.3% of complaints to the previous day** and created a fake "2021" in the dashboard. Fixed by keeping only the date part.
- **Shuffled keys:** dimension IDs were assigned by row order, which Postgres doesn't guarantee. The dashboard put Wells Fargo's Jan 2023 spike in 2026. Fixed by sorting before assigning IDs, and by writing DAX measures on text values instead of IDs.
- **Duplicate downloads:** 407 duplicates, all dated Jan 1, because the API includes the end date. Fixed by ending each year on Dec 31.
- **Renamed products:** the CFPB renamed some products over time (for example "Credit card" → "Credit card or prepaid card"). Grouped them in `product_group`.

Every KPI on the dashboard was checked against the raw file.

## How to run

```bash
git clone https://github.com/bidhanadhikari8119/cfpb-bank-complaints.git
cd cfpb-bank-complaints
pip install -r requirements.txt

# 1. Add your database login
cp .env.example .env        # then edit .env

# 2. Download the data (about 15 minutes)
python src/data_pulling_api.py

# 3. Clean and load into PostgreSQL
python src/data_cleaning.py
```

Then open `dashboard/cfpb_complaints_dashboard.pbix` in Power BI Desktop and click **Refresh**. The theme file is `dashboard/complaint_theme.json`.

## Tools

Python (requests, pandas, SQLAlchemy) · PostgreSQL · Power BI (Power Query, DAX)
