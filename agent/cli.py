"""Rich terminal interface for BinanceIQ agent."""

import sys
import time
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.text import Text
from rich.theme import Theme
from rich.live import Live
from rich.spinner import Spinner

from agent.core import BinanceIQAgent

custom_theme = Theme({
    "info": "cyan",
    "warning": "yellow",
    "error": "red bold",
    "success": "green",
    "accent": "bright_magenta",
})

console = Console(theme=custom_theme)

BANNER = """
██████╗ ██╗███╗   ██╗ █████╗ ███╗   ██╗ ██████╗███████╗██╗ ██████╗
██╔══██╗██║████╗  ██║██╔══██╗████╗  ██║██╔════╝██╔════╝██║██╔═══██╗
██████╔╝██║██╔██╗ ██║███████║██╔██╗ ██║██║     █████╗  ██║██║   ██║
██╔══██╗██║██║╚██╗██║██╔══██║██║╚██╗██║██║     ██╔══╝  ██║██║▄▄ ██║
██████╔╝██║██║ ╚████║██║  ██║██║ ╚████║╚██████╗███████╗██║╚██████╔╝
╚═════╝ ╚═╝╚═╝  ╚═══╝╚═╝  ╚═╝╚═╝  ╚═══╝ ╚═════╝╚══════╝╚═╝ ╚══▀▀═╝
        AI-Powered Crypto Intelligence Agent
"""

HELP_TEXT = """
**Available Commands:**
- Type any question about crypto markets in natural language
- `help` — Show this help message
- `clear` — Reset conversation history
- `exit` / `quit` — Exit the application

**Example Queries:**
- "How's BTC doing today?"
- "Run technical analysis on ETH"
- "What are the top movers right now?"
- "Compare BTC, ETH, and SOL"
- "Show me the order book for BTC"
- "Is SOL overbought?"
"""


def run_cli():
    """Main CLI loop."""
    console.print(BANNER, style="accent")
    console.print(
        Panel(
            "[info]Real-time crypto intelligence powered by Groq (Llama 3.3 70B) + Binance[/info]\n"
            "Type [bold]help[/bold] for commands, or just ask a question.\n"
            "[warning]Disclaimer: Not financial advice. Always DYOR.[/warning]",
            title="Welcome",
            border_style="cyan",
        )
    )

    try:
        agent = BinanceIQAgent()
    except ValueError as e:
        console.print(f"\n[error]Setup Error:[/error] {e}")
        console.print("\n[info]Quick setup:[/info]")
        console.print("  1. Get a free API key at https://console.groq.com/keys")
        console.print("  2. Copy .env.example to .env")
        console.print("  3. Paste your key in .env")
        sys.exit(1)

    console.print(f"\n[success]Agent ready.[/success] Using Groq (Llama 3.3 70B).\n")

    while True:
        try:
            user_input = console.input("[bold cyan]You>[/bold cyan] ").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[info]Goodbye![/info]")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit", "q"):
            console.print("[info]Goodbye![/info]")
            break

        if user_input.lower() == "help":
            console.print(Markdown(HELP_TEXT))
            continue

        if user_input.lower() == "clear":
            agent.reset()
            console.print("[success]Conversation cleared.[/success]\n")
            continue

        # Process query with spinner
        start_time = time.time()

        with console.status("[info]Analyzing...[/info]", spinner="dots"):
            try:
                response = agent.query(user_input)
                elapsed = time.time() - start_time
            except Exception as e:
                console.print(f"\n[error]Error:[/error] {e}\n")
                continue

        # Display response
        console.print()
        console.print(Panel(
            Markdown(response),
            title="BinanceIQ",
            subtitle=f"[dim]{elapsed:.1f}s | {agent.get_tool_calls_count()} tool calls[/dim]",
            border_style="bright_magenta",
            padding=(1, 2),
        ))
        console.print()
