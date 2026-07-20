"""
validation/validator.py
------------------------
Implements the Data Validation rules required by the system:
    - Detect missing fields
    - Identify invalid invoice formats
    - Highlight duplicate invoice numbers
    - Verify date formats
    - Validate numeric values

Author: Wajeeha Azhar
"""

from datetime import datetime
from typing import List, Tuple

from models.invoice import Invoice
from utils.logger import get_logger

logger = get_logger("validation")

REQUIRED_FIELDS = [
    "invoice_number",
    "vendor_name",
    "invoice_date",
    "total_amount",
]

DATE_FORMATS = ["%Y-%m-%d", "%d-%m-%Y", "%m-%d-%Y", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d"]


class InvoiceValidator:
    """Validates a single Invoice object against business rules."""

    def __init__(self, existing_invoice_numbers: set = None):
        self.existing_invoice_numbers = existing_invoice_numbers or set()
        self.logger = logger

    # ------------------------------------------------------------------
    @staticmethod
    def normalize_date(value: str) -> str:
        """Try to parse a date string in several formats and return ISO format."""
        if not value:
            return ""
        for fmt in DATE_FORMATS:
            try:
                return datetime.strptime(value.strip(), fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
        return ""

    # ------------------------------------------------------------------
    def validate(self, invoice: Invoice) -> Tuple[bool, List[str]]:
        """Run all validation checks. Returns (is_valid, list_of_issues)."""
        issues: List[str] = []

        # 1. Missing fields
        for field_name in REQUIRED_FIELDS:
            if not getattr(invoice, field_name, None):
                issues.append(f"Missing required field: {field_name}")

        # 2. Invoice number format (alphanumeric, dashes/slashes allowed)
        if invoice.invoice_number and not self._is_valid_invoice_number(invoice.invoice_number):
            issues.append(f"Invalid invoice number format: '{invoice.invoice_number}'")

        # 3. Duplicate invoice numbers
        if invoice.invoice_number and invoice.invoice_number in self.existing_invoice_numbers:
            issues.append(f"Duplicate invoice number: '{invoice.invoice_number}'")

        # 4. Date format verification
        normalized_invoice_date = self.normalize_date(invoice.invoice_date)
        if invoice.invoice_date and not normalized_invoice_date:
            issues.append(f"Unrecognized invoice date format: '{invoice.invoice_date}'")
        elif normalized_invoice_date:
            invoice.invoice_date = normalized_invoice_date

        if invoice.due_date:
            normalized_due_date = self.normalize_date(invoice.due_date)
            if not normalized_due_date:
                issues.append(f"Unrecognized due date format: '{invoice.due_date}'")
            else:
                invoice.due_date = normalized_due_date

        # 5. Numeric validation
        if invoice.total_amount is None or invoice.total_amount <= 0:
            issues.append("Total amount must be a positive number")
        if invoice.tax_amount is not None and invoice.tax_amount < 0:
            issues.append("Tax amount cannot be negative")
        if invoice.tax_amount and invoice.total_amount and invoice.tax_amount > invoice.total_amount:
            issues.append("Tax amount exceeds total amount")

        is_valid = len(issues) == 0
        invoice.validation_status = "Valid" if is_valid else "Invalid"
        invoice.validation_notes = "; ".join(issues)

        if not is_valid:
            self.logger.warning(
                f"Validation failed for invoice '{invoice.invoice_number or invoice.source_file}': "
                f"{invoice.validation_notes}"
            )

        return is_valid, issues

    @staticmethod
    def _is_valid_invoice_number(value: str) -> bool:
        import re

        return bool(re.match(r"^[A-Za-z0-9][A-Za-z0-9\-\/]{1,30}$", value))
