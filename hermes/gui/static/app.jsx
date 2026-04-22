const { useState, useEffect, useRef, useMemo, useCallback } = React;
const API = window.HermesAPI;

const formatTime = () => {
  const d = new Date();
  return `${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}:${String(d.getSeconds()).padStart(2,'0')}`;
};

const KEY_FIELD_FOR = {
  anthropic: 'anthropic_api_key',
  openai: 'openai_api_key',
  gemini: 'gemini_api_key',
  openrouter: 'openrouter_api_key',
  nvidia_nim: 'nvidia_api_key',
  huggingface: 'huggingface_api_key',
  custom: 'custom_api_key',
};
const HAS_KEY_FIELD_FOR = {
  anthropic: 'has_anthropic_key',
  openai: 'has_openai_key',
  gemini: 'has_gemini_key',
  openrouter: 'has_openrouter_key',
  nvidia_nim: 'has_nvidia_key',
  huggingface: 'has_huggingface_key',
  custom: 'has_custom_key',
};

function App() {
  // ---------------- view + tweaks ----------------
  const [view, setView] = useState(() => localStorage.getItem('acc.view') || 'agent');
  useEffect(() => { localStorage.setItem('acc.view', view); }, [view]);

  const [hue, setHue] = useState(() => +(localStorage.getItem('acc.hue') || 280));
  const [density, setDensity] = useState(() => localStorage.getItem('acc.density') || 'comfort');
  const [vibe, setVibe] = useState(() => localStorage.getItem('acc.vibe') || 'aurora');
  const [demoState, setDemoState] = useState('idle');
  const [tweaksOpen, setTweaksOpen] = useState(false);

  const [theme, setTheme] = useState(() => {
    const saved = localStorage.getItem('acc.theme');
    if (saved === 'light' || saved === 'dark') return saved;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  });
  const [themeManual, setThemeManual] = useState(() => !!localStorage.getItem('acc.theme'));
  useEffect(() => {
    if (!window.matchMedia) return;
    const mq = window.matchMedia('(prefers-color-scheme: light)');
    const handler = (e) => { if (!themeManual) setTheme(e.matches ? 'light' : 'dark'); };
    mq.addEventListener?.('change', handler);
    return () => mq.removeEventListener?.('change', handler);
  }, [themeManual]);
  const setThemeManualOverride = (t) => {
    setTheme(t); setThemeManual(true); localStorage.setItem('acc.theme', t);
  };

  useEffect(() => {
    const root = document.documentElement;
    root.style.setProperty('--hue', hue);
    root.style.setProperty('--hue2', (hue + 45) % 360);
    root.setAttribute('data-density', density);
    root.setAttribute('data-vibe', vibe);
    root.setAttribute('data-theme', theme);
    localStorage.setItem('acc.hue', hue);
    localStorage.setItem('acc.density', density);
    localStorage.setItem('acc.vibe', vibe);
  }, [hue, density, vibe, theme]);

  // ---------------- catalogue + config ----------------
  const [version, setVersion] = useState('');
  const [config, setConfig] = useState({});
  const [providersList, setProvidersList] = useState([]);
  const [providerDefaults, setProviderDefaults] = useState({});
  const [backendsList, setBackendsList] = useState([]);
  const [tools, setTools] = useState([]);

  const refreshConfig = useCallback(async () => {
    setConfig(await API.config());
  }, []);

  useEffect(() => {
    (async () => {
      try {
        setVersion((await API.version()).version);
        const p = await API.providers();
        setProvidersList(p.providers);
        setProviderDefaults(p.defaults);
        setBackendsList((await API.backends()).backends);
        setTools((await API.tools()).tools);
        await refreshConfig();
      } catch (e) { console.error(e); }
    })();
  }, [refreshConfig]);

  // ---------------- providers + model + key ----------------
  const [provider, setProvider] = useState('');
  const [model, setModel] = useState('');
  const [baseURL, setBaseURL] = useState('');
  const [apiKey, setApiKey] = useState('');
  const [temp, setTemp] = useState(0.7);
  const [maxTok, setMaxTok] = useState('4096');
  const [stream, setStream] = useState(true);

  // initial provider/model from server config
  useEffect(() => {
    if (config.model_provider && !provider) setProvider(config.model_provider);
    if (config.model_name && !model) setModel(config.model_name);
    if (config.custom_base_url) setBaseURL(config.custom_base_url);
  }, [config]);

  const onSelectProvider = async (id, defaultModel) => {
    setProvider(id);
    const m = defaultModel || providerDefaults[id] || '';
    if (m) setModel(m);
    await API.setConfig({ model_provider: id, model_name: m || undefined });
    await refreshConfig();
  };
  useEffect(() => {
    if (!provider) return;
    const t = setTimeout(() => {
      API.setConfig({
        model_name: model || undefined,
        custom_base_url: provider === 'custom' ? (baseURL || undefined) : undefined,
        custom_model: provider === 'custom' ? (model || undefined) : undefined,
      }).then(refreshConfig).catch(() => {});
    }, 350);
    return () => clearTimeout(t);
  }, [model, baseURL, provider]);

  const saveKey = async (providerId, value) => {
    if (!value) return;
    const field = KEY_FIELD_FOR[providerId];
    if (!field) return;
    await API.saveKey(field, value);
    setApiKey('');
    await refreshConfig();
  };

  const hasKey = !!config[HAS_KEY_FIELD_FOR[provider]];

  // ---------------- agent loop SSE ----------------
  const [trace, setTrace] = useState([]);
  const [activeNode, setActiveNode] = useState('llm');
  const [prompt, setPrompt] = useState('');
  const abortRef = useRef(null);

  const runAgent = useCallback(async () => {
    if (!prompt.trim()) return;
    setTrace([{ t: formatTime(), kind: 'thought', text: `→ <mark>${prompt}</mark>` }]);
    setDemoState('running');
    pollApprovalsRef.current?.();
    abortRef.current = new AbortController();
    try {
      for await (const ev of API.streamAgent(
        { prompt, provider, model, system: null },
        abortRef.current.signal,
      )) {
        if (ev.node) setActiveNode(ev.node);
        if (ev.kind === 'approve') setDemoState('approval');
        if (ev.kind === 'error') setDemoState('error');
        // Accumulate consecutive token deltas into a single trace line for the typewriter effect.
        setTrace((prev) => {
          if (ev.kind === 'token' && prev.length && prev[prev.length - 1].kind === 'token') {
            const last = prev[prev.length - 1];
            return [...prev.slice(0, -1), { ...last, text: last.text + ev.text }];
          }
          return [...prev, { t: formatTime(), kind: ev.kind, text: ev.text }];
        });
      }
    } catch (e) {
      setTrace((p) => [...p, { t: formatTime(), kind: 'error', text: String(e) }]);
      setDemoState('error');
      return;
    }
    setDemoState('idle');
  }, [prompt, provider, model]);

  const stopAgent = useCallback(() => {
    abortRef.current?.abort();
    setDemoState('idle');
  }, []);

  // ---------------- approvals (poll every 1s while modal open or running) ----------------
  const [pendingApprovals, setPendingApprovals] = useState([]);
  const [approvalOpen, setApprovalOpen] = useState(false);
  const pollApprovalsRef = useRef();
  pollApprovalsRef.current = async () => {
    try { setPendingApprovals((await API.approvals()).pending); } catch {}
  };
  useEffect(() => {
    const id = setInterval(() => pollApprovalsRef.current?.(), 1000);
    return () => clearInterval(id);
  }, []);
  useEffect(() => {
    if (pendingApprovals.length > 0 && !approvalOpen) setApprovalOpen(true);
  }, [pendingApprovals]);

  const onApprove = async (id) => { await API.approve(id); pollApprovalsRef.current?.(); };
  const onDeny = async (id) => { await API.deny(id); pollApprovalsRef.current?.(); };

  // ---------------- sandbox ----------------
  const [sbBackend, setSbBackend] = useState('cubesandbox');
  const [sbTemplate, setSbTemplate] = useState('sandbox-code');
  const [sbRunning, setSbRunning] = useState(false);
  const [sbStartedAt, setSbStartedAt] = useState(null);
  const [sbUptime, setSbUptime] = useState(0);

  useEffect(() => {
    if (!sbRunning) { setSbUptime(0); return; }
    const id = setInterval(() => setSbUptime(Math.floor((Date.now() - sbStartedAt) / 1000)), 1000);
    return () => clearInterval(id);
  }, [sbRunning, sbStartedAt]);

  const uptimeFmt = useMemo(() => {
    const m = Math.floor(sbUptime / 60), s = sbUptime % 60;
    return `${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;
  }, [sbUptime]);

  const sandboxStart = async () => {
    try {
      await API.sandboxStart(sbBackend, sbTemplate || null);
      setSbRunning(true); setSbStartedAt(Date.now());
    } catch (e) {
      alert(`sandbox start failed: ${e.message}`);
    }
  };
  const sandboxStop = async () => {
    await API.sandboxStop();
    setSbRunning(false);
  };
  // initial probe
  useEffect(() => {
    API.sandboxStatus().then((s) => {
      if (s.running) {
        setSbRunning(true); setSbStartedAt(Date.now());
        if (s.backend) setSbBackend(s.backend);
      }
    }).catch(() => {});
  }, []);

  // ---------------- mcp clients ----------------
  const [mcp, setMcp] = useState([]);
  const refreshMcp = async () => setMcp((await API.mcpList()).clients);
  useEffect(() => { refreshMcp().catch(() => {}); }, []);
  const toggleMcp = async (name) => { await API.mcpToggle(name); await refreshMcp(); };
  const addMcp = async () => {
    const name = prompt2('MCP client name (e.g. mcp-filesystem)');
    if (!name) return;
    const cmd = prompt2('Command (e.g. npx @mcp/fs --root .)');
    if (!cmd) return;
    try { await API.mcpAdd(name, cmd); await refreshMcp(); }
    catch (e) { alert(e.message); }
  };

  // ---------------- gateways ----------------
  const [gatewaysData, setGatewaysData] = useState({ gateways: [], active: [] });
  const refreshGateways = async () => setGatewaysData(await API.gateways());
  useEffect(() => { refreshGateways().catch(() => {}); }, []);
  const gatewayToggle = async (name) => {
    const isActive = gatewaysData.active.includes(name);
    try {
      if (isActive) await API.gatewayStop(name);
      else await API.gatewayStart(name);
    } catch (e) { alert(`gateway: ${e.message}`); }
    await refreshGateways();
  };
  const gatewayChips = useMemo(() => {
    const colors = { telegram: 'oklch(0.7 0.15 240)', discord: 'oklch(0.72 0.18 280)',
      slack: 'oklch(0.78 0.15 35)', whatsapp: 'oklch(0.75 0.16 155)', signal: 'oklch(0.75 0.18 220)' };
    const notes = {
      telegram: 'Bot API · long-poll',
      discord: 'discord.py · gateway',
      slack: 'Socket Mode · slack_sdk',
      whatsapp: 'Cloud API · webhook',
      signal: 'signal-cli-rest-api',
    };
    return gatewaysData.gateways.map((name) => ({
      name,
      glyph: name.slice(0, 2).toUpperCase(),
      color: colors[name] || 'var(--accent)',
      note: notes[name] || 'adapter',
      active: gatewaysData.active.includes(name),
    }));
  }, [gatewaysData]);

  // ---------------- subagents ----------------
  const [subagents, setSubagents] = useState([]);
  const refreshSubs = async () => setSubagents((await API.subagents()).agents);
  useEffect(() => {
    refreshSubs().catch(() => {});
    const id = setInterval(() => refreshSubs().catch(() => {}), 2000);
    return () => clearInterval(id);
  }, []);
  const spawnSub = async (parentId) => {
    const p = prompt2(parentId ? `Spawn child of ${parentId.slice(0, 8)} — prompt:` : 'Subagent prompt:');
    if (!p) return;
    try { await API.spawnSubagent(p, null, parentId || null); }
    catch (e) { alert(e.message); }
    await refreshSubs();
  };
  const clearSubs = async () => {
    await API.clearSubagents();
    await refreshSubs();
  };

  // ---------------- skills ----------------
  const [skills, setSkills] = useState([]);
  const refreshSkills = async () => setSkills((await API.skills()).skills);
  useEffect(() => { refreshSkills().catch(() => {}); }, []);
  const toggleSkill = async (name) => { await API.toggleSkill(name); await refreshSkills(); };

  // ---------------- skill editor ----------------
  const [skillEditor, setSkillEditor] = useState({ open: false, name: null, body: "" });
  const openNewSkill = () => setSkillEditor({ open: true, name: null, body: "" });
  const openEditSkill = async (name) => {
    try {
      const s = await API.readSkill(name);
      setSkillEditor({ open: true, name: s.name, body: s.body });
    } catch (e) { alert(e.message); }
  };
  const closeSkillEditor = () => setSkillEditor({ open: false, name: null, body: "" });
  const saveSkill = async (name, body) => {
    await API.saveSkill(name, body);
    await refreshSkills();
    closeSkillEditor();
  };
  const deleteSkill = async (name) => {
    try { await API.deleteSkill(name); } catch (e) { alert(e.message); return; }
    await refreshSkills();
  };

  // ---------------- CLI mirror ----------------
  const [cliLines, setCliLines] = useState([]);
  const refreshCli = async () => setCliLines((await API.cliLines()).lines);
  useEffect(() => {
    refreshCli().catch(() => {});
    const id = setInterval(() => refreshCli().catch(() => {}), 1500);
    return () => clearInterval(id);
  }, []);
  const sendCli = async (cmd) => {
    try { setCliLines((await API.cliRun(cmd)).lines); }
    catch (e) { alert(e.message); }
  };

  // ---------------- header chips + topbar search ----------------
  const onSearch = async (q) => (await API.search(q, 8)).results;

  const navBadges = {
    mcp: mcp.length || null,
    skills: skills.length || null,
    subagents: subagents.length || null,
  };

  // ---------------- view title meta ----------------
  const titleFor = {
    agent:     ['Agent Loop', 'ReAct · streaming · approval-gated'],
    providers: ['Providers', 'Anthropic · OpenAI · Gemini · Custom'],
    mcp:       ['MCP Clients', 'stdio · Windows-native'],
    skills:    ['Skills', 'markdown · self-improve hook'],
    subagents: ['Subagents', 'spawn-context · windows-safe'],
    sandbox:   ['CubeSandbox', 'E2B-compatible · WSL2'],
    gateway:   ['Gateways', 'telegram · discord · slack · whatsapp · signal'],
    cli:       ['CLI Mirror', 'typer · pwsh'],
    learning:  ['Learning / RL', 'trajectory · atropos · compression'],
  };
  const [tname, tsub] = titleFor[view] || ['', ''];

  return (
    <>
      <Topbar state={demoState}
        onShowApproval={() => setApprovalOpen(true)}
        onShowTweaks={() => setTweaksOpen((v) => !v)}
        theme={theme} setTheme={setThemeManualOverride}
        onSearch={onSearch} />
      <Sidebar active={view} setActive={setView} version={version} badges={navBadges} />

      <div className="glass focus">
        <div className="focus-scroll">
          <div className="pane-head">
            <div>
              <div className="pane-kicker">{(NAV.flatMap(g => g.items).find(i => i.id === view) || {}).name || view} · focus</div>
              <div className="pane-title">{tname}<span className="sub">{tsub}</span></div>
            </div>
            <div className="hstack">
              <span className="chip">state: <span style={{ marginLeft: 6, color: demoState === 'error' ? 'var(--err)' : demoState === 'approval' ? 'var(--warn)' : 'var(--accent)' }}>{demoState}</span></span>
              <span className="chip">provider: <span style={{ marginLeft: 6, color: 'var(--accent)' }}>{provider || '—'}</span></span>
              <span className="chip">sandbox: <span style={{ marginLeft: 6, color: sbRunning ? 'var(--ok)' : 'var(--ink-3)' }}>{sbRunning ? 'up' : 'down'}</span></span>
            </div>
          </div>

          {view === 'agent' && (
            <>
              <AgentLoopPanel state={demoState} trace={trace} onStart={runAgent} onStop={stopAgent}
                prompt={prompt} setPrompt={setPrompt} activeNode={activeNode}
                providerLabel={provider && model ? `${provider}/${model}` : provider} />
              <div className="two-col">
                <ProvidersPanel active={provider} onSelectProvider={onSelectProvider}
                  model={model} setModel={setModel}
                  baseURL={baseURL} setBaseURL={setBaseURL}
                  apiKey={apiKey} setApiKey={setApiKey} onSaveKey={saveKey}
                  temp={temp} setTemp={setTemp} maxTok={maxTok} setMaxTok={setMaxTok}
                  stream={stream} setStream={setStream}
                  hasKey={hasKey} />
                <SubagentsPanel agents={subagents} onSpawn={spawnSub} onSpawnChild={spawnSub} onClear={clearSubs} />
              </div>
              <div className="two-col">
                <MCPPanel clients={mcp} onToggle={toggleMcp} onAdd={addMcp} />
                <SandboxPanel running={sbRunning} onStart={sandboxStart} onStop={sandboxStop}
                  template={sbTemplate} setTemplate={setSbTemplate}
                  uptime={uptimeFmt} backend={sbBackend} setBackend={setSbBackend}
                  backends={backendsList} />
              </div>
            </>
          )}

          {view === 'providers' && (
            <>
              <ProvidersPanel active={provider} onSelectProvider={onSelectProvider}
                model={model} setModel={setModel}
                baseURL={baseURL} setBaseURL={setBaseURL}
                apiKey={apiKey} setApiKey={setApiKey} onSaveKey={saveKey}
                temp={temp} setTemp={setTemp} maxTok={maxTok} setMaxTok={setMaxTok}
                stream={stream} setStream={setStream}
                hasKey={hasKey} />
              <CLIPanel lines={cliLines} onSend={sendCli} />
            </>
          )}

          {view === 'mcp' && (
            <>
              <MCPPanel clients={mcp} onToggle={toggleMcp} onAdd={addMcp} />
              <SubagentsPanel agents={subagents} onSpawn={spawnSub} onSpawnChild={spawnSub} onClear={clearSubs} />
            </>
          )}

          {view === 'skills' && <SkillsPanel
              skills={skills}
              onToggle={toggleSkill}
              onReload={refreshSkills}
              onNew={openNewSkill}
              onEdit={openEditSkill}
              onDelete={deleteSkill} />}

          {view === 'subagents' && (
            <>
              <SubagentsPanel agents={subagents} onSpawn={spawnSub} onSpawnChild={spawnSub} onClear={clearSubs} />
              <AgentLoopPanel state={demoState} trace={trace} onStart={runAgent} onStop={stopAgent}
                prompt={prompt} setPrompt={setPrompt} activeNode={activeNode}
                providerLabel={provider && model ? `${provider}/${model}` : provider} />
            </>
          )}

          {view === 'sandbox' && (
            <div className="two-col">
              <SandboxPanel running={sbRunning} onStart={sandboxStart} onStop={sandboxStop}
                template={sbTemplate} setTemplate={setSbTemplate}
                uptime={uptimeFmt} backend={sbBackend} setBackend={setSbBackend}
                backends={backendsList} />
              <CLIPanel lines={cliLines} onSend={sendCli} />
            </div>
          )}

          {view === 'gateway' && (
            <>
              <GatewayPanel gateways={gatewayChips} onToggle={gatewayToggle} />
              <MCPPanel clients={mcp} onToggle={toggleMcp} onAdd={addMcp} />
            </>
          )}

          {view === 'cli' && <CLIPanel lines={cliLines} onSend={sendCli} />}

          {view === 'learning' && (
            <>
              <LearningPanel metrics={null} />
              <SubagentsPanel agents={subagents} onSpawn={spawnSub} onSpawnChild={spawnSub} onClear={clearSubs} />
            </>
          )}
        </div>
      </div>

      <ApprovalModal open={approvalOpen} pending={pendingApprovals}
        onApprove={onApprove} onDeny={onDeny}
        onClose={() => setApprovalOpen(false)} />

      <SkillEditorModal
        open={skillEditor.open}
        initialName={skillEditor.name}
        initialBody={skillEditor.body}
        onCancel={closeSkillEditor}
        onSave={saveSkill} />

      <TweaksPanel open={tweaksOpen} setOpen={setTweaksOpen}
        hue={hue} setHue={setHue}
        density={density} setDensity={setDensity}
        vibe={vibe} setVibe={setVibe}
        demoState={demoState} setDemoState={setDemoState} />
    </>
  );
}

// tiny helper because we shadow `prompt` as a state variable above
function prompt2(message) { return window.prompt(message); }

ReactDOM.createRoot(document.getElementById('root')).render(<App />);
