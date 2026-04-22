# CLAUDE.md — hermes/agent

Agent loop, messages, providers, approval gate.

## Contract
- `Agent.run(prompt, system=None)` returns `AgentResult(final, transcript)`.
- Loop terminates when the assistant message has **no** `tool_calls`, or after `max_steps` (default 8).
- Tool results are appended as a **single** `Role.tool` message per round (one message, many `ToolResult`s).

## Message shape (`messages.py`)
- `Role`: `system | user | assistant | tool`
- `Message.tool_calls: list[ToolCall]` — only set on assistant messages
- `Message.tool_results: list[ToolResult]` — only set on tool messages
- Never mix `content` and `tool_calls`/`tool_results` semantics; an assistant message with a tool call should have `content=""`.

## Providers (`provider.py`)
- Protocol: `async def complete(messages, tools) -> Message`.
- `FakeProvider` is the default. A `call: <tool> <arg>` user prompt triggers a tool call — useful for tests.
- Real adapters (Anthropic/OpenAI/OpenRouter) plug in at `load_provider`; same contract.

## Approval (`approval.py`)
- Policy from `Settings.approval_mode`: `ask | auto | never`.
- Non-interactive fallback: allow read-only tools (`fs_read`, `http_get`, `clock`, `web_search`), deny the rest.
- CLI overrides this with a rich prompt.

## Do / Don't
- ✅ Return errors as `ToolResult(is_error=True)` — don't raise into the loop.
- ✅ Keep the loop sync-logic + async I/O. No threads.
- ❌ Don't mutate `history` outside `Agent.run` — callers should use `transcript`.
