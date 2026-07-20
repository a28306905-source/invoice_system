"""
models/invoice.py
------------------
Data model representing a single invoice record, used consistently
across extraction, validation, database, and reporting layers.

Author: Wajeeha Azhar
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


@dataclass
class Invoice:
    """Represents one invoice and all fields tracked by the system."""

    invoice_number: str = ""
    vendor_name: str = ""
    customer_name: str = ""
    invoice_date: str = ""
    due_date: str = ""
    tax_amount: float = 0.0
    total_amount: float = 0.0
    currency: str = "USD"
    payment_status: str = "Unpaid"

    # System-managed metadata
    source_file: str = ""
    processing_date: str = field(
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    validation_status: str = "Pending"
    validation_notes: str = ""
    id: Optional[int] = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_row(cls, row: dict) -> "Invoice":
        """Build an Invoice from a sqlite3.Row / dict-like DB record."""
        return cls(**{k: row[k] for k in row.keys() if k in cls.__dataclass_fields__})
