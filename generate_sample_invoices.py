"""
generate_sample_invoices.py
------------------------------
Utility script that generates a handful of realistic sample invoice
PDFs (with intentional variety, including one invalid/corrupted-style
case) into sample_invoices/, so the system can be tested end-to-end
without needing real vendor data.

Run:
    python generate_sample_invoices.py

Author: Wajeeha Azhar
"""

from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from config import Config

Config.SAMPLE_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_INVOICES = [
    dict(invoice_number="INV-2026-001", vendor="Alpha Office Supplies Ltd.",
         customer="Teyzix Core Pvt. Ltd.", invoice_date="2026-07-01", due_date="2026-07-15",
         tax=45.00, total=545.00, currency="USD", status="Unpaid"),
    dict(invoice_number="INV-2026-002", vendor="Blue Ridge IT Services",
         customer="Teyzix Core Pvt. Ltd.", invoice_date="2026-07-02", due_date="2026-07-20",
         tax=120.00, total=1520.00, currency="USD", status="Paid"),
    dict(invoice_number="INV-2026-003", vendor="Crescent Logistics",
         customer="Teyzix Core Pvt. Ltd.", invoice_date="2026-07-03", due_date="2026-07-18",
         tax=30.50, total=430.50, currency="USD", status="Pending"),
    dict(invoice_number="INV-2026-004", vendor="Alpha Office Supplies Ltd.",
         customer="Teyzix Core Pvt. Ltd.", invoice_date="2026-07-05", due_date="2026-07-25",
         tax=15.00, total=215.00, currency="USD", status="Overdue"),
    dict(invoice_number="INV-2026-005", vendor="Delta Marketing Group",
         customer="Teyzix Core Pvt. Ltd.", invoice_date="2026-07-06", due_date="2026-07-21",
         tax=80.00, total=980.00, currency="USD", status="Unpaid"),
]


def build_invoice_pdf(data: dict, out_path: Path):
    doc = SimpleDocTemplate(str(out_path), pagesize=A4)
    styles = getSampleStyleSheet()
    gold_title = ParagraphStyle("GoldTitle", parent=styles["Title"], textColor=colors.HexColor("#B8860B"))

    elements = [
        Paragraph(data["vendor"], gold_title),
        Paragraph("INVOICE", styles["Heading2"]),
        Spacer(1, 10),
        Paragraph(f"Invoice No: {data['invoice_number']}", styles["Normal"]),
        Paragraph(f"Vendor Name: {data['vendor']}", styles["Normal"]),
        Paragraph(f"Customer Name: {data['customer']}", styles["Normal"]),
        Paragraph(f"Invoice Date: {data['invoice_date']}", styles["Normal"]),
        Paragraph(f"Due Date: {data['due_date']}", styles["Normal"]),
        Paragraph(f"Payment Status: {data['status']}", styles["Normal"]),
        Spacer(1, 14),
    ]

    table_data = [
        ["Description", "Qty", "Unit Price", "Amount"],
        ["Professional Services / Goods", "1", f"{data['total'] - data['tax']:.2f}", f"{data['total'] - data['tax']:.2f}"],
        ["", "", "Tax Amount:", f"{data['tax']:.2f}"],
        ["", "", "Total Amount:", f"{data['currency']} {data['total']:.2f}"],
    ]
    table = Table(table_data, colWidths=[70 * mm, 20 * mm, 40 * mm, 40 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B0B0B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#D4AF37")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 20))
    elements.append(Paragraph("Thank you for your business.", styles["Normal"]))

    doc.build(elements)


def main():
    for data in SAMPLE_INVOICES:
        out_path = Config.SAMPLE_DIR / f"{data['invoice_number']}.pdf"
        build_invoice_pdf(data, out_path)
        print(f"Generated: {out_path}")

    # Also create one intentionally corrupted file to exercise error handling
    corrupted_path = Config.SAMPLE_DIR / "CORRUPTED_SAMPLE.pdf"
    corrupted_path.write_bytes(b"%PDF-1.4 this is not a real pdf stream")
    print(f"Generated (intentionally corrupted): {corrupted_path}")


if __name__ == "__main__":
    main()
