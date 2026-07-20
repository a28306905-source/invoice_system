"""
reports/report_generator.py
-----------------------------
Handles Report Generation and Data Export:
    - Daily Invoice Report
    - Monthly Invoice Summary
    - Vendor-wise Report
    - Tax Summary
    - Outstanding Payments Report
    - Export as Excel (.xlsx) / CSV / PDF Summary

Author: Wajeeha Azhar
"""

from datetime import datetime, date
from pathlib import Path
from typing import List

import pandas as pd

from config import Config
from models.invoice import Invoice
from utils.exceptions import ReportGenerationError
from utils.logger import get_logger

logger = get_logger("reports")


class ReportGenerator:
    """Builds business reports and exports invoice data to files."""

    def __init__(self, invoices: List[Invoice]):
        self.invoices = invoices
        self.df = self._to_dataframe(invoices)

    # ------------------------------------------------------------------
    @staticmethod
    def _to_dataframe(invoices: List[Invoice]) -> pd.DataFrame:
        if not invoices:
            return pd.DataFrame(columns=[f.name for f in Invoice.__dataclass_fields__.values()])
        return pd.DataFrame([inv.to_dict() for inv in invoices])

    # ------------------------------------------------------------------
    # Report builders (return DataFrames — reusable for UI + export)
    # ------------------------------------------------------------------
    def daily_report(self, target_date: str = None) -> pd.DataFrame:
        target_date = target_date or date.today().strftime("%Y-%m-%d")
        if self.df.empty:
            return self.df
        return self.df[self.df["invoice_date"] == target_date]

    def monthly_summary(self, year_month: str = None) -> pd.DataFrame:
        if self.df.empty:
            return self.df
        year_month = year_month or datetime.now().strftime("%Y-%m")
        df = self.df.copy()
        df["year_month"] = df["invoice_date"].astype(str).str.slice(0, 7)
        monthly = df[df["year_month"] == year_month]
        if monthly.empty:
            return monthly
        summary = monthly.groupby("year_month").agg(
            invoice_count=("invoice_number", "count"),
            total_amount=("total_amount", "sum"),
            total_tax=("tax_amount", "sum"),
        ).reset_index()
        return summary

    def vendor_wise_report(self) -> pd.DataFrame:
        if self.df.empty:
            return self.df
        return self.df.groupby("vendor_name").agg(
            invoice_count=("invoice_number", "count"),
            total_amount=("total_amount", "sum"),
            total_tax=("tax_amount", "sum"),
            outstanding=("total_amount", lambda s: s[self.df.loc[s.index, "payment_status"] != "Paid"].sum()),
        ).reset_index().sort_values("total_amount", ascending=False)

    def tax_summary(self) -> pd.DataFrame:
        if self.df.empty:
            return self.df
        return self.df.groupby("currency").agg(
            total_tax_collected=("tax_amount", "sum"),
            total_invoiced=("total_amount", "sum"),
            invoice_count=("invoice_number", "count"),
        ).reset_index()

    def outstanding_payments(self) -> pd.DataFrame:
        if self.df.empty:
            return self.df
        return self.df[self.df["payment_status"] != "Paid"][
            ["invoice_number", "vendor_name", "due_date", "total_amount", "currency", "payment_status"]
        ].sort_values("due_date")

    # ------------------------------------------------------------------
    # Export functions
    # ------------------------------------------------------------------
    def export_excel(self, filename: str = None) -> Path:
        filename = filename or f"invoice_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        out_path = Config.EXPORT_DIR / filename
        try:
            with pd.ExcelWriter(out_path, engine="xlsxwriter") as writer:
                self.df.to_excel(writer, sheet_name="All Invoices", index=False)
                self.vendor_wise_report().to_excel(writer, sheet_name="Vendor-wise", index=False)
                self.tax_summary().to_excel(writer, sheet_name="Tax Summary", index=False)
                self.outstanding_payments().to_excel(writer, sheet_name="Outstanding", index=False)

                workbook = writer.book
                header_fmt = workbook.add_format({
                    "bold": True, "bg_color": "#0B0B0B", "font_color": "#D4AF37", "border": 1
                })
                for sheet in writer.sheets.values():
                    sheet.set_row(0, None, header_fmt)
            logger.info(f"Exported Excel report to {out_path}")
            return out_path
        except Exception as exc:
            raise ReportGenerationError(f"Excel export failed: {exc}") from exc

    def export_csv(self, filename: str = None) -> Path:
        filename = filename or f"invoice_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        out_path = Config.EXPORT_DIR / filename
        try:
            self.df.to_csv(out_path, index=False)
            logger.info(f"Exported CSV report to {out_path}")
            return out_path
        except Exception as exc:
            raise ReportGenerationError(f"CSV export failed: {exc}") from exc

    def export_pdf_summary(self, filename: str = None) -> Path:
        """Generate a simple branded PDF summary report (black & gold)."""
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

        filename = filename or f"summary_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        out_path = Config.EXPORT_DIR / filename

        try:
            doc = SimpleDocTemplate(str(out_path), pagesize=A4)
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                "TitleGold", parent=styles["Title"], textColor=colors.HexColor("#D4AF37")
            )
            elements = [
                Paragraph("Smart Invoice Processing & Financial Automation System", title_style),
                Paragraph("Financial Summary Report", styles["Heading2"]),
                Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles["Normal"]),
                Spacer(1, 12),
            ]

            total_invoices = len(self.df)
            total_amount = self.df["total_amount"].sum() if not self.df.empty else 0
            total_tax = self.df["tax_amount"].sum() if not self.df.empty else 0
            outstanding = self.outstanding_payments()["total_amount"].sum() if not self.df.empty else 0

            summary_data = [
                ["Metric", "Value"],
                ["Total Invoices Processed", str(total_invoices)],
                ["Total Invoice Amount", f"{total_amount:,.2f}"],
                ["Total Tax Collected", f"{total_tax:,.2f}"],
                ["Outstanding Payments", f"{outstanding:,.2f}"],
            ]
            table = Table(summary_data, colWidths=[80 * mm, 80 * mm])
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B0B0B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#D4AF37")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
            ]))
            elements.append(table)
            elements.append(Spacer(1, 20))
            elements.append(Paragraph("Created by Wajeeha Azhar", styles["Normal"]))

            doc.build(elements)
            logger.info(f"Exported PDF summary to {out_path}")
            return out_path
        except Exception as exc:
            raise ReportGenerationError(f"PDF export failed: {exc}") from exc
