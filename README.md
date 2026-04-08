# CRDF-CAF Monthly Diagnostic Dashboard

A production-ready, clean, decision-focused dashboard for the CRDF-CAF monthly diagnostic system. This tool exposes revenue quality, surplus drivers, entity economics, centre performance, cash conversion, and WIP integrity.

## Goal
The dashboard prioritizes governance clarity over decorative visuals, focusing on exposing weak revenue quality, low-conversion growth, centre fragility, cross-subsidy, and cash/WIP issues.

## How to Run
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the Streamlit application:
   ```bash
   streamlit run app.py
   ```
3. (Optional) If you don't have the template file, run the mock data generator:
   ```bash
   python generate_mock_data.py
   ```

## Diagnostic Panels
1. **Revenue Quality**: KPI cards and composition charts showing Earned vs. Non-earned revenue (Grants/Transfers).
2. **Surplus Engine**: A waterfall chart showing the bridge from Reported Turnover to Operating Surplus.
3. **Entity Split**: Comparative analysis of CRDF, CAF, and Combined performance.
4. **Centre-Level Economic Map**: A detailed table and risk quadrant scatter plot using traffic-light status:
   - 🔴 **RED**: Operating surplus < 0.
   - 🟡 **AMBER**: Margin below threshold OR AR >180 days % above threshold OR negative WIP.
   - 🟢 **GREEN**: Healthy performance.
5. **Cash Conversion & Ageing**: Billing vs. Collections and AR ageing profile.
6. **WIP Integrity**: WIP bridge (Opening -> Additions -> Billed -> Adjustments -> Closing) and negative WIP alerts.
7. **Automated Flags**: Proactive alerts for margin warnings, high receivables, and system fragility risks.

## Calculation Logic
- **Gross Margin** = Reported Turnover - Direct Project Expenses
- **Operating Surplus** = Reported Turnover - Direct Project Expenses - Overhead to CEPT - Other Overheads - Provision on Debtors
- **AR Closing** = Sum of all ageing buckets
- **AR >180 days** = AR 180-365 + AR >365
- **Cash Conversion %** = Collections / Billing
- **Non-earned Share** = (Grant Revenue + Fund Transfers) / Reported Turnover
