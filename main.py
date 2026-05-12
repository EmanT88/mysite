#!/usr/bin/env python3
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.rule import Rule
from rich.theme import Theme

load_dotenv()

from agent import DataManagementAgent  # noqa: E402 — needs dotenv loaded first

THEME = Theme(
    {
        "user": "bold cyan",
        "assistant": "bold green",
        "system": "dim",
        "error": "bold red",
    }
)

BANNER = """
[bold]Real Estate Data Management Agent[/bold]
[dim]Powered by Claude — type [bold]exit[/bold] or [bold]quit[/bold] to stop, [bold]reset[/bold] to clear history[/dim]
"""

EXAMPLE_QUERIES = [
    "Show me active single-family homes in Austin under $500k",
    "Add an agent: Jane Smith, jane@realty.com, 555-1234, license TX-98765, Century 21",
    "What are the market stats for properties in Dallas, TX?",
    "List all agents currently registered",
    "Search for condos with at least 2 bedrooms and 2 bathrooms",
]


def main():
    console = Console(theme=THEME)

    console.print(Panel(BANNER, border_style="bold blue", padding=(0, 2)))
    console.print("[system]Example queries:[/system]")
    for q in EXAMPLE_QUERIES:
        console.print(f"  [dim]•[/dim] {q}")
    console.print()

    try:
        agent = DataManagementAgent()
    except ValueError as exc:
        console.print(f"[error]Startup error: {exc}[/error]")
        sys.exit(1)

    while True:
        try:
            user_input = Prompt.ask("[user]You[/user]").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[system]Goodbye.[/system]")
            break

        if not user_input:
            continue

        lower = user_input.lower()
        if lower in {"exit", "quit", "q"}:
            console.print("[system]Goodbye.[/system]")
            break

        if lower == "reset":
            agent.reset()
            console.print("[system]Conversation history cleared.[/system]")
            continue

        console.print(Rule(style="dim"))

        try:
            response = agent.chat(user_input)
        except Exception as exc:
            console.print(f"[error]Error: {exc}[/error]")
            continue

        console.print("[assistant]Assistant[/assistant]")
        console.print(Markdown(response))
        console.print()


if __name__ == "__main__":
    main()
