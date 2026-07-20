# 🧾 Smart Invoice Processing & Financial Document Automation System

**Teyzix Core Internship (June Batch) — Task ID: PY-3**
**Domain:** Python Development · **Difficulty:** Advanced (Industry-Based)
**Created by: Wajeeha Azhar**

A production-ready Python system that automatically processes vendor invoices,
extracts key data from PDF documents, validates it, stores it in a database,
generates financial reports, and exports structured data for business analysis.

Theme: **Black & Gold** professional finance UI (Streamlit dashboard + CLI).

---

## ✨ Features

| Area | Capabilities |
|---|---|
| **Upload** | Single / multiple invoice upload, PDF-only validation, duplicate detection |
| **Extraction** | Invoice #, vendor, customer, dates, tax, total, currency, payment status |
| **Validation** | Missing fields, invalid formats, duplicate numbers, date checks, numeric checks |
| **Database** | SQLite storage with full CRUD + activity log |
| **Search/Filter** | By number, vendor, date range, status, amount range |
| **Reports** | Daily, Monthly, Vendor-wise, Tax Summary, Outstanding Payments |
| **Export** | Excel (.xlsx, multi-sheet), CSV, branded PDF summary |
| **Dashboard** | Streamlit web UI **and** a CLI dashboard |
| **Logging** | Rotating file log of uploads, processing, validation errors, exports |
| **Error Handling** | Corrupted PDFs, missing data, bad formats, DB errors, duplicates |

---

## 🗂️ Project Structure

```
invoice_system/
├── main.py                     # Streamlit dashboard (black & gold UI)
├── cli.py                      # Command-line dashboard alternative
├── invoice_processor.py        # Core orchestration engine
├── generate_sample_invoices.py # Creates sample PDF invoices for testing
├── config.py                   # Environment-based configuration
├── requirements.txt
├── .env.example
├── models/
│   └── invoice.py              # Invoice dataclass
├── extraction/
│   └── pdf_extractor.py        # PDF text + field extraction (pdfplumber/PyMuPDF)
├── validation/
│   └── validator.py            # Business validation rules
├── database/
│   └── db_manager.py           # SQLite CRUD, search, activity log
├── reports/
│   └── report_generator.py     # Reports + Excel/CSV/PDF export
├── utils/
│   ├── logger.py                # Centralized logging
│   └── exceptions.py            # Custom exception hierarchy
├── sample_invoices/             # Sample PDF invoices (generated)
├── exports/                     # Generated report exports
└── logs/                        # Application activity log
```

---

## ⚙️ Setup

```bash
# 1. Create a virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy environment config
cp .env.example .env

# 4. Generate sample invoice PDFs (optional, for testing)
python generate_sample_invoices.py
```

---

## ▶️ Running the Application

### Option A — Streamlit Dashboard (recommended)
```bash
streamlit run main.py
```
Opens a black-and-gold web dashboard with upload, search, reports, and export.

### Option B — Command-Line Interface
```bash
python cli.py upload sample_invoices/
python cli.py dashboard
python cli.py search --vendor "Alpha" --status Unpaid
python cli.py report vendor
python cli.py export excel
```

---

## 🗄️ Database Schema

**invoices**
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | Auto-increment |
| invoice_number | TEXT | UNIQUE, required |
| vendor_name | TEXT | |
| customer_name | TEXT | |
| invoice_date | TEXT | ISO format (YYYY-MM-DD) |
| due_date | TEXT | ISO format |
| tax_amount | REAL | |
| total_amount | REAL | |
| currency | TEXT | Default USD |
| payment_status | TEXT | Unpaid / Paid / Pending / Overdue |
| source_file | TEXT | Original PDF filename |
| processing_date | TEXT | Timestamp processed |
| validation_status | TEXT | Valid / Invalid |
| validation_notes | TEXT | Issue details, if any |

**activity_log**
| Column | Type |
|---|---|
| id | INTEGER PK |
| event_type | TEXT |
| message | TEXT |
| created_at | TEXT |

---

## 🧪 Testing With Sample Data

`generate_sample_invoices.py` creates 5 realistic invoice PDFs plus one
intentionally corrupted file, so you can see both the success path and the
graceful error-handling path in one batch upload.

---

## 🏗️ Architecture Notes

- **OOP design**: `PDFExtractor`, `InvoiceValidator`, `DatabaseManager`,
  `ReportGenerator`, and `InvoiceProcessor` are independent, testable classes.
- **Config via environment variables** (`config.py` + `.env`), no hardcoded paths.
- **Custom exception hierarchy** (`utils/exceptions.py`) for precise error handling.
- **Centralized rotating logger** (`utils/logger.py`) shared by every module.
- Storage layer is abstracted behind `DatabaseManager` so swapping SQLite for
  PostgreSQL/MySQL only requires changing the connection logic.

---

## 👩‍💻 Author

**Wajeeha Azhar**
Teyzix Core Internship — June Batch — Task PY-3
