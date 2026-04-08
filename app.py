import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from data_loader import load_data, transform_data, get_kpis

# Page config
st.set_page_config(page_title="CRDF-CAF Diagnostic Dashboard", layout="wide")

# Theme / Custom CSS
st.markdown("""
    <style>
    .main {
        background-color: #FDFDFD;
    }
    h1, h2, h3 {
        color: #1A237E; /* Dark Navy */
    }
    .metric-card {
        background-color: white;
        padding: 20px;
        border-radius: 5px;
        border: 1px solid #E0E0E0;
    }
    .stAlert {
        border-radius: 5px;
    }
    </style>
""", unsafe_allow_html=True)

@st.cache_data
def get_cached_data(file):
    raw_df, controls = load_data(file)
    if raw_df is not None:
        raw_df = transform_data(raw_df, controls)
    return raw_df, controls

# Sidebar / File Uploader
st.sidebar.title("Data Management")
uploaded_file = st.sidebar.file_uploader("Upload Workbook Template", type=["xlsx"])
default_file = "CRDF_CAF_Diagnostic_Dashboard_Template.xlsx"

file_to_use = uploaded_file if uploaded_file else default_file

try:
    df, controls = get_cached_data(file_to_use)
except Exception as e:
    st.error(f"Please ensure '{default_file}' exists or upload a valid file.")
    st.stop()

if df is None:
    st.error("Could not load data.")
    st.stop()

# Filters at Top
st.title("CRDF-CAF Monthly Diagnostic Dashboard")

# Top Level Filters
col1, col2, col3, col4 = st.columns(4)

with col1:
    month_options = sorted(df['Month_End'].unique(), reverse=True)
    selected_month = st.selectbox("Month End", month_options, format_func=lambda x: pd.to_datetime(x).strftime('%b-%Y'))

with col2:
    entity_options = ["All"] + list(df['Entity'].unique())
    selected_entity = st.selectbox("Entity", entity_options)

# Filter data for subsequent filters
filtered_df = df[df['Month_End'] == selected_month]
if selected_entity != "All":
    filtered_df = filtered_df[filtered_df['Entity'] == selected_entity]

with col3:
    centre_options = list(filtered_df['Centre'].unique())
    selected_centres = st.multiselect("Centre(s)", centre_options, default=centre_options)

with col4:
    segment_options = list(filtered_df['Segment'].unique())
    selected_segments = st.multiselect("Segment(s)", segment_options, default=segment_options)

# Apply remaining filters
final_df = filtered_df[
    (filtered_df['Centre'].isin(selected_centres)) &
    (filtered_df['Segment'].isin(selected_segments))
]

kpis = get_kpis(final_df)

# --- 2. Panel: Revenue Quality ---
st.header("1. Revenue Quality")
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Reported Turnover", f"₹{kpis['Reported_Turnover']:,.0f}")
c2.metric("Earned Fees", f"₹{kpis['Earned_Fees']:,.0f}")
c3.metric("Grant Revenue", f"₹{kpis['Grant_Revenue']:,.0f}")
c4.metric("Fund Transfers", f"₹{kpis['Fund_Transfers']:,.0f}")
c5.metric("Non-earned Share", f"{kpis['Non_Earned_Share']:.1%}",
          help="(Grant Revenue + Fund Transfers) / Reported Turnover")

col_rev_1, col_rev_2 = st.columns([1, 1])
with col_rev_1:
    rev_comp_df = final_df.groupby('Revenue_Type')['Reported_Turnover'].sum().reset_index()
    fig_rev = px.pie(rev_comp_df, values='Reported_Turnover', names='Revenue_Type',
                 title="Revenue Composition", hole=0.4,
                 color_discrete_sequence=px.colors.qualitative.T10)
    st.plotly_chart(fig_rev, use_container_width=True)

with col_rev_2:
    # Segment wise turnover
    seg_rev_df = final_df.groupby('Segment')['Reported_Turnover'].sum().reset_index()
    fig_seg = px.bar(seg_rev_df, x='Segment', y='Reported_Turnover', title="Turnover by Segment")
    st.plotly_chart(fig_seg, use_container_width=True)

# --- 3. Panel: Surplus Engine ---
st.header("2. Surplus Engine (Waterfall)")
# Aggregate for waterfall
waterfall_data = {
    'Label': ['Reported Turnover', 'Direct Expenses', 'Gross Margin', 'Overhead to CEPT', 'Other Overheads', 'Debtor Provision', 'Operating Surplus'],
    'Value': [
        kpis['Reported_Turnover'],
        -kpis['Direct_Project_Expenses'],
        0, # Placeholder for Gross Margin total
        -final_df['Overhead_to_CEPT'].sum(),
        -final_df['Other_Overheads'].sum(),
        -final_df['Provision_on_Debtors'].sum(),
        0 # Placeholder for Operating Surplus total
    ]
}

fig_wf = go.Figure(go.Waterfall(
    name="Surplus Bridge", orientation="v",
    measure=["relative", "relative", "total", "relative", "relative", "relative", "total"],
    x=waterfall_data['Label'],
    textposition="outside",
    text=[f"₹{v/1000:,.0f}k" if v != 0 else "" for v in waterfall_data['Value']],
    y=waterfall_data['Value'],
    connector={"line":{"color":"rgb(63, 63, 63)"}},
    increasing={"marker":{"color":"#008080"}},
    decreasing={"marker":{"color":"#D32F2F"}},
    totals={"marker":{"color":"#1A237E"}}
))
fig_wf.update_layout(title="Drivers of Operating Surplus", showlegend=False)
st.plotly_chart(fig_wf, use_container_width=True)

# --- 4. Panel: Entity Split ---
st.header("3. Entity Split")
entity_split = df[df['Month_End'] == selected_month].groupby('Entity').agg({
    'Reported_Turnover': 'sum',
    'Gross_Margin': 'sum',
    'Operating_Surplus': 'sum'
}).reset_index()
entity_split['Margin %'] = entity_split.apply(
    lambda x: x['Operating_Surplus'] / x['Reported_Turnover'] if x['Reported_Turnover'] != 0 else 0, axis=1)

# Add Combined row
total_turnover = entity_split['Reported_Turnover'].sum()
combined = pd.DataFrame({
    'Entity': ['Combined'],
    'Reported_Turnover': [total_turnover],
    'Gross_Margin': [entity_split['Gross_Margin'].sum()],
    'Operating_Surplus': [entity_split['Operating_Surplus'].sum()],
    'Margin %': [entity_split['Operating_Surplus'].sum() / total_turnover if total_turnover != 0 else 0]
})
entity_display = pd.concat([entity_split, combined], ignore_index=True)

st.table(entity_display.style.format({
    'Reported_Turnover': '₹{:,.0f}',
    'Gross_Margin': '₹{:,.0f}',
    'Operating_Surplus': '₹{:,.0f}',
    'Margin %': '{:.1%}'
}))

# --- 5. Panel: Centre-Level Economic Map ---
st.header("4. Centre-Level Economic Map")
centre_map = final_df.groupby('Centre').agg({
    'Reported_Turnover': 'sum',
    'Operating_Surplus': 'sum',
    'AR_Closing': 'sum',
    'AR_GT180': 'sum',
    'WIP_Closing': 'sum',
}).reset_index()

centre_map['Margin %'] = centre_map.apply(
    lambda x: x['Operating_Surplus'] / x['Reported_Turnover'] if x['Reported_Turnover'] != 0 else 0, axis=1)
centre_map['AR >180 days %'] = centre_map.apply(
    lambda x: x['AR_GT180'] / x['AR_Closing'] if x['AR_Closing'] != 0 else 0, axis=1)

# Re-apply status logic to centre level using dynamic thresholds
def get_centre_status(row):
    if row['Operating_Surplus'] < 0: return '🔴 RED'

    m_threshold = controls.get('Core advisory operating margin warning', 0.10)
    ar_threshold = controls.get('Receivables >180 days warning', 0.20)
    wip_threshold = controls.get('Negative WIP threshold', 0.0)

    if row['Margin %'] < m_threshold or row['AR >180 days %'] > ar_threshold or row['WIP_Closing'] < wip_threshold:
        return '🟡 AMBER'
    return '🟢 GREEN'
centre_map['Status'] = centre_map.apply(get_centre_status, axis=1)

col_map_1, col_map_2 = st.columns([2, 1])
with col_map_1:
    st.dataframe(centre_map.style.format({
        'Reported_Turnover': '₹{:,.0f}',
        'Operating_Surplus': '₹{:,.0f}',
        'AR_Closing': '₹{:,.0f}',
        'AR >180 days %': '{:.1%}',
        'WIP_Closing': '₹{:,.0f}',
        'Margin %': '{:.1%}'
    }))

with col_map_2:
    fig_scatter = px.scatter(centre_map, x='Margin %', y='AR >180 days %',
                             size='Reported_Turnover', color='Status',
                             hover_name='Centre', title="Centre Risk Quadrant",
                             color_discrete_map={'🔴 RED': 'red', '🟡 AMBER': 'orange', '🟢 GREEN': 'green'})
    st.plotly_chart(fig_scatter, use_container_width=True)

# --- 6. Panel: Cash Conversion & Ageing ---
st.header("5. Cash Conversion & Ageing")
k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Billing", f"₹{kpis['Billing']:,.0f}")
k2.metric("Collections", f"₹{kpis['Collections']:,.0f}")
k3.metric("Cash Conv %", f"{kpis['Cash_Conversion_Pct']:.1%}")
k4.metric("AR Closing", f"₹{kpis['AR_Closing']:,.0f}")
k5.metric("AR >180 days", f"₹{kpis['AR_GT180']:,.0f}")
k6.metric("AR >180d %", f"{kpis['AR_GT180_Pct']:.1%}")

ageing_data = final_df[['AR_LT30', 'AR_30_90', 'AR_90_180', 'AR_180_365', 'AR_GT365']].sum().reset_index()
ageing_data.columns = ['Bucket', 'Amount']
fig_ageing = px.bar(ageing_data, x='Bucket', y='Amount', title="AR Ageing Profile", color_discrete_sequence=['#1A237E'])
st.plotly_chart(fig_ageing, use_container_width=True)

# --- 7. Panel: WIP Integrity ---
st.header("6. WIP Integrity")
wip_bridge = {
    'Measure': ['absolute', 'relative', 'relative', 'relative', 'total'],
    'Label': ['WIP Opening', 'WIP Additions', 'WIP Billed', 'WIP Adjustments', 'WIP Closing'],
    'Value': [
        final_df['WIP_Opening'].sum(),
        final_df['WIP_Additions'].sum(),
        -final_df['WIP_Billed'].sum(),
        final_df['WIP_Adjustments'].sum(),
        0 # Total
    ]
}
fig_wip = go.Figure(go.Waterfall(
    orientation="v",
    measure=wip_bridge['Measure'],
    x=wip_bridge['Label'],
    y=wip_bridge['Value'],
    increasing={"marker":{"color":"#008080"}},
    decreasing={"marker":{"color":"#D32F2F"}},
    totals={"marker":{"color":"#1A237E"}}
))
fig_wip.update_layout(title="WIP Bridge")
st.plotly_chart(fig_wip, use_container_width=True)

if kpis['WIP_Closing'] < 0:
    st.error(f"🚨 ALERT: Negative WIP detected: ₹{kpis['WIP_Closing']:,.0f}")

# --- 8. Panel: Automated Flags ---
st.header("7. Diagnostic Flags")
flags = []

# Grant Margin Warning
grant_df = final_df[final_df['Segment'] == 'Grant']
if not grant_df.empty:
    grant_margin = grant_df['Operating_Surplus'].sum() / grant_df['Reported_Turnover'].sum() if grant_df['Reported_Turnover'].sum() != 0 else 0
    if grant_margin < controls['Grant operating margin warning']:
        flags.append(("Grant margin below threshold", f"Actual: {grant_margin:.1%}, Threshold: {controls['Grant operating margin warning']:.1%}", "warning"))

# Core Advisory Margin Warning
core_df = final_df[final_df['Segment'] == 'Core Advisory']
if not core_df.empty:
    core_margin = core_df['Operating_Surplus'].sum() / core_df['Reported_Turnover'].sum() if core_df['Reported_Turnover'].sum() != 0 else 0
    if core_margin < controls['Core advisory operating margin warning']:
        flags.append(("Core Advisory margin below threshold", f"Actual: {core_margin:.1%}, Threshold: {controls['Core advisory operating margin warning']:.1%}", "warning"))

# Receivables Warning
if kpis['AR_GT180_Pct'] > controls['Receivables >180 days warning']:
    flags.append(("High Receivables (>180 days)", f"Actual: {kpis['AR_GT180_Pct']:.1%}, Threshold: {controls['Receivables >180 days warning']:.1%}", "error"))

# Negative WIP
if kpis['WIP_Closing'] < controls['Negative WIP threshold']:
    flags.append(("Negative WIP detected", "Immediate review required for WIP adjustments and billing cycles.", "error"))

# CAF share of surplus
caf_df = df[(df['Month_End'] == selected_month) & (df['Entity'] == 'CAF')]
total_surplus = df[df['Month_End'] == selected_month]['Operating_Surplus'].sum()
if total_surplus > 0:
    caf_share = caf_df['Operating_Surplus'].sum() / total_surplus
    if caf_share > controls['CAF share of surplus review']:
         flags.append(("High CAF Surplus Share", f"CAF contributes {caf_share:.1%} of total surplus. System fragility risk.", "info"))

if not flags:
    st.success("No critical diagnostic flags triggered.")
else:
    for title, msg, icon in flags:
        if icon == "error": st.error(f"**{title}**: {msg}")
        elif icon == "warning": st.warning(f"**{title}**: {msg}")
        else: st.info(f"**{title}**: {msg}")

# --- Footer / Export ---
st.divider()
st.subheader("Data Export")
st.download_button(
    label="Export Filtered Data as CSV",
    data=final_df.to_csv(index=False).encode('utf-8'),
    file_name=f"CRDF_CAF_Filtered_{selected_month}.csv",
    mime='text/csv'
)

# Data Quality Box
missing_cols = [col for col in ['Reported_Turnover', 'Direct_Project_Expenses', 'Billing', 'Collections'] if col not in final_df.columns]
if missing_cols:
    st.warning(f"Data Quality Note: Missing columns detected: {', '.join(missing_cols)}")
else:
    st.info("Data Quality: All required financial columns are present.")
