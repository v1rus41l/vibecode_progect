from __future__ import annotations
import json
import aiosqlite
from config import DB_PATH

SEED_CATEGORIES = ["Disposables", "Pod Systems", "Accessories"]

SEED_PRODUCTS = [
    (1, "Lost Mary BM600", "600 затяжек, 20мг никотин-солт, черника-лёд", 6.99, 50),
    (1, "Elf Bar 600", "600 затяжек, 20мг, 10 вкусов на выбор", 5.99, 80),
    (1, "SKE Crystal Bar", "600 затяжек, 20мг, кристальная mesh-спираль", 6.49, 40),
    (1, "Geek Bar Meloso", "600 затяжек, 20мг, премиум линейка вкусов", 8.99, 30),
    (2, "SMOK Nord 5", "80W, 5мл под, регулировка воздушного потока, USB-C", 39.99, 15),
    (2, "Uwell Caliburn G3", "25W, 2.5мл под, mesh-спираль, 750мАч", 34.99, 20),
    (2, "Vaporesso XROS 3", "16W MTL, 2мл под, 1000мАч, без протечек", 29.99, 12),
    (3, "USB-C кабель", "Универсальная быстрая зарядка, 1м оплётка", 2.99, 100),
    (3, "Сменные поды x2", "Совместимы с Caliburn G3, 0.6 Ом", 9.99, 35),
]


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL REFERENCES categories(id),
                name        TEXT NOT NULL,
                description TEXT NOT NULL,
                price       REAL NOT NULL,
                stock       INTEGER NOT NULL DEFAULT 0
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id       INTEGER NOT NULL,
                username      TEXT,
                customer_name TEXT NOT NULL,
                phone         TEXT NOT NULL,
                items         TEXT NOT NULL,
                total         REAL NOT NULL,
                status        TEXT NOT NULL DEFAULT 'new',
                created_at    TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)
        await db.commit()

        row = await db.execute("SELECT COUNT(*) FROM categories")
        count = (await row.fetchone())[0]
        if count == 0:
            for name in SEED_CATEGORIES:
                await db.execute("INSERT INTO categories (name) VALUES (?)", (name,))
            await db.commit()
            for cat_idx, name, desc, price, stock in SEED_PRODUCTS:
                row = await db.execute("SELECT id FROM categories WHERE rowid=?", (cat_idx,))
                cat = await row.fetchone()
                await db.execute(
                    "INSERT INTO products (category_id, name, description, price, stock) VALUES (?,?,?,?,?)",
                    (cat[0], name, desc, price, stock),
                )
            await db.commit()


async def get_categories() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT id, name FROM categories ORDER BY id")
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_products_by_category(category_id: int) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT id, name, description, price, stock FROM products WHERE category_id=? ORDER BY id",
            (category_id,),
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_product(product_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT id, category_id, name, description, price, stock FROM products WHERE id=?",
            (product_id,),
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def create_order(user_id: int, username: str | None, customer_name: str, phone: str, cart: dict) -> int:
    items = []
    total = 0.0
    for pid, info in cart.items():
        subtotal = info["price"] * info["qty"]
        total += subtotal
        items.append({"product_id": pid, "name": info["name"], "qty": info["qty"], "price": info["price"]})

    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO orders (user_id, username, customer_name, phone, items, total) VALUES (?,?,?,?,?,?)",
            (user_id, username, customer_name, phone, json.dumps(items, ensure_ascii=False), total),
        )
        await db.commit()
        return cursor.lastrowid


async def check_stock(product_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT stock FROM products WHERE id=?", (product_id,))
        row = await cursor.fetchone()
        return row[0] if row else 0


async def add_product(category_id: int, name: str, description: str, price: float, stock: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO products (category_id, name, description, price, stock) VALUES (?,?,?,?,?)",
            (category_id, name, description, price, stock),
        )
        await db.commit()
        return cursor.lastrowid


async def add_category(name: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("INSERT INTO categories (name) VALUES (?)", (name,))
        await db.commit()
        return cursor.lastrowid


async def delete_product(product_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM products WHERE id=?", (product_id,))
        await db.commit()


async def update_product_field(product_id: int, field: str, value) -> None:
    allowed = {"name", "description", "price", "stock"}
    if field not in allowed:
        raise ValueError(f"Unknown field: {field}")
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(f"UPDATE products SET {field}=? WHERE id=?", (value, product_id))
        await db.commit()


async def rename_category(category_id: int, name: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE categories SET name=? WHERE id=?", (name, category_id))
        await db.commit()


async def delete_category(category_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM products WHERE category_id=?", (category_id,))
        await db.execute("DELETE FROM categories WHERE id=?", (category_id,))
        await db.commit()


async def count_products_in_category(category_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM products WHERE category_id=?", (category_id,))
        row = await cursor.fetchone()
        return row[0]


async def decrement_stock(product_id: int, qty: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE products SET stock = MAX(0, stock - ?) WHERE id=?",
            (qty, product_id),
        )
        await db.commit()
