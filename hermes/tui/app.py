"""Textual-based TUI. Lazy-imports textual so headless tests don't need it."""
from __future__ import annotations

import asyncio

from hermes.agent import Agent


class HermesApp:
    def __init__(self) -> None:
        self.agent = Agent()

    async def _chat_once(self, prompt: str) -> str:
        result = await self.agent.run(prompt)
        return result.final.content


def run_tui() -> None:
    try:
        from textual.app import App, ComposeResult
        from textual.containers import Vertical
        from textual.widgets import Footer, Header, Input, Log
    except ModuleNotFoundError:
        print("textual is not installed; run: pip install textual")
        return

    host = HermesApp()

    class _App(App):
        CSS = "Log { height: 1fr; }"

        def compose(self) -> ComposeResult:
            yield Header()
            with Vertical():
                self.log_view = Log(highlight=True)
                yield self.log_view
                self.input = Input(placeholder="Ask Hermes…")
                yield self.input
            yield Footer()

        async def on_input_submitted(self, event: Input.Submitted) -> None:
            prompt = event.value.strip()
            if not prompt:
                return
            self.input.value = ""
            self.log_view.write_line(f"> {prompt}")
            reply = await host._chat_once(prompt)
            self.log_view.write_line(reply)

    asyncio.run(_App().run_async())
