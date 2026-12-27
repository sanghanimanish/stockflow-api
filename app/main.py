"""Inventory API with an auditable and transactional stock ledger."""
import os
import sqlite3
from contextlib import contextmanager, asynccontextmanager, closing
from pathlib import Path
from typing import Literal, Annotated
from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints

STATIC = Path(__file__).parent / "static"
SKU = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9_-]{2,40}$")]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]

class ProductCreate(BaseModel):
    sku: SKU
    name: Name
    category: Name
    price_paise: int = Field(ge=0, le=100_000_000, strict=True)
    reorder_level: int = Field(default=5, ge=0, le=1_000_000, strict=True)
    initial_stock: int = Field(default=0, ge=0, le=1_000_000, strict=True)

class Movement(BaseModel):
    kind: Literal["IN", "OUT"]
    quantity: int = Field(gt=0, le=1_000_000, strict=True)
    note: str = Field(default="", max_length=200)

def create_app(db_path: str | Path | None = None) -> FastAPI:
    db = Path(db_path or os.getenv("STOCKFLOW_DB", "stockflow.sqlite3"))

    @contextmanager
    def connect():
        with closing(sqlite3.connect(db, timeout=5)) as conn, conn:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            yield conn

    def init():
        db.parent.mkdir(parents=True, exist_ok=True)
        with connect() as conn:
            conn.executescript("""
              CREATE TABLE IF NOT EXISTS products(
                id INTEGER PRIMARY KEY, sku TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL, category TEXT NOT NULL,
                price_paise INTEGER NOT NULL CHECK(price_paise>=0),
                reorder_level INTEGER NOT NULL CHECK(reorder_level>=0),
                stock INTEGER NOT NULL CHECK(stock>=0));
              CREATE TABLE IF NOT EXISTS movements(
                id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(id),
                kind TEXT NOT NULL CHECK(kind IN ('IN','OUT')),
                quantity INTEGER NOT NULL CHECK(quantity>0), note TEXT NOT NULL,
                created_at TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')));
              CREATE INDEX IF NOT EXISTS movements_product ON movements(product_id, id);
            """)

    @asynccontextmanager
    async def lifespan(_):
        init()
        yield

    app = FastAPI(title="StockFlow Inventory API", version="1.0.0", lifespan=lifespan)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/products")
    def products(q: str = Query(default="", max_length=100), low_stock: bool = False):
        with connect() as conn:
            return [dict(r) for r in conn.execute("""
                SELECT * FROM products
                WHERE (instr(lower(name), lower(?))>0 OR instr(lower(sku), lower(?))>0
                 OR instr(lower(category), lower(?))>0)
                 AND (?=0 OR stock<=reorder_level)
                ORDER BY name, id LIMIT 500
            """, (q, q, q, low_stock))]

    @app.post("/api/products", status_code=201)
    def add_product(p: ProductCreate):
        try:
            with connect() as conn:
                cur = conn.execute("""INSERT INTO products
                    (sku,name,category,price_paise,reorder_level,stock)
                    VALUES(?,?,?,?,?,?)""",
                    (p.sku.upper(), p.name, p.category, p.price_paise, p.reorder_level, p.initial_stock))
                pid = cur.lastrowid
                if p.initial_stock:
                    conn.execute("INSERT INTO movements(product_id,kind,quantity,note) VALUES(?,?,?,?)",
                                 (pid,"IN",p.initial_stock,"Opening stock"))
                return dict(conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone())
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409, "SKU already exists.") from exc

    @app.post("/api/products/{pid}/movements", status_code=201)
    def move(pid: int, m: Movement):
        with connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
            if not row:
                raise HTTPException(404, "Product not found.")
            new_stock = row["stock"] + (m.quantity if m.kind == "IN" else -m.quantity)
            if new_stock < 0:
                raise HTTPException(409, "Insufficient stock; no movement recorded.")
            conn.execute("UPDATE products SET stock=? WHERE id=?", (new_stock, pid))
            conn.execute("INSERT INTO movements(product_id,kind,quantity,note) VALUES(?,?,?,?)",
                         (pid,m.kind,m.quantity,m.note.strip()))
            return dict(conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone())

    @app.get("/api/movements")
    def movement_history(product_id: int | None = None, limit: int = Query(50, ge=1, le=200)):
        with connect() as conn:
            return [dict(r) for r in conn.execute("""SELECT m.*,p.sku,p.name
                FROM movements m JOIN products p ON p.id=m.product_id
                WHERE (? IS NULL OR m.product_id=?) ORDER BY m.id DESC LIMIT ?
            """,(product_id, product_id, limit))]

    @app.get("/api/dashboard")
    def dashboard():
        with connect() as conn:
            return dict(conn.execute("""SELECT COUNT(*) AS products,
              COALESCE(SUM(stock),0) AS units, COALESCE(SUM(stock*price_paise),0) AS inventory_value_paise,
              COALESCE(SUM(CASE WHEN stock<=reorder_level THEN 1 ELSE 0 END),0) AS low_stock
              FROM products""").fetchone())

    app.mount("/", StaticFiles(directory=STATIC, html=True), name="ui")
    return app

app = create_app()
