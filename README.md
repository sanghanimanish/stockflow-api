# StockFlow — Inventory Management API

A portfolio project demonstrating transactional inventory management in Python. The responsive web dashboard consumes a documented REST API; SQLite persists products and an append-only stock movement history. Built as an AI-assisted learning project for Manish Sanghani.

## Features

- Product creation with unique, case-normalized SKUs and integer-paise pricing.
- Search by name, SKU or category; low-stock filtering.
- Stock IN and OUT transactions; rejects overselling without changing the ledger.
- Inventory dashboard: product count, stock units, value and reorder alerts.
- Recent stock ledger, including opening stock and notes.
- OpenAPI / Swagger UI, automated API tests and GitHub Actions workflow.

## Architecture

```mermaid
flowchart LR
    UI[Browser dashboard] --> API[FastAPI routes]
    API --> V[Pydantic validation]
    V --> DB[(SQLite: products and movements)]
    DB --> API
    API --> UI
```

Stock movements use `BEGIN IMMEDIATE` to serialize updates. A product balance and movement record are committed together, or both are rolled back. Prices are stored as integer paise rather than floating point rupees.

## Run locally

Python 3.11+ recommended. From this repository:

```bash
python -m venv .venv
```

Windows PowerShell: `.venv\Scripts\Activate.ps1`  
macOS/Linux: `source .venv/bin/activate`

```bash
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- Dashboard: http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs
- Database: `stockflow.sqlite3` created automatically (override via `STOCKFLOW_DB`).

### Demo walkthrough

1. Add a product: SKU TS-01, Cotton T-shirt, Clothing, ₹499, opening stock 10, reorder level 3.
2. Record an OUT movement of 8. Stock becomes 2 and low stock is flagged.
3. Attempt an OUT movement of 3. The request is rejected and stock stays 2.
4. Record IN of 5; view the ledger and updated dashboard.

### API

| Method | Route | Purpose |
| --- | --- | --- |
| GET | /api/health | Health check |
| GET | /api/products?q=shirt&low_stock=true | Search/filter |
| POST | /api/products | Create product |
| POST | /api/products/{id}/movements | Stock in/out |
| GET | /api/movements?product_id=1 | Ledger |
| GET | /api/dashboard | Inventory totals |

Example POST product body:

```json
{"sku":"TS-01","name":"Cotton T-shirt","category":"Clothing","price_paise":49900,"initial_stock":10,"reorder_level":3}
```

Example POST movement body:

```json
{"kind":"OUT","quantity":2,"note":"Customer order"}
```

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests use temporary databases. CI is configured to run on Python 3.11 and 3.12.

## Scope and next steps

This is a **local demo**, not a secured multi-user production inventory system. It has no authentication, roles, billing, purchase-order workflow or production deployment. Before exposing it to the internet, add authentication and authorization, TLS, backup/recovery, pagination and operational monitoring. SQLite is appropriate for this small demo; consider PostgreSQL and migrations for larger deployments.

## Learning points

- Python functions, classes, type hints, context managers and exception handling
- REST endpoints and Pydantic validation
- SQL transactions and integrity constraints
- Browser fetch API, automated tests and CI

See [Gujarati study guide](STUDY_GUIDE_GU.md) for a code walkthrough.
