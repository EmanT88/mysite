from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class PropertyType(str, Enum):
    SINGLE_FAMILY = "single_family"
    CONDO = "condo"
    TOWNHOUSE = "townhouse"
    MULTI_FAMILY = "multi_family"
    COMMERCIAL = "commercial"
    LAND = "land"


class PropertyStatus(str, Enum):
    ACTIVE = "active"
    PENDING = "pending"
    SOLD = "sold"
    OFF_MARKET = "off_market"


class TransactionType(str, Enum):
    SALE = "sale"
    RENTAL = "rental"
    LEASE = "lease"


@dataclass
class Property:
    id: Optional[int]
    address: str
    city: str
    state: str
    zip_code: str
    property_type: str
    status: str
    price: float
    bedrooms: int
    bathrooms: float
    square_feet: float
    year_built: Optional[int]
    lot_size: Optional[float]
    description: Optional[str]
    agent_id: Optional[int]
    listed_date: Optional[str]
    sold_date: Optional[str]
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "address": self.address,
            "city": self.city,
            "state": self.state,
            "zip_code": self.zip_code,
            "property_type": self.property_type,
            "status": self.status,
            "price": self.price,
            "bedrooms": self.bedrooms,
            "bathrooms": self.bathrooms,
            "square_feet": self.square_feet,
            "year_built": self.year_built,
            "lot_size": self.lot_size,
            "description": self.description,
            "agent_id": self.agent_id,
            "listed_date": self.listed_date,
            "sold_date": self.sold_date,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass
class Agent:
    id: Optional[int]
    name: str
    email: str
    phone: str
    license_number: str
    agency: Optional[str]
    specializations: Optional[str]
    bio: Optional[str]
    active: bool = True
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "license_number": self.license_number,
            "agency": self.agency,
            "specializations": self.specializations,
            "bio": self.bio,
            "active": self.active,
            "created_at": self.created_at,
        }


@dataclass
class Transaction:
    id: Optional[int]
    property_id: int
    transaction_type: str
    sale_price: float
    buyer_name: Optional[str]
    seller_name: Optional[str]
    agent_id: Optional[int]
    closing_date: str
    commission_rate: Optional[float]
    notes: Optional[str]
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "property_id": self.property_id,
            "transaction_type": self.transaction_type,
            "sale_price": self.sale_price,
            "buyer_name": self.buyer_name,
            "seller_name": self.seller_name,
            "agent_id": self.agent_id,
            "closing_date": self.closing_date,
            "commission_rate": self.commission_rate,
            "notes": self.notes,
            "created_at": self.created_at,
        }
