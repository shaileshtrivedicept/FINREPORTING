import pandas as pd
import streamlit as st
import numpy as np

def load_data(file_path):
    """
    Loads data from the Excel workbook.
    Handles Raw_Data and Controls sheets.
    """
    try:
        raw_df = pd.read_excel(file_path, sheet_name='Raw_Data')
        # Handle blank rows
        raw_df = raw_df.dropna(how='all')

        # Load controls if available, else use defaults
        try:
            controls_df = pd.read_excel(file_path, sheet_name='Controls')
            controls = dict(zip(controls_df['Parameter'], controls_df['Value']))
        except Exception:
            controls = {
                'Grant operating margin warning': 0.05,
                'Core advisory operating margin warning': 0.10,
                'Receivables >180 days warning': 0.20,
                'CAF share of surplus review': 0.60,
                'Negative WIP threshold': 0.0
            }

        return raw_df, controls
    except Exception as e:
        st.error(f"Error loading file: {e}")
        return None, None

def transform_data(df, controls=None):
    """
    Applies business logic transformations to the raw dataframe.
    """
    if df is None or df.empty:
        return df

    if controls is None:
        controls = {
            'Grant operating margin warning': 0.05,
            'Core advisory operating margin warning': 0.10,
            'Receivables >180 days warning': 0.20,
            'CAF share of surplus review': 0.60,
            'Negative WIP threshold': 0.0
        }

    # Gross Margin = Reported_Turnover - Direct_Project_Expenses
    df['Gross_Margin'] = df['Reported_Turnover'] - df['Direct_Project_Expenses']

    # Operating Surplus = Reported_Turnover - Direct_Project_Expenses - Overhead_to_CEPT - Other_Overheads - Provision_on_Debtors
    df['Operating_Surplus'] = (df['Reported_Turnover'] -
                               df['Direct_Project_Expenses'] -
                               df['Overhead_to_CEPT'] -
                               df['Other_Overheads'] -
                               df['Provision_on_Debtors'])

    # Margin %
    df['Margin_Pct'] = np.where(df['Reported_Turnover'] != 0,
                                df['Operating_Surplus'] / df['Reported_Turnover'],
                                0)

    # AR Closing = sum of all ageing buckets
    ar_buckets = ['AR_LT30', 'AR_30_90', 'AR_90_180', 'AR_180_365', 'AR_GT365']
    df['AR_Closing'] = df[ar_buckets].sum(axis=1)

    # AR >180 days = AR_180_365 + AR_GT365
    df['AR_GT180'] = df['AR_180_365'] + df['AR_GT365']

    # AR >180 days %
    df['AR_GT180_Pct'] = np.where(df['AR_Closing'] != 0,
                                   df['AR_GT180'] / df['AR_Closing'],
                                   0)

    # Cash Conversion % = Collections / Billing
    df['Cash_Conversion_Pct'] = np.where(df['Billing'] != 0,
                                          df['Collections'] / df['Billing'],
                                          0)

    # Status logic:
    # RED if operating surplus < 0
    # AMBER if margin below threshold OR AR >180 days % above threshold OR WIP closing negative
    # GREEN otherwise

    def get_status(row):
        if row['Operating_Surplus'] < 0:
            return 'RED'

        margin_threshold = controls.get('Core advisory operating margin warning', 0.10)
        ar_threshold = controls.get('Receivables >180 days warning', 0.20)
        wip_threshold = controls.get('Negative WIP threshold', 0.0)

        if row['Margin_Pct'] < margin_threshold or row['AR_GT180_Pct'] > ar_threshold or row['WIP_Closing'] < wip_threshold:
            return 'AMBER'
        return 'GREEN'

    df['Status'] = df.apply(get_status, axis=1)

    return df

def get_kpis(df):
    """
    Calculates top-level KPIs for the filtered dataframe.
    """
    kpis = {
        'Reported_Turnover': df['Reported_Turnover'].sum(),
        'Direct_Project_Expenses': df['Direct_Project_Expenses'].sum(),
        'Gross_Margin': df['Gross_Margin'].sum(),
        'Operating_Surplus': df['Operating_Surplus'].sum(),
        'Billing': df['Billing'].sum(),
        'Collections': df['Collections'].sum(),
        'AR_Closing': df['AR_Closing'].sum(),
        'AR_GT180': df['AR_GT180'].sum(),
        'WIP_Closing': df['WIP_Closing'].sum(),
    }

    # Derived KPIs
    kpis['Margin_Pct'] = kpis['Operating_Surplus'] / kpis['Reported_Turnover'] if kpis['Reported_Turnover'] != 0 else 0
    kpis['Cash_Conversion_Pct'] = kpis['Collections'] / kpis['Billing'] if kpis['Billing'] != 0 else 0
    kpis['AR_GT180_Pct'] = kpis['AR_GT180'] / kpis['AR_Closing'] if kpis['AR_Closing'] != 0 else 0

    # Revenue Composition
    rev_comp = df.groupby('Revenue_Type')['Reported_Turnover'].sum().to_dict()
    kpis['Earned_Fees'] = rev_comp.get('Earned', 0)
    kpis['Grant_Revenue'] = rev_comp.get('Grant Revenue', 0)
    kpis['Fund_Transfers'] = rev_comp.get('Fund Transfers', 0)
    kpis['Non_Earned_Share'] = (kpis['Grant_Revenue'] + kpis['Fund_Transfers']) / kpis['Reported_Turnover'] if kpis['Reported_Turnover'] != 0 else 0

    return kpis
