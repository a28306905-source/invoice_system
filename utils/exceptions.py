"""
utils/exceptions.py
--------------------
Custom exception hierarchy so callers can catch specific, meaningful
errors instead of generic Exception objects.

Author: Wajeeha Azhar
"""


class InvoiceSystemError(Exception):
    """Base class for all application-specific errors."""


class CorruptedPDFError(InvoiceSystemError):
    """Raised when a PDF file cannot be opened or parsed."""


class InvalidFileFormatError(InvoiceSystemError):
    """Raised when an uploaded file is not a supported format."""


class DataExtractionError(InvoiceSystemError):
    """Raised when required invoice fields cannot be extracted."""


class ValidationError(InvoiceSystemError):
    """Raised when extracted invoice data fails validation rules."""


class DuplicateInvoiceError(InvoiceSystemError):
    """Raised when an invoice number already exists in the database."""


class DatabaseError(InvoiceSystemError):
    """Raised when a database operation fails."""


class ReportGenerationError(InvoiceSystemError):
    """Raised when report/export generation fails."""
