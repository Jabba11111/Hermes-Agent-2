# CLAUDE.md — hermes/plugins

Entry-point based plugin loading.

## Register a plugin
In your plugin's `pyproject.toml`:
```toml
[project.entry-points."hermes.plugins"]
my_plugin = "my_pkg.hermes_plugin:setup"
```

`setup()` is called once at CLI startup. Inside, import and use the normal Hermes APIs:
- `hermes.tools.base.tool` to register tools
- `hermes.gateway.registry._gateways` (private) — prefer exposing a public registration helper when you add one
- `hermes.skills.load_all` to read existing skills

## Rules
- Plugin load failures are logged, not fatal — `loader.py` catches and continues.
- Do **not** perform network I/O at import time.
- Plugins run with the same privileges as the user; don't grant elevated permissions.
