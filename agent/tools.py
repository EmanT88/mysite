import json
from typing import Optional

import anthropic
from anthropic import beta_tool

from database import RealEstateDatabase
from models import Property, Agent, Transaction


def make_tools(db: RealEstateDatabase) -> list:
    """Build all beta_tool-decorated functions bound to a specific database instance."""

    @beta_tool
    def search_properties(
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
    ) -> str:
        """Search and filter property listings.

        Args:
            city: Filter by city name (partial match).
            state: Filter by two-letter state code (e.g. CA, TX).
            property_type: One of: single_family, condo, townhouse, multi_family, commercial, land.
            status: One of: active, pending, sold, off_market.
            min_price: Minimum listing price in dollars.
            max_price: Maximum listing price in dollars.
            min_bedrooms: Minimum number of bedrooms.
            max_bedrooms: Maximum number of bedrooms.
            min_bathrooms: Minimum number of bathrooms.
            min_sqft: Minimum square footage.
            max_sqft: Maximum square footage.
            agent_id: Filter to a specific agent's listings.
            limit: Maximum results to return (default 20).
        """
        results = db.search_properties(
            city=city,
            state=state,
            property_type=property_type,
            status=status,
            min_price=min_price,
            max_price=max_price,
            min_bedrooms=min_bedrooms,
            max_bedrooms=max_bedrooms,
            min_bathrooms=min_bathrooms,
            min_sqft=min_sqft,
            max_sqft=max_sqft,
            agent_id=agent_id,
            limit=limit,
        )
        return json.dumps({"count": len(results), "properties": results}, default=str)

    @beta_tool
    def get_property(property_id: int) -> str:
        """Get full details for a single property by its ID.

        Args:
            property_id: The numeric property ID.
        """
        prop = db.get_property(property_id)
        if prop is None:
            return json.dumps({"error": f"Property {property_id} not found"})
        return json.dumps(prop, default=str)

    @beta_tool
    def add_property(
        address: str,
        city: str,
        state: str,
        zip_code: str,
        property_type: str,
        price: float,
        bedrooms: int,
        bathrooms: float,
        square_feet: float,
        status: str = "active",
        year_built: Optional[int] = None,
        lot_size: Optional[float] = None,
        description: Optional[str] = None,
        agent_id: Optional[int] = None,
        listed_date: Optional[str] = None,
    ) -> str:
        """Add a new property listing to the database.

        Args:
            address: Street address (e.g. 123 Main St).
            city: City name.
            state: Two-letter state code.
            zip_code: ZIP code.
            property_type: One of: single_family, condo, townhouse, multi_family, commercial, land.
            price: Listing price in dollars.
            bedrooms: Number of bedrooms.
            bathrooms: Number of bathrooms (decimals allowed, e.g. 2.5).
            square_feet: Total interior square footage.
            status: One of: active, pending, sold, off_market. Defaults to active.
            year_built: Year the property was built.
            lot_size: Lot size in square feet.
            description: Free-text description of the property.
            agent_id: ID of the listing agent.
            listed_date: ISO date string (YYYY-MM-DD) when listed.
        """
        prop = Property(
            id=None,
            address=address,
            city=city,
            state=state,
            zip_code=zip_code,
            property_type=property_type,
            status=status,
            price=price,
            bedrooms=bedrooms,
            bathrooms=bathrooms,
            square_feet=square_feet,
            year_built=year_built,
            lot_size=lot_size,
            description=description,
            agent_id=agent_id,
            listed_date=listed_date,
            sold_date=None,
        )
        new_id = db.add_property(prop)
        return json.dumps({"success": True, "property_id": new_id})

    @beta_tool
    def update_property(property_id: int, updates: str) -> str:
        """Update fields on an existing property.

        Args:
            property_id: The numeric ID of the property to update.
            updates: JSON string of field-value pairs to update (e.g. '{"price": 450000, "status": "pending"}').
        """
        try:
            update_dict = json.loads(updates)
        except json.JSONDecodeError as exc:
            return json.dumps({"error": f"Invalid JSON in updates: {exc}"})
        ok = db.update_property(property_id, update_dict)
        if not ok:
            return json.dumps({"error": f"Property {property_id} not found or no rows changed"})
        return json.dumps({"success": True, "property_id": property_id, "updated_fields": list(update_dict.keys())})

    @beta_tool
    def delete_property(property_id: int) -> str:
        """Permanently delete a property listing.

        Args:
            property_id: The numeric ID of the property to delete.
        """
        ok = db.delete_property(property_id)
        if not ok:
            return json.dumps({"error": f"Property {property_id} not found"})
        return json.dumps({"success": True, "property_id": property_id})

    @beta_tool
    def get_market_stats(city: Optional[str] = None, state: Optional[str] = None) -> str:
        """Get aggregated market statistics (pricing, inventory, breakdown by type).

        Args:
            city: Limit stats to this city (partial match). Omit for all cities.
            state: Limit stats to this state (two-letter code). Omit for all states.
        """
        stats = db.get_market_stats(city=city, state=state)
        return json.dumps(stats, default=str)

    # ── Agent tools ────────────────────────────────────────────────────────────

    @beta_tool
    def add_agent(
        name: str,
        email: str,
        phone: str,
        license_number: str,
        agency: Optional[str] = None,
        specializations: Optional[str] = None,
        bio: Optional[str] = None,
    ) -> str:
        """Register a new real estate agent.

        Args:
            name: Full name of the agent.
            email: Agent's email address (must be unique).
            phone: Contact phone number.
            license_number: State real estate license number (must be unique).
            agency: Name of the brokerage or agency.
            specializations: Comma-separated list of specializations (e.g. "luxury, waterfront").
            bio: Short professional biography.
        """
        agent = Agent(
            id=None,
            name=name,
            email=email,
            phone=phone,
            license_number=license_number,
            agency=agency,
            specializations=specializations,
            bio=bio,
        )
        new_id = db.add_agent(agent)
        return json.dumps({"success": True, "agent_id": new_id})

    @beta_tool
    def get_agent(agent_id: int) -> str:
        """Get profile and performance stats for a single agent.

        Args:
            agent_id: The numeric agent ID.
        """
        profile = db.get_agent(agent_id)
        if profile is None:
            return json.dumps({"error": f"Agent {agent_id} not found"})
        stats = db.get_agent_stats(agent_id)
        return json.dumps({"profile": profile, "stats": stats}, default=str)

    @beta_tool
    def list_agents(active_only: bool = True) -> str:
        """List all registered agents.

        Args:
            active_only: When true (default), only return active agents.
        """
        agents = db.list_agents(active_only=active_only)
        return json.dumps({"count": len(agents), "agents": agents}, default=str)

    # ── Transaction tools ──────────────────────────────────────────────────────

    @beta_tool
    def record_transaction(
        property_id: int,
        transaction_type: str,
        sale_price: float,
        closing_date: str,
        buyer_name: Optional[str] = None,
        seller_name: Optional[str] = None,
        agent_id: Optional[int] = None,
        commission_rate: Optional[float] = None,
        notes: Optional[str] = None,
    ) -> str:
        """Record a completed real estate transaction. Sale transactions automatically mark the property as sold.

        Args:
            property_id: ID of the property involved.
            transaction_type: One of: sale, rental, lease.
            sale_price: Final transaction price in dollars.
            closing_date: ISO date string (YYYY-MM-DD) of closing.
            buyer_name: Full name of the buyer.
            seller_name: Full name of the seller.
            agent_id: ID of the agent who handled the transaction.
            commission_rate: Agent commission as a decimal (e.g. 0.03 for 3%).
            notes: Any additional notes about the transaction.
        """
        txn = Transaction(
            id=None,
            property_id=property_id,
            transaction_type=transaction_type,
            sale_price=sale_price,
            buyer_name=buyer_name,
            seller_name=seller_name,
            agent_id=agent_id,
            closing_date=closing_date,
            commission_rate=commission_rate,
            notes=notes,
        )
        new_id = db.record_transaction(txn)
        return json.dumps({"success": True, "transaction_id": new_id})

    @beta_tool
    def get_transactions(
        property_id: Optional[int] = None,
        agent_id: Optional[int] = None,
        transaction_type: Optional[str] = None,
        limit: int = 20,
    ) -> str:
        """Retrieve transaction history with optional filters.

        Args:
            property_id: Filter to transactions for this property.
            agent_id: Filter to transactions handled by this agent.
            transaction_type: One of: sale, rental, lease.
            limit: Maximum results to return (default 20).
        """
        txns = db.get_transactions(
            property_id=property_id,
            agent_id=agent_id,
            transaction_type=transaction_type,
            limit=limit,
        )
        return json.dumps({"count": len(txns), "transactions": txns}, default=str)

    return [
        search_properties,
        get_property,
        add_property,
        update_property,
        delete_property,
        get_market_stats,
        add_agent,
        get_agent,
        list_agents,
        record_transaction,
        get_transactions,
    ]
