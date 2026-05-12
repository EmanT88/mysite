import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from models.property import Property, Agent, Transaction


class RealEstateDatabase:
    def __init__(self, db_path: str = "real_estate.db"):
        self.db_path = db_path
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS agents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    phone TEXT NOT NULL,
                    license_number TEXT UNIQUE NOT NULL,
                    agency TEXT,
                    specializations TEXT,
                    bio TEXT,
                    active INTEGER DEFAULT 1,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS properties (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    address TEXT NOT NULL,
                    city TEXT NOT NULL,
                    state TEXT NOT NULL,
                    zip_code TEXT NOT NULL,
                    property_type TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'active',
                    price REAL NOT NULL,
                    bedrooms INTEGER NOT NULL,
                    bathrooms REAL NOT NULL,
                    square_feet REAL NOT NULL,
                    year_built INTEGER,
                    lot_size REAL,
                    description TEXT,
                    agent_id INTEGER REFERENCES agents(id),
                    listed_date TEXT,
                    sold_date TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    property_id INTEGER NOT NULL REFERENCES properties(id),
                    transaction_type TEXT NOT NULL,
                    sale_price REAL NOT NULL,
                    buyer_name TEXT,
                    seller_name TEXT,
                    agent_id INTEGER REFERENCES agents(id),
                    closing_date TEXT NOT NULL,
                    commission_rate REAL,
                    notes TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_properties_city ON properties(city);
                CREATE INDEX IF NOT EXISTS idx_properties_status ON properties(status);
                CREATE INDEX IF NOT EXISTS idx_properties_type ON properties(property_type);
                CREATE INDEX IF NOT EXISTS idx_transactions_property ON transactions(property_id);
            """)

    # ── Properties ──────────────────────────────────────────────────────────

    def add_property(self, prop: Property) -> int:
        with self._get_conn() as conn:
            cursor = conn.execute("""
                INSERT INTO properties
                    (address, city, state, zip_code, property_type, status, price,
                     bedrooms, bathrooms, square_feet, year_built, lot_size,
                     description, agent_id, listed_date, sold_date, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                prop.address, prop.city, prop.state, prop.zip_code,
                prop.property_type, prop.status, prop.price,
                prop.bedrooms, prop.bathrooms, prop.square_feet,
                prop.year_built, prop.lot_size, prop.description,
                prop.agent_id, prop.listed_date, prop.sold_date,
                prop.created_at, prop.updated_at,
            ))
            return cursor.lastrowid

    def get_property(self, property_id: int) -> Optional[dict]:
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM properties WHERE id = ?", (property_id,)
            ).fetchone()
            return dict(row) if row else None

    def update_property(self, property_id: int, updates: dict) -> bool:
        updates["updated_at"] = datetime.now().isoformat()
        fields = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [property_id]
        with self._get_conn() as conn:
            cursor = conn.execute(
                f"UPDATE properties SET {fields} WHERE id = ?", values
            )
            return cursor.rowcount > 0

    def delete_property(self, property_id: int) -> bool:
        with self._get_conn() as conn:
            cursor = conn.execute(
                "DELETE FROM properties WHERE id = ?", (property_id,)
            )
            return cursor.rowcount > 0

    def search_properties(
        self,
        city: Optional[str] = None,
        state: Optional[str] = None,
        property_type: Optional[str] = None,
        status: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        min_bedrooms: Optional[int] = None,
        max_bedrooms: Optional[int] = None,
        min_bathrooms: Optional[float] = None,
        min_sqft: Optional[float] = None,
        max_sqft: Optional[float] = None,
        agent_id: Optional[int] = None,
        limit: int = 20,
    ) -> list[dict]:
        conditions = []
        params = []

        if city:
            conditions.append("LOWER(city) LIKE ?")
            params.append(f"%{city.lower()}%")
        if state:
            conditions.append("LOWER(state) = ?")
            params.append(state.lower())
        if property_type:
            conditions.append("property_type = ?")
            params.append(property_type)
        if status:
            conditions.append("status = ?")
            params.append(status)
        if min_price is not None:
            conditions.append("price >= ?")
            params.append(min_price)
        if max_price is not None:
            conditions.append("price <= ?")
            params.append(max_price)
        if min_bedrooms is not None:
            conditions.append("bedrooms >= ?")
            params.append(min_bedrooms)
        if max_bedrooms is not None:
            conditions.append("bedrooms <= ?")
            params.append(max_bedrooms)
        if min_bathrooms is not None:
            conditions.append("bathrooms >= ?")
            params.append(min_bathrooms)
        if min_sqft is not None:
            conditions.append("square_feet >= ?")
            params.append(min_sqft)
        if max_sqft is not None:
            conditions.append("square_feet <= ?")
            params.append(max_sqft)
        if agent_id is not None:
            conditions.append("agent_id = ?")
            params.append(agent_id)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(limit)

        with self._get_conn() as conn:
            rows = conn.execute(
                f"SELECT * FROM properties {where} ORDER BY listed_date DESC LIMIT ?",
                params,
            ).fetchall()
            return [dict(r) for r in rows]

    def get_market_stats(self, city: Optional[str] = None, state: Optional[str] = None) -> dict:
        conditions = ["status IN ('active', 'sold')"]
        params = []

        if city:
            conditions.append("LOWER(city) LIKE ?")
            params.append(f"%{city.lower()}%")
        if state:
            conditions.append("LOWER(state) = ?")
            params.append(state.lower())

        where = f"WHERE {' AND '.join(conditions)}"

        with self._get_conn() as conn:
            stats = conn.execute(f"""
                SELECT
                    COUNT(*) as total_listings,
                    COUNT(CASE WHEN status = 'active' THEN 1 END) as active_listings,
                    COUNT(CASE WHEN status = 'sold' THEN 1 END) as sold_listings,
                    ROUND(AVG(price), 2) as avg_price,
                    MIN(price) as min_price,
                    MAX(price) as max_price,
                    ROUND(AVG(square_feet), 0) as avg_sqft,
                    ROUND(AVG(price / NULLIF(square_feet, 0)), 2) as avg_price_per_sqft
                FROM properties {where}
            """, params).fetchone()

            by_type = conn.execute(f"""
                SELECT property_type, COUNT(*) as count, ROUND(AVG(price), 2) as avg_price
                FROM properties {where}
                GROUP BY property_type
                ORDER BY count DESC
            """, params).fetchall()

            return {
                "summary": dict(stats),
                "by_property_type": [dict(r) for r in by_type],
            }

    # ── Agents ──────────────────────────────────────────────────────────────

    def add_agent(self, agent: Agent) -> int:
        with self._get_conn() as conn:
            cursor = conn.execute("""
                INSERT INTO agents
                    (name, email, phone, license_number, agency,
                     specializations, bio, active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                agent.name, agent.email, agent.phone, agent.license_number,
                agent.agency, agent.specializations, agent.bio,
                1 if agent.active else 0, agent.created_at,
            ))
            return cursor.lastrowid

    def get_agent(self, agent_id: int) -> Optional[dict]:
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM agents WHERE id = ?", (agent_id,)
            ).fetchone()
            return dict(row) if row else None

    def list_agents(self, active_only: bool = True) -> list[dict]:
        with self._get_conn() as conn:
            query = "SELECT * FROM agents"
            if active_only:
                query += " WHERE active = 1"
            query += " ORDER BY name"
            rows = conn.execute(query).fetchall()
            return [dict(r) for r in rows]

    def get_agent_stats(self, agent_id: int) -> dict:
        with self._get_conn() as conn:
            listings = conn.execute("""
                SELECT COUNT(*) as total,
                       COUNT(CASE WHEN status='active' THEN 1 END) as active,
                       COUNT(CASE WHEN status='sold' THEN 1 END) as sold,
                       ROUND(AVG(price), 2) as avg_listing_price
                FROM properties WHERE agent_id = ?
            """, (agent_id,)).fetchone()

            volume = conn.execute("""
                SELECT COUNT(*) as total_transactions,
                       ROUND(SUM(sale_price), 2) as total_volume,
                       ROUND(AVG(sale_price), 2) as avg_sale_price
                FROM transactions WHERE agent_id = ?
            """, (agent_id,)).fetchone()

            return {
                "listings": dict(listings),
                "transactions": dict(volume),
            }

    # ── Transactions ────────────────────────────────────────────────────────

    def record_transaction(self, txn: Transaction) -> int:
        with self._get_conn() as conn:
            cursor = conn.execute("""
                INSERT INTO transactions
                    (property_id, transaction_type, sale_price, buyer_name,
                     seller_name, agent_id, closing_date, commission_rate, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                txn.property_id, txn.transaction_type, txn.sale_price,
                txn.buyer_name, txn.seller_name, txn.agent_id,
                txn.closing_date, txn.commission_rate, txn.notes, txn.created_at,
            ))
            # Mark property as sold for sale transactions
            if txn.transaction_type == "sale":
                conn.execute(
                    "UPDATE properties SET status='sold', sold_date=?, updated_at=? WHERE id=?",
                    (txn.closing_date, datetime.now().isoformat(), txn.property_id),
                )
            return cursor.lastrowid

    def get_transactions(
        self,
        property_id: Optional[int] = None,
        agent_id: Optional[int] = None,
        transaction_type: Optional[str] = None,
        limit: int = 20,
    ) -> list[dict]:
        conditions = []
        params = []

        if property_id:
            conditions.append("t.property_id = ?")
            params.append(property_id)
        if agent_id:
            conditions.append("t.agent_id = ?")
            params.append(agent_id)
        if transaction_type:
            conditions.append("t.transaction_type = ?")
            params.append(transaction_type)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(limit)

        with self._get_conn() as conn:
            rows = conn.execute(f"""
                SELECT t.*, p.address, p.city, p.state, a.name as agent_name
                FROM transactions t
                LEFT JOIN properties p ON t.property_id = p.id
                LEFT JOIN agents a ON t.agent_id = a.id
                {where}
                ORDER BY t.closing_date DESC
                LIMIT ?
            """, params).fetchall()
            return [dict(r) for r in rows]
