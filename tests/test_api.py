import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import create_app

class StockFlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(Path(self.tmp.name)/"test.db"))
        self.client.__enter__()
        self.p = {"sku":"TS-01","name":"Cotton T-shirt","category":"Clothing","price_paise":49900,"initial_stock":10,"reorder_level":3}
    def tearDown(self):
        self.client.__exit__(None,None,None)
        self.tmp.cleanup()
    def add(self):
        r=self.client.post("/api/products",json=self.p)
        self.assertEqual(r.status_code,201,r.text)
        return r.json()["id"]
    def test_home_and_health(self):
        self.assertIn("StockFlow",self.client.get("/").text)
        self.assertEqual(self.client.get("/api/health").json(),{"status":"ok"})
    def test_stock_ledger_and_dashboard(self):
        pid=self.add()
        r=self.client.post(f"/api/products/{pid}/movements",json={"kind":"OUT","quantity":8})
        self.assertEqual(r.json()["stock"],2)
        self.assertEqual(self.client.get("/api/dashboard").json(),{"products":1,"units":2,"inventory_value_paise":99800,"low_stock":1})
        self.assertEqual(len(self.client.get("/api/products?low_stock=true&q=cotton").json()),1)
        self.assertEqual([m["kind"] for m in self.client.get("/api/movements").json()],["OUT","IN"])
        self.assertEqual(self.client.post(f"/api/products/{pid}/movements",json={"kind":"IN","quantity":4}).json()["stock"],6)
    def test_no_negative_stock_or_ledger_change(self):
        pid=self.add()
        self.assertEqual(self.client.post(f"/api/products/{pid}/movements",json={"kind":"OUT","quantity":11}).status_code,409)
        self.assertEqual(self.client.get("/api/products").json()[0]["stock"],10)
        self.assertEqual(len(self.client.get("/api/movements").json()),1)
    def test_validation_and_missing(self):
        self.add()
        self.assertEqual(self.client.post("/api/products",json=self.p|{"sku":"ts-01"}).status_code,409)
        self.assertEqual(self.client.post("/api/products",json=self.p|{"price_paise":-1}).status_code,422)
        self.assertEqual(self.client.post("/api/products/999/movements",json={"kind":"IN","quantity":1}).status_code,404)
        self.assertEqual(self.client.post("/api/products/1/movements",json={"kind":"IN","quantity":0}).status_code,422)
    def test_persistence(self):
        self.add()
        with TestClient(create_app(Path(self.tmp.name)/"test.db")) as second:
            self.assertEqual(second.get("/api/products").json()[0]["sku"],"TS-01")
