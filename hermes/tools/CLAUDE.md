# CLAUDE.md — hermes/tools

Built-in tools + registration decorator.

## Adding a tool
```python
from hermes.tools.base import tool

@tool("my_tool", "Short description.", {
    "type": "object",
    "required": ["arg"],
    "properties": {"arg": {"type": "string"}},
})
def my_tool(arg: str) -> str:
    return arg.upper()
```
- Function may be sync or `async`. The registry awaits awaitables.
- Schema is JSON-Schema-compatible; keep it minimal and typed.
- Register by importing the module — `hermes/tools/__init__.py` already imports `builtins`. External plugins register via entry points (see `hermes/plugins/`).

## Windows sandbox rules
- `powershell` tool auto-picks `pwsh` → `powershell` → `cmd` from PATH via `shutil.which`.
- Always pass `-NoProfile -NonInteractive` for PowerShell to avoid profile side-effects.
- Subprocess uses `asyncio.create_subprocess_exec` (no shell string interpolation) + timeout + UTF-8 decode with replace.
- `fs_read` / `fs_write` **reject relative paths**. The 256 KiB read cap / write-creates-parents behaviour is intentional — don't relax without a reason.
- Never call `os.exec*` / `os.fork` — Windows can't fork.

## Approval interplay
Read-only tools should be listed in `hermes/agent/approval.py::approve` if they're safe by default. Write/exec tools must require explicit approval.
