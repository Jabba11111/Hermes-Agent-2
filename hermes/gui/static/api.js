// Thin fetch wrappers around the FastAPI backend. Exposed as window.HermesAPI.
(function () {
  async function jsonFetch(path, opts = {}) {
    const r = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...opts,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
    });
    if (!r.ok) {
      const text = await r.text().catch(() => "");
      throw new Error(`${r.status} ${path}: ${text}`);
    }
    if (r.status === 204) return null;
    return r.json();
  }

  const API = {
    // meta + config
    version:       () => jsonFetch("/api/version"),
    config:        () => jsonFetch("/api/config"),
    setConfig:     (patch) => jsonFetch("/api/config", { method: "POST", body: patch }),
    saveKey:       (name, value) => jsonFetch(`/api/keys/${name}`, { method: "POST", body: { value } }),

    // catalogue
    providers:     () => jsonFetch("/api/providers"),
    backends:      () => jsonFetch("/api/backends"),
    gateways:      () => jsonFetch("/api/gateways"),
    tools:         () => jsonFetch("/api/tools"),
    skills:        () => jsonFetch("/api/skills/extended"),
    toggleSkill:   (name) => jsonFetch(`/api/skills/${encodeURIComponent(name)}/toggle`, { method: "POST" }),
    readSkill:     (name) => jsonFetch(`/api/skills/${encodeURIComponent(name)}`),
    saveSkill:     (name, body) => jsonFetch("/api/skills", { method: "POST", body: { name, body } }),
    deleteSkill:   (name) => jsonFetch(`/api/skills/${encodeURIComponent(name)}`, { method: "DELETE" }),

    // chat / agent
    chat:          (body) => jsonFetch("/api/chat", { method: "POST", body }),

    // mcp
    mcpList:       () => jsonFetch("/api/mcp"),
    mcpAdd:        (name, cmd) => jsonFetch("/api/mcp", { method: "POST", body: { name, cmd } }),
    mcpToggle:     (name) => jsonFetch(`/api/mcp/${encodeURIComponent(name)}/toggle`, { method: "POST" }),
    mcpDelete:     (name) => jsonFetch(`/api/mcp/${encodeURIComponent(name)}/delete`, { method: "POST" }),

    // gateways
    gatewayStart:  (name) => jsonFetch(`/api/gateways/${name}/start`, { method: "POST" }),
    gatewayStop:   (name) => jsonFetch(`/api/gateways/${name}/stop`, { method: "POST" }),

    // subagents
    subagents:     () => jsonFetch("/api/subagents"),
    spawnSubagent: (prompt, name, parent_id) => jsonFetch("/api/subagents/spawn", { method: "POST", body: { prompt, name, parent_id } }),
    clearSubagents:() => jsonFetch("/api/subagents/clear", { method: "POST" }),

    // sandbox
    sandboxStart:  (backend, template) => jsonFetch("/api/sandbox/start", { method: "POST", body: { backend, template } }),
    sandboxStop:   () => jsonFetch("/api/sandbox/stop", { method: "POST" }),
    sandboxStatus: () => jsonFetch("/api/sandbox/status"),

    // approvals
    approvals:     () => jsonFetch("/api/approvals"),
    approve:       (id) => jsonFetch(`/api/approvals/${id}/approve`, { method: "POST" }),
    deny:          (id) => jsonFetch(`/api/approvals/${id}/deny`, { method: "POST" }),

    // memory + cli
    search:        (query, limit = 8) => jsonFetch("/api/memory/search", { method: "POST", body: { query, limit } }),
    cliLines:      () => jsonFetch("/api/cli/lines"),
    cliRun:        (cmd) => jsonFetch("/api/cli/run", { method: "POST", body: { cmd } }),

    // SSE — Agent.events stream
    streamAgent: async function* (body, signal) {
      const r = await fetch("/api/agent/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
        signal,
      });
      if (!r.ok || !r.body) {
        throw new Error(`${r.status} /api/agent/run`);
      }
      const reader = r.body.getReader();
      const dec = new TextDecoder();
      let buf = "";
      while (true) {
        const { value, done } = await reader.read();
        if (done) return;
        buf += dec.decode(value, { stream: true });
        const lines = buf.split("\n");
        buf = lines.pop() || "";
        for (const line of lines) {
          if (!line.startsWith("data:")) continue;
          const payload = line.slice(5).trim();
          if (!payload) continue;
          if (payload === "[DONE]") return;
          try { yield JSON.parse(payload); }
          catch { /* ignore */ }
        }
      }
    },
  };

  window.HermesAPI = API;
})();
