"""
main.py
--------
Streamlit dashboard entry point for the Smart Invoice Processing &
Financial Document Automation System.

Provides the CLI-alternative Dashboard feature:
    - Upload single / multiple invoices
    - View totals: invoices processed, vendors, amounts, pending payments
    - Search & filter invoice records
    - Generate & download reports (Excel, CSV, PDF)
    - View activity / processing logs

Theme: Black & Gold, professional finance-grade UI.
Created by Wajeeha Azhar
"""

import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from config import Config
from database.db_manager import DatabaseManager
from invoice_processor import InvoiceProcessor
from reports.report_generator import ReportGenerator

# ---------------------------------------------------------------------------
# Page setup
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Smart Invoice Processing System",
    page_icon="🧾",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = f"""
<style>
    .stApp {{
        background-color: {Config.THEME_BACKGROUND};
        color: {Config.THEME_TEXT};
    }}
    section[data-testid="stSidebar"] {{
        background-color: {Config.THEME_SECONDARY_BG};
        border-right: 1px solid {Config.THEME_PRIMARY};
    }}
    h1, h2, h3, h4 {{
        color: {Config.THEME_PRIMARY} !important;
        font-family: 'Georgia', serif;
    }}
    .stButton>button {{
        background-color: {Config.THEME_PRIMARY};
        color: #0B0B0B;
        border: none;
        font-weight: 700;
        border-radius: 6px;
        padding: 0.5em 1.2em;
    }}
    .stButton>button:hover {{
        background-color: #E8C860;
        color: #0B0B0B;
    }}
    div[data-testid="stMetric"] {{
        background-color: {Config.THEME_SECONDARY_BG};
        border: 1px solid {Config.THEME_PRIMARY};
        border-radius: 10px;
        padding: 14px;
    }}
    div[data-testid="stMetricValue"] {{
        color: {Config.THEME_PRIMARY};
    }}
    .app-footer {{
        text-align: center;
        color: {Config.THEME_PRIMARY};
        opacity: 0.85;
        padding-top: 30px;
        font-size: 0.85em;
        letter-spacing: 1px;
        border-top: 1px solid {Config.THEME_PRIMARY};
        margin-top: 40px;
    }}
    .header-banner {{
        background: linear-gradient(90deg, #0B0B0B 0%, #1A1A1A 60%, #0B0B0B 100%);
        border: 1px solid {Config.THEME_PRIMARY};
        border-radius: 12px;
        padding: 20px 30px;
        margin-bottom: 20px;
    }}
    thead tr th {{
        background-color: {Config.THEME_SECONDARY_BG} !important;
        color: {Config.THEME_PRIMARY} !important;
    }}
    .stDataFrame {{
        border: 1px solid {Config.THEME_PRIMARY};
        border-radius: 8px;
    }}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Cached resources
# ---------------------------------------------------------------------------
@st.cache_resource
def get_processor() -> InvoiceProcessor:
    return InvoiceProcessor(DatabaseManager())


processor = get_processor()


def refresh():
    st.cache_data.clear()


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="header-banner">
        <h1 style="margin-bottom:0;">🧾 Smart Invoice Processing &amp; Financial Document Automation System</h1>
        <p style="color:{Config.THEME_TEXT}; opacity:0.85; margin-top:4px;">
            Automated PDF extraction · Validation · Database storage · Financial reporting
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------
st.sidebar.markdown(f"### 🗂️ Navigation")
page = st.sidebar.radio(
    "Go to",
    [
        "📊 Dashboard",
        "⬆️ Upload Invoices",
        "🔍 Search & Filter",
        "📁 Manage Records",
        "📈 Reports & Export",
        "🧾 Activity Logs",
    ],
    label_visibility="collapsed",
)

st.sidebar.markdown("---")
st.sidebar.markdown(
    f"<span style='color:{Config.THEME_PRIMARY}'>Domain:</span> Python Development",
    unsafe_allow_html=True,
)
st.sidebar.markdown(
    f"<span style='color:{Config.THEME_PRIMARY}'>Difficulty:</span> Advanced",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
if page == "📊 Dashboard":
    stats = processor.get_dashboard_stats()

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total Invoices", stats["total_invoices"])
    col2.metric("Total Vendors", stats["total_vendors"])
    col3.metric("Total Invoice Amount", f"{stats['total_amount']:,.2f}")
    col4.metric("Pending Payments", f"{stats['pending_payments']:,.2f}")
    col5.metric("Validation Errors", stats["validation_errors"])

    st.markdown("### 🕒 Recently Processed Invoices")
    recent = stats["recent_invoices"]
    if recent:
        df = pd.DataFrame([inv.to_dict() for inv in recent])
        st.dataframe(
            df[["invoice_number", "vendor_name", "invoice_date", "total_amount",
                "currency", "payment_status", "validation_status"]],
            use_container_width=True,
        )
    else:
        st.info("No invoices processed yet. Upload invoices to get started.")

# ---------------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------------
elif page == "⬆️ Upload Invoices":
    st.markdown("### ⬆️ Upload Invoice(s)")
    st.write("Supports single or multiple PDF invoice uploads. Duplicate invoice numbers are auto-detected.")

    uploaded_files = st.file_uploader(
        "Choose PDF invoice file(s)", type=["pdf"], accept_multiple_files=True
    )

    if uploaded_files and st.button("Process Invoices"):
        with st.spinner("Processing invoices..."):
            tmp_dir = Path(tempfile.mkdtemp())
            saved_paths = []
            for uf in uploaded_files:
                p = tmp_dir / uf.name
                p.write_bytes(uf.getbuffer())
                saved_paths.append(p)

            results = processor.process_multiple_invoices(saved_paths)

        success_count = sum(1 for r in results if r.success)
        st.success(f"Processed {success_count} of {len(results)} invoice(s) successfully.")

        result_df = pd.DataFrame([r.to_dict() for r in results])
        st.dataframe(result_df, use_container_width=True)

# ---------------------------------------------------------------------------
# Search & Filter
# ---------------------------------------------------------------------------
elif page == "🔍 Search & Filter":
    st.markdown("### 🔍 Search & Filter Invoices")

    c1, c2, c3 = st.columns(3)
    invoice_number = c1.text_input("Invoice Number")
    vendor = c2.text_input("Vendor Name")
    payment_status = c3.selectbox("Payment Status", ["Any", "Paid", "Unpaid", "Pending", "Overdue"])

    c4, c5, c6, c7 = st.columns(4)
    date_from = c4.text_input("Date From (YYYY-MM-DD)")
    date_to = c5.text_input("Date To (YYYY-MM-DD)")
    min_amount = c6.number_input("Min Amount", value=0.0, step=1.0)
    max_amount = c7.number_input("Max Amount", value=0.0, step=1.0)

    if st.button("Search"):
        results = processor.db.search_invoices(
            invoice_number=invoice_number or None,
            vendor=vendor or None,
            date_from=date_from or None,
            date_to=date_to or None,
            payment_status=None if payment_status == "Any" else payment_status,
            min_amount=min_amount if min_amount > 0 else None,
            max_amount=max_amount if max_amount > 0 else None,
        )
        st.write(f"Found **{len(results)}** matching invoice(s).")
        if results:
            df = pd.DataFrame([inv.to_dict() for inv in results])
            st.dataframe(df, use_container_width=True)

# ---------------------------------------------------------------------------
# Manage Records
# ---------------------------------------------------------------------------
elif page == "📁 Manage Records":
    st.markdown("### 📁 Manage Invoice Records")
    invoices = processor.db.get_all_invoices()

    if not invoices:
        st.info("No records available yet.")
    else:
        options = {f"#{inv.id} — {inv.invoice_number} ({inv.vendor_name})": inv for inv in invoices}
        choice = st.selectbox("Select an invoice record", list(options.keys()))
        selected = options[choice]

        col1, col2 = st.columns(2)
        with col1:
            new_status = st.selectbox(
                "Payment Status",
                ["Unpaid", "Paid", "Pending", "Overdue"],
                index=["Unpaid", "Paid", "Pending", "Overdue"].index(selected.payment_status)
                if selected.payment_status in ["Unpaid", "Paid", "Pending", "Overdue"] else 0,
            )
            if st.button("Update Payment Status"):
                processor.db.update_invoice(selected.id, payment_status=new_status)
                st.success("Invoice updated.")
                st.rerun()

        with col2:
            if st.button("🗑️ Delete This Invoice", type="secondary"):
                processor.db.delete_invoice(selected.id)
                st.success("Invoice deleted.")
                st.rerun()

        st.markdown("#### Record Details")
        st.json(selected.to_dict())

# ---------------------------------------------------------------------------
# Reports & Export
# ---------------------------------------------------------------------------
elif page == "📈 Reports & Export":
    st.markdown("### 📈 Financial Reports & Export")
    invoices = processor.db.get_all_invoices()
    generator = ReportGenerator(invoices)

    report_choice = st.selectbox(
        "Select Report",
        [
            "Daily Invoice Report",
            "Monthly Invoice Summary",
            "Vendor-wise Report",
            "Tax Summary",
            "Outstanding Payments Report",
        ],
    )

    if report_choice == "Daily Invoice Report":
        target_date = st.text_input("Date (YYYY-MM-DD)", value="")
        df = generator.daily_report(target_date or None)
    elif report_choice == "Monthly Invoice Summary":
        year_month = st.text_input("Year-Month (YYYY-MM)", value="")
        df = generator.monthly_summary(year_month or None)
    elif report_choice == "Vendor-wise Report":
        df = generator.vendor_wise_report()
    elif report_choice == "Tax Summary":
        df = generator.tax_summary()
    else:
        df = generator.outstanding_payments()

    st.dataframe(df, use_container_width=True)

    st.markdown("#### Export Full Dataset")
    ec1, ec2, ec3 = st.columns(3)

    if ec1.button("Export as Excel (.xlsx)"):
        path = generator.export_excel()
        with open(path, "rb") as f:
            st.download_button("Download Excel Report", f, file_name=path.name)

    if ec2.button("Export as CSV"):
        path = generator.export_csv()
        with open(path, "rb") as f:
            st.download_button("Download CSV Report", f, file_name=path.name)

    if ec3.button("Export PDF Summary"):
        path = generator.export_pdf_summary()
        with open(path, "rb") as f:
            st.download_button("Download PDF Summary", f, file_name=path.name)

# ---------------------------------------------------------------------------
# Activity Logs
# ---------------------------------------------------------------------------
elif page == "🧾 Activity Logs":
    st.markdown("### 🧾 Activity Logs")
    logs = processor.db.get_recent_activity(limit=100)
    if logs:
        df = pd.DataFrame([dict(row) for row in logs])
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No activity recorded yet.")

    if Config.LOG_FILE.exists():
        with st.expander("Raw Application Log File"):
            st.text(Config.LOG_FILE.read_text(encoding="utf-8", errors="ignore")[-5000:])

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="app-footer">
        ✦ Smart Invoice Processing &amp; Financial Document Automation System ✦<br>
        Created by <b>Wajeeha Azhar</b> — Teyzix Core Internship (June Batch) · Task ID: PY-3
    </div>
    """,
    unsafe_allow_html=True,
)
