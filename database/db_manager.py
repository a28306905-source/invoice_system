"""
database/db_manager.py
------------------------
Handles all Database Management responsibilities:
    - Schema creation
    - Insert / update / delete invoice records
    - Search & filtering (by number, vendor, date, status, amount)
    - Duplicate detection support
    - Activity log persistence

Uses SQLite via the standard library sqlite3 module, wrapped behind a
clean OOP interface so the storage engine can be swapped later
(e.g. for PostgreSQL/MySQL) without touching calling code.

Author: Wajeeha Azhar
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import List, Optional

from config import Config
from models.invoice import Invoice
from utils.exceptions import DatabaseError, DuplicateInvoiceError
from utils.logger import get_logger

logger = get_logger("database")

SCHEMA = """
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_number TEXT NOT NULL,
    vendor_name TEXT,
    customer_name TEXT,
    invoice_date TEXT,
    due_date TEXT,
    tax_amount REAL DEFAULT 0,
    total_amount REAL DEFAULT 0,
    currency TEXT DEFAULT 'USD',
    payment_status TEXT DEFAULT 'Unpaid',
    source_file TEXT,
    processing_date TEXT,
    validation_status TEXT DEFAULT 'Pending',
    validation_notes TEXT,
    UNIQUE(invoice_number)
);

CREATE TABLE IF NOT EXISTS activity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT,
    message TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


class DatabaseManager:
    """SQLite-backed persistence layer for invoice records."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = Path(db_path) if db_path else Config.DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_schema()

    # ------------------------------------------------------------------
    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _initialize_schema(self):
        try:
            with self._connect() as conn:
                conn.executescript(SCHEMA)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to initialize database schema: {exc}") from exc

    # ------------------------------------------------------------------
    # CRUD operations
    # ------------------------------------------------------------------
    def insert_invoice(self, invoice: Invoice) -> int:
        try:
            with self._connect() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO invoices (
                        invoice_number, vendor_name, customer_name, invoice_date,
                        due_date, tax_amount, total_amount, currency, payment_status,
                        source_file, processing_date, validation_status, validation_notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        invoice.invoice_number, invoice.vendor_name, invoice.customer_name,
                        invoice.invoice_date, invoice.due_date, invoice.tax_amount,
                        invoice.total_amount, invoice.currency, invoice.payment_status,
                        invoice.source_file, invoice.processing_date,
                        invoice.validation_status, invoice.validation_notes,
                    ),
                )
                new_id = cursor.lastrowid
            self.log_activity("INSERT", f"Inserted invoice {invoice.invoice_number}")
            return new_id
        except sqlite3.IntegrityError as exc:
            raise DuplicateInvoiceError(
                f"Invoice number '{invoice.invoice_number}' already exists."
            ) from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to insert invoice: {exc}") from exc

    def update_invoice(self, invoice_id: int, **fields) -> bool:
        if not fields:
            return False
        columns = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [invoice_id]
        try:
            with self._connect() as conn:
                cursor = conn.execute(
                    f"UPDATE invoices SET {columns} WHERE id = ?", values
                )
                updated = cursor.rowcount > 0
            self.log_activity("UPDATE", f"Updated invoice id={invoice_id}")
            return updated
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to update invoice {invoice_id}: {exc}") from exc

    def delete_invoice(self, invoice_id: int) -> bool:
        try:
            with self._connect() as conn:
                cursor = conn.execute("DELETE FROM invoices WHERE id = ?", (invoice_id,))
                deleted = cursor.rowcount > 0
            self.log_activity("DELETE", f"Deleted invoice id={invoice_id}")
            return deleted
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to delete invoice {invoice_id}: {exc}") from exc

    # ------------------------------------------------------------------
    # Search & filtering
    # ------------------------------------------------------------------
    def get_all_invoices(self) -> List[Invoice]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM invoices ORDER BY id DESC").fetchall()
            return [Invoice.from_row(r) for r in rows]

    def get_existing_invoice_numbers(self) -> set:
        with self._connect() as conn:
            rows = conn.execute("SELECT invoice_number FROM invoices").fetchall()
            return {r["invoice_number"] for r in rows}

    def search_invoices(
        self,
        invoice_number: str = None,
        vendor: str = None,
        date_from: str = None,
        date_to: str = None,
        payment_status: str = None,
        min_amount: float = None,
        max_amount: float = None,
    ) -> List[Invoice]:
        query = "SELECT * FROM invoices WHERE 1=1"
        params = []

        if invoice_number:
            query += " AND invoice_number LIKE ?"
            params.append(f"%{invoice_number}%")
        if vendor:
            query += " AND vendor_name LIKE ?"
            params.append(f"%{vendor}%")
        if date_from:
            query += " AND invoice_date >= ?"
            params.append(date_from)
        if date_to:
            query += " AND invoice_date <= ?"
            params.append(date_to)
        if payment_status:
            query += " AND payment_status = ?"
            params.append(payment_status)
        if min_amount is not None:
            query += " AND total_amount >= ?"
            params.append(min_amount)
        if max_amount is not None:
            query += " AND total_amount <= ?"
            params.append(max_amount)

        query += " ORDER BY id DESC"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [Invoice.from_row(r) for r in rows]

    # ------------------------------------------------------------------
    # Activity log
    # ------------------------------------------------------------------
    def log_activity(self, event_type: str, message: str):
        try:
            with self._connect() as conn:
                conn.execute(
                    "INSERT INTO activity_log (event_type, message) VALUES (?, ?)",
                    (event_type, message),
                )
        except sqlite3.Error as exc:
            logger.error(f"Failed to write activity log: {exc}")

    def get_recent_activity(self, limit: int = 20) -> List[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute(
                "SELECT * FROM activity_log ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
