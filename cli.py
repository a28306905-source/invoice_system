"""
cli.py
-------
Command-line interface for the Smart Invoice Processing & Financial
Document Automation System — a lightweight alternative to the
Streamlit dashboard (main.py) for environments without a browser.

Usage:
    python cli.py upload <file_or_folder>
    python cli.py dashboard
    python cli.py search --vendor "Alpha" --status Unpaid
    python cli.py report vendor
    python cli.py export excel|csv|pdf

Author: Wajeeha Azhar
"""

import argparse
import sys
from pathlib import Path

from database.db_manager import DatabaseManager
from invoice_processor import InvoiceProcessor
from reports.report_generator import ReportGenerator

GOLD = "\033[93m"
RESET = "\033[0m"
BOLD = "\033[1m"


def banner():
    print(f"{GOLD}{BOLD}")
    print("=" * 70)
    print(" SMART INVOICE PROCESSING & FINANCIAL DOCUMENT AUTOMATION SYSTEM")
    print(" Created by Wajeeha Azhar | Teyzix Core Internship (June Batch)")
    print("=" * 70)
    print(RESET)


def cmd_upload(args, processor: InvoiceProcessor):
    path = Path(args.path)
    files = [path] if path.is_file() else sorted(path.glob("*.pdf"))
    if not files:
        print("No PDF files found.")
        return
    results = processor.process_multiple_invoices(files)
    for r in results:
        status = f"{GOLD}SUCCESS{RESET}" if r.success else "FAILED"
        detail = r.invoice.invoice_number if r.success else r.error
        print(f"  [{status}] {r.filename} -> {detail}")
    ok = sum(1 for r in results if r.success)
    print(f"\n{ok}/{len(results)} invoice(s) processed successfully.")


def cmd_dashboard(args, processor: InvoiceProcessor):
    stats = processor.get_dashboard_stats()
    print(f"{GOLD}Total Invoices:{RESET}      {stats['total_invoices']}")
    print(f"{GOLD}Total Vendors:{RESET}       {stats['total_vendors']}")
    print(f"{GOLD}Total Amount:{RESET}        {stats['total_amount']:,.2f}")
    print(f"{GOLD}Pending Payments:{RESET}    {stats['pending_payments']:,.2f}")
    print(f"{GOLD}Validation Errors:{RESET}   {stats['validation_errors']}")
    print(f"\n{GOLD}Recently Processed:{RESET}")
    for inv in stats["recent_invoices"]:
        print(f"  {inv.invoice_number:15s} {inv.vendor_name:25s} {inv.total_amount:>10.2f} {inv.currency} [{inv.payment_status}]")


def cmd_search(args, processor: InvoiceProcessor):
    results = processor.db.search_invoices(
        invoice_number=args.number,
        vendor=args.vendor,
        date_from=args.date_from,
        date_to=args.date_to,
        payment_status=args.status,
        min_amount=args.min_amount,
        max_amount=args.max_amount,
    )
    print(f"Found {len(results)} invoice(s):\n")
    for inv in results:
        print(f"  {inv.invoice_number:15s} {inv.vendor_name:25s} {inv.total_amount:>10.2f} {inv.currency} [{inv.payment_status}]")


def cmd_report(args, processor: InvoiceProcessor):
    invoices = processor.db.get_all_invoices()
    gen = ReportGenerator(invoices)
    mapping = {
        "daily": gen.daily_report,
        "monthly": gen.monthly_summary,
        "vendor": gen.vendor_wise_report,
        "tax": gen.tax_summary,
        "outstanding": gen.outstanding_payments,
    }
    df = mapping[args.type]()
    print(df.to_string(index=False) if not df.empty else "No data available.")


def cmd_export(args, processor: InvoiceProcessor):
    invoices = processor.db.get_all_invoices()
    gen = ReportGenerator(invoices)
    if args.format == "excel":
        path = gen.export_excel()
    elif args.format == "csv":
        path = gen.export_csv()
    else:
        path = gen.export_pdf_summary()
    print(f"Exported: {path}")


def main():
    parser = argparse.ArgumentParser(description="Smart Invoice Processing System CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_upload = sub.add_parser("upload", help="Upload a single invoice file or a folder of PDFs")
    p_upload.add_argument("path")

    sub.add_parser("dashboard", help="Show dashboard statistics")

    p_search = sub.add_parser("search", help="Search & filter invoices")
    p_search.add_argument("--number")
    p_search.add_argument("--vendor")
    p_search.add_argument("--date-from", dest="date_from")
    p_search.add_argument("--date-to", dest="date_to")
    p_search.add_argument("--status")
    p_search.add_argument("--min-amount", dest="min_amount", type=float)
    p_search.add_argument("--max-amount", dest="max_amount", type=float)

    p_report = sub.add_parser("report", help="Generate a report")
    p_report.add_argument("type", choices=["daily", "monthly", "vendor", "tax", "outstanding"])

    p_export = sub.add_parser("export", help="Export all data")
    p_export.add_argument("format", choices=["excel", "csv", "pdf"])

    args = parser.parse_args()
    banner()

    processor = InvoiceProcessor(DatabaseManager())
    commands = {
        "upload": cmd_upload,
        "dashboard": cmd_dashboard,
        "search": cmd_search,
        "report": cmd_report,
        "export": cmd_export,
    }
    commands[args.command](args, processor)


if __name__ == "__main__":
    sys.exit(main())
