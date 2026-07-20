"""
extraction/pdf_extractor.py
----------------------------
Handles PDF Processing and Automated Data Extraction.

Uses pdfplumber (with a PyMuPDF fallback) to pull raw text out of an
invoice PDF, then applies a set of regular-expression patterns to
locate the key business fields: invoice number, vendor, customer,
dates, tax, total, currency, and payment status.

The extractor is intentionally pattern-based and tolerant of varied
invoice layouts (label variations, different date formats, currency
symbols) so it can process real-world, non-uniform invoices.

Author: Wajeeha Azhar
"""

import re
from pathlib import Path
from typing import Optional

from models.invoice import Invoice
from utils.exceptions import CorruptedPDFError, DataExtractionError
from utils.logger import get_logger

logger = get_logger("extraction")

try:
    import pdfplumber
except ImportError:  # pragma: no cover
    pdfplumber = None

try:
    import fitz  # PyMuPDF
except ImportError:  # pragma: no cover
    fitz = None


# ---------------------------------------------------------------------------
# Regex patterns for each field. Multiple alternative labels are supported
# to handle differing invoice templates.
# ---------------------------------------------------------------------------
PATTERNS = {
    "invoice_number": r"(?:Invoice\s*(?:No\.?|Number|#)\s*[:\-]?\s*)([A-Za-z0-9\-\/]+)",
    "vendor_name": r"(?:Vendor|Supplier|From|Seller)\s*(?:Name)?\s*[:\-]\s*(.+)",
    "customer_name": r"(?:Customer|Bill\s*To|Client|To)\s*(?:Name)?\s*[:\-]\s*(.+)",
    "invoice_date": r"(?:Invoice\s*Date|Date\s*of\s*Issue|Date)\s*[:\-]\s*([0-9]{1,4}[\-\/\.][0-9]{1,2}[\-\/\.][0-9]{1,4})",
    "due_date": r"(?:Due\s*Date|Payment\s*Due)\s*[:\-]\s*([0-9]{1,4}[\-\/\.][0-9]{1,2}[\-\/\.][0-9]{1,4})",
    "tax_amount": r"(?:Tax|VAT|GST)\s*(?:Amount)?\s*[:\-]\s*([A-Za-z]{0,3}\s?[\d,]+\.?\d*)",
    "total_amount": r"(?:Total\s*Amount|Grand\s*Total|Total\s*Due|Total)\s*[:\-]\s*([A-Za-z]{0,3}\s?[\d,]+\.?\d*)",
    "currency": r"\b(USD|EUR|GBP|PKR|INR|AED|CAD|AUD)\b",
    "payment_status": r"(?:Payment\s*Status|Status)\s*[:\-]\s*(Paid|Unpaid|Pending|Overdue)",
}


class PDFExtractor:
    """Extracts structured invoice data from a PDF file."""

    def __init__(self):
        self.logger = logger

    # ------------------------------------------------------------------
    # Text extraction
    # ------------------------------------------------------------------
    def extract_text(self, file_path: Path) -> str:
        """Extract raw text from a PDF, trying pdfplumber then PyMuPDF."""
        file_path = Path(file_path)
        if not file_path.exists():
            raise CorruptedPDFError(f"File not found: {file_path}")

        text = ""
        try:
            if pdfplumber is not None:
                with pdfplumber.open(file_path) as pdf:
                    for page in pdf.pages:
                        page_text = page.extract_text() or ""
                        text += page_text + "\n"
        except Exception as exc:
            self.logger.warning(f"pdfplumber failed on {file_path.name}: {exc}")

        if not text.strip() and fitz is not None:
            try:
                with fitz.open(file_path) as doc:
                    for page in doc:
                        text += page.get_text() + "\n"
            except Exception as exc:
                raise CorruptedPDFError(
                    f"Unable to read PDF '{file_path.name}': {exc}"
                ) from exc

        if not text.strip():
            raise CorruptedPDFError(
                f"'{file_path.name}' produced no extractable text "
                f"(it may be corrupted, empty, or a scanned image without OCR)."
            )

        return text

    # ------------------------------------------------------------------
    # Field extraction
    # ------------------------------------------------------------------
    @staticmethod
    def _search(pattern: str, text: str) -> Optional[str]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return None

    @staticmethod
    def _clean_amount(raw: Optional[str]) -> float:
        if not raw:
            return 0.0
        cleaned = re.sub(r"[^\d.]", "", raw.replace(",", ""))
        try:
            return float(cleaned) if cleaned else 0.0
        except ValueError:
            return 0.0

    def extract_fields(self, text: str, source_file: str = "") -> Invoice:
        """Run all field patterns against the extracted text."""
        invoice = Invoice(source_file=source_file)

        invoice.invoice_number = self._search(PATTERNS["invoice_number"], text) or ""
        invoice.vendor_name = self._first_line(self._search(PATTERNS["vendor_name"], text))
        invoice.customer_name = self._first_line(self._search(PATTERNS["customer_name"], text))
        invoice.invoice_date = self._search(PATTERNS["invoice_date"], text) or ""
        invoice.due_date = self._search(PATTERNS["due_date"], text) or ""
        invoice.tax_amount = self._clean_amount(self._search(PATTERNS["tax_amount"], text))
        invoice.total_amount = self._clean_amount(self._search(PATTERNS["total_amount"], text))
        invoice.currency = self._search(PATTERNS["currency"], text) or "USD"
        invoice.payment_status = self._search(PATTERNS["payment_status"], text) or "Unpaid"

        if not invoice.invoice_number and not invoice.total_amount:
            raise DataExtractionError(
                f"Could not extract minimum required fields (invoice number / total) "
                f"from '{source_file}'."
            )

        return invoice

    @staticmethod
    def _first_line(value: Optional[str]) -> str:
        if not value:
            return ""
        return value.splitlines()[0].strip()

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------
    def process(self, file_path: Path) -> Invoice:
        """Extract text then structured fields from a single PDF invoice."""
        file_path = Path(file_path)
        self.logger.info(f"Processing invoice file: {file_path.name}")
        text = self.extract_text(file_path)
        invoice = self.extract_fields(text, source_file=file_path.name)
        self.logger.info(
            f"Extracted invoice {invoice.invoice_number or 'UNKNOWN'} "
            f"from {file_path.name}"
        )
        return invoice
