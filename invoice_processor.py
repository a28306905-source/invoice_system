"""
invoice_processor.py
----------------------
The InvoiceProcessor class is the central orchestrator of the system.
It wires together PDF extraction, validation, and database storage,
and implements:
    - Single & multiple invoice upload handling
    - File format validation
    - Duplicate detection
    - Graceful exception handling for every failure mode

Author: Wajeeha Azhar
"""

from pathlib import Path
from typing import List, Dict

from config import Config
from database.db_manager import DatabaseManager
from extraction.pdf_extractor import PDFExtractor
from models.invoice import Invoice
from utils.exceptions import (
    CorruptedPDFError,
    DataExtractionError,
    DuplicateInvoiceError,
    InvalidFileFormatError,
    InvoiceSystemError,
)
from utils.logger import get_logger
from validation.validator import InvoiceValidator

logger = get_logger("processor")

ALLOWED_EXTENSIONS = {".pdf"}


class ProcessingResult:
    """Simple result container for a single file's processing outcome."""

    def __init__(self, filename: str):
        self.filename = filename
        self.success = False
        self.invoice: Invoice = None
        self.error: str = ""
        self.validation_issues: List[str] = []

    def to_dict(self) -> Dict:
        return {
            "filename": self.filename,
            "success": self.success,
            "invoice_number": self.invoice.invoice_number if self.invoice else "",
            "error": self.error,
            "validation_issues": "; ".join(self.validation_issues),
        }


class InvoiceProcessor:
    """Orchestrates the end-to-end invoice processing pipeline."""

    def __init__(self, db: DatabaseManager = None):
        self.db = db or DatabaseManager()
        self.extractor = PDFExtractor()
        self.logger = logger

    # ------------------------------------------------------------------
    @staticmethod
    def validate_file_format(file_path: Path) -> None:
        file_path = Path(file_path)
        if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
            raise InvalidFileFormatError(
                f"Unsupported file format '{file_path.suffix}'. Only PDF files are accepted."
            )
        if not file_path.exists() or file_path.stat().st_size == 0:
            raise InvalidFileFormatError(f"File '{file_path.name}' is missing or empty.")

    # ------------------------------------------------------------------
    def process_single_invoice(self, file_path: Path) -> ProcessingResult:
        """Process one PDF invoice end-to-end: extract, validate, store."""
        file_path = Path(file_path)
        result = ProcessingResult(file_path.name)

        try:
            self.validate_file_format(file_path)

            invoice = self.extractor.process(file_path)

            existing_numbers = self.db.get_existing_invoice_numbers()
            validator = InvoiceValidator(existing_invoice_numbers=existing_numbers)
            is_valid, issues = validator.validate(invoice)
            result.validation_issues = issues

            if invoice.invoice_number in existing_numbers:
                raise DuplicateInvoiceError(
                    f"Invoice number '{invoice.invoice_number}' already exists in the database."
                )

            invoice.id = self.db.insert_invoice(invoice)
            result.invoice = invoice
            result.success = True
            self.db.log_activity(
                "PROCESS_SUCCESS", f"Processed {file_path.name} -> {invoice.invoice_number}"
            )
            self.logger.info(f"Successfully processed and stored: {file_path.name}")

        except (CorruptedPDFError, InvalidFileFormatError, DataExtractionError,
                DuplicateInvoiceError, InvoiceSystemError) as exc:
            result.error = str(exc)
            self.db.log_activity("PROCESS_FAILED", f"{file_path.name}: {exc}")
            self.logger.error(f"Failed to process {file_path.name}: {exc}")

        except Exception as exc:  # noqa: BLE001 - final safety net
            result.error = f"Unexpected error: {exc}"
            self.db.log_activity("PROCESS_FAILED", f"{file_path.name}: unexpected error: {exc}")
            self.logger.exception(f"Unexpected error processing {file_path.name}")

        return result

    # ------------------------------------------------------------------
    def process_multiple_invoices(self, file_paths: List[Path]) -> List[ProcessingResult]:
        """Process a batch of PDF invoices, continuing past individual failures."""
        results = []
        for file_path in file_paths:
            results.append(self.process_single_invoice(file_path))
        succeeded = sum(1 for r in results if r.success)
        self.logger.info(f"Batch complete: {succeeded}/{len(results)} invoices processed successfully.")
        return results

    # ------------------------------------------------------------------
    def get_dashboard_stats(self) -> Dict:
        """Aggregate stats for the dashboard view."""
        invoices = self.db.get_all_invoices()
        total_invoices = len(invoices)
        total_vendors = len({inv.vendor_name for inv in invoices if inv.vendor_name})
        total_amount = sum(inv.total_amount for inv in invoices)
        pending_payments = sum(
            inv.total_amount for inv in invoices if inv.payment_status != "Paid"
        )
        validation_errors = sum(1 for inv in invoices if inv.validation_status == "Invalid")
        recent = invoices[:10]

        return {
            "total_invoices": total_invoices,
            "total_vendors": total_vendors,
            "total_amount": total_amount,
            "pending_payments": pending_payments,
            "validation_errors": validation_errors,
            "recent_invoices": recent,
        }
