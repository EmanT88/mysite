import os
from typing import Optional

import anthropic

from database import RealEstateDatabase
from .tools import make_tools

SYSTEM_PROMPT = """You are an expert real estate data management assistant for a unified real estate platform.

You have full access to the property database and can:
- Search, filter, add, update, and delete property listings
- Register and look up real estate agents and their performance stats
- Record transactions (sales, rentals, leases) and retrieve transaction history
- Provide market statistics and analytics

Always confirm destructive operations (delete, status changes) before executing them unless the user explicitly says to go ahead. When presenting data, format it clearly and highlight key details like price, location, and status. For market stats, surface actionable insights.

When the user asks an open-ended question like "what's on the market in Austin?", use the search and stats tools together to give a comprehensive answer."""


class DataManagementAgent:
    def __init__(self, db_path: Optional[str] = None):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is not set")

        self.client = anthropic.Anthropic(api_key=api_key)
        resolved_path = db_path or os.getenv("DATABASE_PATH", "real_estate.db")
        self.db = RealEstateDatabase(db_path=resolved_path)
        self.tools = make_tools(self.db)
        self.conversation: list[dict] = []

    def chat(self, user_message: str) -> str:
        """Send a message and return Claude's final response."""
        self.conversation.append({"role": "user", "content": user_message})

        runner = self.client.beta.messages.tool_runner(
            model="claude-opus-4-7",
            max_tokens=8096,
            thinking={"type": "adaptive"},
            system=SYSTEM_PROMPT,
            tools=self.tools,
            messages=self.conversation,
        )

        last_message = None
        for message in runner:
            last_message = message

        if last_message is None:
            return "No response received."

        # Append the full assistant turn to conversation history
        self.conversation.append({"role": "assistant", "content": last_message.content})

        # Extract text blocks from the final message
        text_parts = [block.text for block in last_message.content if hasattr(block, "text")]
        return "\n".join(text_parts) if text_parts else "(No text response)"

    def reset(self):
        """Clear conversation history to start a fresh session."""
        self.conversation = []
