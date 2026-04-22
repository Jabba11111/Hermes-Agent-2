const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

function switchView(name) {
  $$("#sidebar nav button").forEach((b) => b.classList.toggle("active", b.dataset.view === name));
  $$(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${name}`));
}

$$("#sidebar nav button").forEach((b) =>
  b.addEventListener("click", () => switchView(b.dataset.view))
);

async function api(path, opts = {}) {
  const r = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
}

async function bootstrap() {
  const cfg = await api("/api/config");
  $("#data-dir").textContent = cfg.data_dir;
  $("#version").textContent = (await api("/api/version")).version;

  const providers = await api("/api/providers");
  const sel = $("#provider");
  sel.innerHTML = "";
  providers.providers.forEach((p) => {
    const o = document.createElement("option");
    o.value = p;
    o.textContent = p;
    if (p === cfg.model_provider) o.selected = true;
    sel.appendChild(o);
  });
  $("#model").value = cfg.model_name;
  $("#custom-base-url").value = cfg.custom_base_url || "";
  $("#custom-model").value = cfg.custom_model || "";
  $("#shell").value = cfg.shell;
  $("#approval").value = cfg.approval_mode;

  const backends = (await api("/api/backends")).backends;
  const be = $("#backend");
  be.innerHTML = "";
  backends.forEach((b) => {
    const o = document.createElement("option");
    o.value = b;
    o.textContent = b;
    if (b === "cubesandbox") o.selected = true;
    be.appendChild(o);
  });

  const tools = (await api("/api/tools")).tools;
  $("#tool-list").innerHTML = tools.map((t) => `<li><code>${t.name}</code> — ${t.description}</li>`).join("");

  const skills = (await api("/api/skills")).skills;
  $("#skill-list").innerHTML = skills.length
    ? skills.map((s) => `<li>${s}</li>`).join("")
    : "<li class=muted>(no skills yet)</li>";

  const gws = (await api("/api/gateways")).gateways;
  $("#gateway-list").innerHTML = gws.map((g) => `<li><code>${g}</code></li>`).join("");
}

bootstrap().catch((e) => console.error(e));

$("#save-model").addEventListener("click", async () => {
  await api("/api/config", {
    method: "POST",
    body: {
      model_provider: $("#provider").value,
      model_name: $("#model").value,
      custom_base_url: $("#custom-base-url").value,
      custom_model: $("#custom-model").value,
    },
  });
  alert("saved");
});

$("#save-settings").addEventListener("click", async () => {
  await api("/api/config", {
    method: "POST",
    body: { shell: $("#shell").value, approval_mode: $("#approval").value },
  });
  alert("saved");
});

$("#save-keys").addEventListener("click", async () => {
  const inputs = $$("#view-keys input");
  for (const inp of inputs) {
    if (inp.value) {
      await api(`/api/keys/${inp.dataset.key}`, { method: "POST", body: { value: inp.value } });
      inp.value = "";
    }
  }
  alert("keys stored in Windows Credential Manager");
});

$("#sandbox-start").addEventListener("click", async () => {
  const status = await api("/api/sandbox/start", {
    method: "POST",
    body: { backend: $("#backend").value, template: $("#cube-template").value || null },
  });
  $("#sandbox-status").textContent = JSON.stringify(status, null, 2);
});

$("#sandbox-stop").addEventListener("click", async () => {
  await api("/api/sandbox/stop", { method: "POST" });
  $("#sandbox-status").textContent = "stopped";
});

const transcript = $("#transcript");
function addMsg(role, text) {
  const d = document.createElement("div");
  d.className = `msg ${role}`;
  d.innerHTML = `<div class="role">${role}</div><div class="body"></div>`;
  d.querySelector(".body").textContent = text;
  transcript.appendChild(d);
  transcript.scrollTop = transcript.scrollHeight;
  return d.querySelector(".body");
}

$("#chat-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = $("#chat-input");
  const prompt = input.value.trim();
  if (!prompt) return;
  addMsg("user", prompt);
  input.value = "";
  const target = addMsg("assistant", "");
  try {
    const r = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt, provider: $("#provider").value, model: $("#model").value }),
    });
    if (!r.ok || !r.body) {
      target.textContent = `error ${r.status}`;
      return;
    }
    const reader = r.body.getReader();
    const dec = new TextDecoder();
    let buf = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      for (const line of buf.split("\n")) {
        if (!line.startsWith("data:")) continue;
        const payload = line.slice(5).trim();
        if (payload === "[DONE]") return;
        target.textContent += payload;
      }
      buf = buf.split("\n").pop() || "";
    }
  } catch (err) {
    target.textContent = String(err);
  }
});

$("#chat-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    $("#chat-form").requestSubmit();
  }
});
