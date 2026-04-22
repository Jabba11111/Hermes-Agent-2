"""Hermes CLI — `hermes` entry point."""
from __future__ import annotations

import asyncio
import sys

import typer
from rich.console import Console
from rich.table import Table

from hermes import __version__
from hermes.agent import Agent
from hermes.config import get_settings, hermes_home
from hermes.gateway import available as gw_available
from hermes.plugins import discover as discover_plugins
from hermes.plugins import load_entry_points
from hermes.skills import load_all as load_skills
from hermes.tools import registry as tool_registry

app = typer.Typer(help="Hermes Agent — Windows-native CLI", no_args_is_help=False)
console = Console()


@app.callback(invoke_without_command=True)
def _root(
    ctx: typer.Context,
    version: bool = typer.Option(False, "--version", help="Print version and exit."),
) -> None:
    if version:
        console.print(f"hermes {__version__}")
        raise typer.Exit()

    load_entry_points()

    if ctx.invoked_subcommand is None:
        # Default: drop into TUI.
        from hermes.tui import run_tui

        run_tui()


@app.command()
def setup() -> None:
    """Interactive first-run wizard."""
    s = get_settings()
    console.print(f"[bold]Hermes[/bold] data dir: {hermes_home()}")
    console.print(f"Model provider: {s.model_provider} ({s.model_name})")
    console.print(f"Shell: {s.shell}")
    console.print(f"Approval mode: {s.approval_mode}")
    console.print("\nEdit .env or set HERMES_* env vars to change these.")


@app.command()
def model() -> None:
    """Show active model provider."""
    s = get_settings()
    console.print(f"provider=[cyan]{s.model_provider}[/cyan] name=[cyan]{s.model_name}[/cyan]")


@app.command()
def tools() -> None:
    """List registered tools."""
    t = Table("name", "description")
    for name in tool_registry.names():
        tool = tool_registry.get(name)
        t.add_row(name, tool.description)
    console.print(t)


@app.command()
def skills() -> None:
    """List installed skills."""
    reg = load_skills()
    if not reg.names():
        console.print("(no skills yet — drop .md files in: "
                      f"{get_settings().skills_dir()})")
        return
    for n in reg.names():
        console.print(f"- {n}")


@app.command()
def plugins() -> None:
    """List discovered plugin entry points."""
    names = discover_plugins()
    if not names:
        console.print("(no plugins installed)")
    for n in names:
        console.print(f"- {n}")


@app.command()
def gateway(name: str = typer.Argument(..., help="Gateway name")) -> None:
    """Start a gateway stub."""
    from hermes.gateway import get as get_gw

    if name not in gw_available():
        console.print(f"unknown gateway; available: {', '.join(gw_available())}")
        raise typer.Exit(code=2)
    gw = get_gw(name)
    asyncio.run(gw.start())


@app.command()
def ask(
    prompt: str = typer.Argument(..., help="Prompt to send"),
    system: str | None = typer.Option(None, "--system", help="System prompt"),
) -> None:
    """Single-shot chat (uses configured provider)."""
    agent = Agent()
    result = asyncio.run(agent.run(prompt, system=system))
    console.print(result.final.content)


@app.command()
def gui(
    host: str = typer.Option("127.0.0.1"),
    port: int = typer.Option(8765),
    no_webview: bool = typer.Option(False, "--no-webview", help="Open system browser instead of native window."),
) -> None:
    """Launch the Hermes GUI (FastAPI + PyWebView)."""
    from hermes.gui import launch

    launch(host=host, port=port, use_webview=not no_webview)


@app.command()
def providers() -> None:
    """List available LLM providers."""
    from hermes.providers import available as provs

    for p in provs():
        console.print(f"- {p}")


@app.command()
def backends() -> None:
    """List available execution backends."""
    from hermes.backends import available as backs

    for b in backs():
        console.print(f"- {b}")


def _entry() -> None:  # pragma: no cover
    try:
        app()
    except KeyboardInterrupt:
        sys.exit(130)


if __name__ == "__main__":  # pragma: no cover
    _entry()
