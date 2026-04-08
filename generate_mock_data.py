import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_mock_data():
    months = pd.date_range(start='2023-01-31', periods=12, freq='ME')
    entities = ['CRDF', 'CAF']
    segments = ['Grant', 'Core Advisory', 'Others']
    centres = [f'Centre {i}' for i in range(1, 6)]

    data = []
    for month in months:
        for entity in entities:
            for centre in centres:
                for segment in segments:
                    # Random financial data
                    reported_turnover = np.random.uniform(50000, 200000)
                    direct_expenses = reported_turnover * np.random.uniform(0.4, 0.7)
                    overhead_cept = reported_turnover * 0.1
                    other_overheads = reported_turnover * 0.05
                    provision = reported_turnover * 0.02

                    billing = reported_turnover * np.random.uniform(0.8, 1.2)
                    collections = billing * np.random.uniform(0.7, 0.95)

                    ar_lt30 = np.random.uniform(10000, 30000)
                    ar_30_90 = np.random.uniform(5000, 15000)
                    ar_90_180 = np.random.uniform(2000, 10000)
                    ar_180_365 = np.random.uniform(1000, 5000)
                    ar_gt365 = np.random.uniform(500, 2000)

                    wip_opening = np.random.uniform(10000, 50000)
                    wip_additions = np.random.uniform(5000, 20000)
                    wip_billed = np.random.uniform(5000, 20000)
                    wip_adjustments = np.random.uniform(-1000, 1000)
                    wip_closing = wip_opening + wip_additions - wip_billed + wip_adjustments

                    revenue_type = 'Earned' if segment != 'Grant' else 'Grant Revenue'
                    if np.random.random() < 0.1:
                        revenue_type = 'Fund Transfers'

                    data.append({
                        'Month_End': month,
                        'Fiscal_Year': 'FY23-24' if month.year == 2023 and month.month >= 4 or month.year == 2024 and month.month < 4 else 'FY22-23',
                        'Period_Label': month.strftime('%b-%y'),
                        'Entity': entity,
                        'Centre': centre,
                        'Segment': segment,
                        'Revenue_Type': revenue_type,
                        'Reported_Turnover': reported_turnover,
                        'Direct_Project_Expenses': direct_expenses,
                        'Overhead_to_CEPT': overhead_cept,
                        'Other_Overheads': other_overheads,
                        'Provision_on_Debtors': provision,
                        'Billing': billing,
                        'Collections': collections,
                        'AR_LT30': ar_lt30,
                        'AR_30_90': ar_30_90,
                        'AR_90_180': ar_90_180,
                        'AR_180_365': ar_180_365,
                        'AR_GT365': ar_gt365,
                        'WIP_Opening': wip_opening,
                        'WIP_Additions': wip_additions,
                        'WIP_Billed': wip_billed,
                        'WIP_Adjustments': wip_adjustments,
                        'WIP_Closing': wip_closing,
                        'Notes': ''
                    })

    df_raw = pd.DataFrame(data)

    df_controls = pd.DataFrame({
        'Parameter': [
            'Grant operating margin warning',
            'Core advisory operating margin warning',
            'Receivables >180 days warning',
            'CAF share of surplus review',
            'Negative WIP threshold'
        ],
        'Value': [0.05, 0.10, 0.20, 0.60, 0.0]
    })

    with pd.ExcelWriter('CRDF_CAF_Diagnostic_Dashboard_Template.xlsx', engine='xlsxwriter') as writer:
        df_raw.to_excel(writer, sheet_name='Raw_Data', index=False)
        df_controls.to_excel(writer, sheet_name='Controls', index=False)

    print("Mock data generated successfully.")

if __name__ == "__main__":
    generate_mock_data()
