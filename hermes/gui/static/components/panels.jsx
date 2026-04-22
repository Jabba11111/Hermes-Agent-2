// Shared icon set used across all panels
const Icon = ({ name, size = 16 }) => {
  const paths = {
    brain: 'M9 3a3 3 0 0 0-3 3 3 3 0 0 0-3 3 3 3 0 0 0 1.5 2.6A3 3 0 0 0 6 18a3 3 0 0 0 3 3h0a3 3 0 0 0 3-3V6a3 3 0 0 0-3-3Zm6 0a3 3 0 0 1 3 3 3 3 0 0 1 3 3 3 3 0 0 1-1.5 2.6A3 3 0 0 1 18 18a3 3 0 0 1-3 3h0a3 3 0 0 1-3-3',
    cpu: 'M6 6h12v12H6zM9 9h6v6H9zM3 9v6M21 9v6M9 3h6M9 21h6',
    provider: 'M4 7h16M4 12h16M4 17h16',
    key: 'M14 8a4 4 0 1 1-3.9 5H7l-2 2v3h3l1-1v-2h2l1-1v-2h1.1A4 4 0 0 1 14 8Z',
    plug: 'M9 2v5M15 2v5M7 7h10v5a5 5 0 0 1-10 0V7ZM12 17v5',
    bolt: 'M13 2 4 14h7l-1 8 9-12h-7l1-8z',
    skill: 'M4 4h10l4 4v12H4zM14 4v4h4',
    branch: 'M6 3v12M6 15a3 3 0 1 0 0 6 3 3 0 0 0 0-6ZM18 3a3 3 0 1 0 0 6 3 3 0 0 0 0-6ZM18 9v3a3 3 0 0 1-3 3H9',
    gateway: 'M3 12h18M3 6h18M3 18h18M7 6v12M17 6v12',
    graph: 'M4 20V4M4 20h16M8 16l4-6 3 3 4-7',
    terminal: 'M4 4h16v16H4zM7 8l3 3-3 3M12 14h5',
    cube: 'M12 3 3 8v8l9 5 9-5V8l-9-5zM3 8l9 5 9-5M12 13v8',
    search: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14Zm6.5 13.5L21 21',
    bell: 'M6 8a6 6 0 1 1 12 0v5l2 3H4l2-3zM10 20a2 2 0 1 0 4 0',
    settings: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Zm8 4-1.5 1.3.3 2-2 .4-.6 2-2-.5-1.7 1.1L12 19l-1.5-1.7-1.7-1.1-2 .5-.6-2-2-.4.3-2L3 12l1.5-1.3-.3-2 2-.4.6-2 2 .5L10.5 5.7 12 4l1.5 1.7 1.7 1.1 2-.5.6 2 2 .4-.3 2z',
    sliders: 'M4 6h10M18 6h2M4 12h4M12 12h8M4 18h14M18 18h2M14 4v4M8 10v4M18 16v4',
    play: 'M6 4l14 8-14 8z',
    stop: 'M6 6h12v12H6z',
    pause: 'M7 4h3v16H7zM14 4h3v16h-3z',
    plus: 'M12 4v16M4 12h16',
    x: 'M6 6l12 12M18 6 6 18',
    check: 'M5 12l5 5 10-12',
    arrow: 'M5 12h14M13 6l6 6-6 6',
    lightning: 'M13 2 3 14h7l-1 8 11-14h-8l1-6z',
  };
  const d = paths[name] || paths.bolt;
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
      <path d={d} />
    </svg>
  );
};

// Card wrapper used by every panel
const Card = ({ title, tag, actions, children, live, className = '' }) => (
  <div className={`glass card ${className}`}>
    <div className="card-head">
      <div className="card-title">
        {live && <span className="dot"></span>}
        <span>{title}</span>
        {tag && <span className="tag">{tag}</span>}
      </div>
      <div className="card-actions">{actions}</div>
    </div>
    {children}
  </div>
);

window.Icon = Icon;
window.Card = Card;

// -------- Sandbox (CubeSandbox) --------
const SandboxPanel = ({ running, onStart, onStop, template, setTemplate, uptime, backend, setBackend, backends }) => (
  <Card title="CubeSandbox" tag={backend ? backend.toUpperCase() : 'E2B-COMPAT'} live={running}
    actions={
      <button className={`btn btn-sm ${running ? 'danger' : 'primary'}`}
        onClick={() => (running ? onStop() : onStart())}>
        <Icon name={running ? 'stop' : 'play'} size={12} />
        {running ? 'Stop' : 'Start'}
      </button>
    }>
    <div className="sandbox-face">
      <div className="sandbox-stage">
        <div className="sandbox-cube" style={{ animationPlayState: running ? 'running' : 'paused' }}>
          <div className="face f1"></div><div className="face f2"></div>
          <div className="face f3"></div><div className="face f4"></div>
          <div className="face f5"></div><div className="face f6"></div>
        </div>
      </div>
      <div className="form-2col">
        <label className="field">
          <span>Backend</span>
          <select className="select" value={backend} onChange={e => setBackend(e.target.value)}>
            {(backends || []).map(b => <option key={b} value={b}>{b}</option>)}
          </select>
        </label>
        <label className="field">
          <span>Template</span>
          <input className="input" value={template} onChange={e => setTemplate(e.target.value)} placeholder="sandbox-code" />
        </label>
      </div>
      <div className="metric-row">
        <div className="metric"><div className="k">Status</div><div className="v mono" style={{ color: running ? 'var(--ok)' : 'var(--ink-3)' }}>{running ? 'ACTIVE' : 'IDLE'}</div></div>
        <div className="metric"><div className="k">Uptime</div><div className="v mono">{uptime}</div></div>
        <div className="metric"><div className="k">Host</div><div className="v mono" style={{ fontSize: 13 }}>{backend === 'cubesandbox' ? 'WSL2' : 'LOCAL'}</div></div>
      </div>
    </div>
  </Card>
);

// -------- MCP clients --------
const MCPPanel = ({ clients, onToggle, onAdd }) => (
  <Card title="MCP Clients" tag="STDIO"
    actions={<button className="btn btn-sm" onClick={onAdd}><Icon name="plus" size={12} />Add</button>}>
    <div className="row-list">
      {clients.length === 0 && <div className="mini mono" style={{ padding: 12 }}>No MCP clients configured. Add one to connect a stdio server.</div>}
      {clients.map(c => (
        <div className="list-row" key={c.name}>
          <div className="lead">{c.name.slice(0,2).toUpperCase()}</div>
          <div>
            <div className="primary">{c.name}</div>
            <div className="secondary">{c.cmd}</div>
          </div>
          <span className={`chip ${c.status === 'ok' ? 'ok' : c.status === 'warn' ? 'warn' : c.status === 'err' ? 'err' : ''}`}>
            <span className={`status-dot ${c.status}`}></span>{(c.status || 'off').toUpperCase()}
          </span>
          <button className="ibtn" onClick={() => onToggle(c.name)} title="Toggle"><Icon name="bolt" size={14} /></button>
        </div>
      ))}
    </div>
  </Card>
);

// -------- Gateway list --------
const GatewayPanel = ({ gateways, onToggle }) => (
  <Card title="Gateways" tag="ADAPTER"
    actions={<span className="chip">{gateways.filter(g => g.active).length} ACTIVE</span>}>
    <div className="row-list">
      {gateways.map(g => (
        <div className="list-row" key={g.name}>
          <div className="lead" style={{ color: g.color }}>{g.glyph}</div>
          <div>
            <div className="primary">{g.name}</div>
            <div className="secondary">{g.note}</div>
          </div>
          <span className={`chip ${g.active ? 'on' : ''}`}>{g.active ? 'CONNECTED' : 'OFFLINE'}</span>
          <div className={`toggle ${g.active ? 'on' : ''}`} onClick={() => onToggle(g.name)}></div>
        </div>
      ))}
    </div>
  </Card>
);

// -------- Subagents --------
const SubagentsPanel = ({ agents, onSpawn, onSpawnChild, onClear }) => (
  <Card title="Subagents" tag="SPAWN-TREE" live
    actions={<>
      {onClear && <button className="btn btn-sm ghost" onClick={onClear} title="Drop completed">Clear done</button>}
      <button className="btn btn-sm" onClick={() => onSpawn(null)}><Icon name="plus" size={12} />Spawn</button>
    </>}>
    <div className="tree">
      {agents.length === 0 && <div className="mini mono" style={{ padding: 12 }}>No subagents spawned yet.</div>}
      {agents.map((a, i) => (
        <div key={a.id || i} className={`tree-node ${a.root ? 'root' : ''} ${a.running ? 'running' : ''}`}
          style={{ marginLeft: (a.depth || 0) * 18, display: 'grid',
            gridTemplateColumns: '1fr auto', alignItems: 'center', gap: 8 }}>
          <div>
            <span className="status-dot" style={{ background: a.running ? 'var(--accent)' : a.done ? 'var(--ok)' : 'var(--ink-3)' }}></span>
            <span className="agent-name"> {a.name}</span>
            <span className="agent-task">— {a.task}</span>
          </div>
          {onSpawnChild && a.running && (
            <button className="ibtn" title="Spawn child of this subagent" onClick={() => onSpawnChild(a.id)}>
              <Icon name="plus" size={12} />
            </button>
          )}
        </div>
      ))}
    </div>
  </Card>
);

// -------- Skills --------
const SkillsPanel = ({ skills, onToggle, onReload, onNew, onEdit, onDelete }) => (
  <Card title="Skills" tag="MARKDOWN"
    actions={<>
      <button className="btn btn-sm ghost" onClick={onReload} title="Reload from disk"><Icon name="arrow" size={12} />Reload</button>
      <button className="btn btn-sm" onClick={onNew}><Icon name="plus" size={12} />New skill</button>
    </>}>
    <div className="skills">
      {skills.length === 0 && <div className="mini mono" style={{ padding: 12, gridColumn: '1 / -1' }}>No skills yet. Click "New skill" to paste one, or drop .md files in %LOCALAPPDATA%\Hermes\skills.</div>}
      {skills.map(s => (
        <div className={`skill ${s.on ? 'on' : ''}`} key={s.name}>
          <div style={{ cursor: 'pointer' }} onClick={() => onEdit(s.name)}>
            <div className="name">{s.name}</div>
            <div className="desc">{s.desc}</div>
          </div>
          <div className="hstack" style={{ gap: 6 }}>
            <button className="ibtn" title="Edit" onClick={(e) => { e.stopPropagation(); onEdit(s.name); }}>
              <Icon name="settings" size={12} />
            </button>
            <button className="ibtn" title="Delete" onClick={(e) => { e.stopPropagation();
              if (confirm(`Delete skill "${s.name}"?`)) onDelete(s.name);
            }}>
              <Icon name="x" size={12} />
            </button>
            <div className={`toggle ${s.on ? 'on' : ''}`} onClick={(e) => { e.stopPropagation(); onToggle(s.name); }}></div>
          </div>
        </div>
      ))}
    </div>
  </Card>
);

// -------- CLI mirror --------
const CLIPanel = ({ lines, onSend }) => {
  const [cmd, setCmd] = React.useState('');
  const boxRef = React.useRef();
  React.useEffect(() => { if (boxRef.current) boxRef.current.scrollTop = boxRef.current.scrollHeight; }, [lines]);
  return (
    <Card title="CLI Mirror" tag="PWSH" live
      actions={<button className="btn btn-sm" onClick={() => onSend('hermes providers')}>List providers</button>}>
      <div className="cli" ref={boxRef}>
        {lines.map((l, i) => (
          <div className="cli-line" key={i}>
            {l.prompt && <span className="prompt">hermes ❯</span>}
            <span className={l.dim ? 'dim' : 'out'}>{l.text}</span>
          </div>
        ))}
      </div>
      <div className="agent-controls" style={{ marginTop: 10 }}>
        <Icon name="terminal" size={14} />
        <input className="agent-input" value={cmd} onChange={e => setCmd(e.target.value)}
          onKeyDown={e => { if (e.key === 'Enter' && cmd.trim()) { onSend(cmd); setCmd(''); } }}
          placeholder="hermes …  (Enter to run)" />
      </div>
    </Card>
  );
};

// -------- Learning / RL --------
const LearningPanel = ({ metrics }) => {
  const data = (metrics && metrics.series) || Array.from({ length: 40 }, (_, i) => 0.3 + Math.sin(i / 4) * 0.15 + Math.random() * 0.1 + i * 0.008);
  const maxV = Math.max(...data), minV = Math.min(...data);
  const w = 260, h = 60;
  const pts = data.map((v, i) => `${(i / (data.length - 1)) * w},${h - ((v - minV) / (maxV - minV || 1)) * h}`).join(' ');
  return (
    <Card title="Learning / RL" tag="TRAJECTORY">
      <svg className="spark" viewBox={`0 0 ${w} ${h}`} preserveAspectRatio="none">
        <defs>
          <linearGradient id="sg" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="var(--accent)" stopOpacity="0.6"/>
            <stop offset="100%" stopColor="var(--accent)" stopOpacity="0"/>
          </linearGradient>
        </defs>
        <polygon points={`0,${h} ${pts} ${w},${h}`} fill="url(#sg)" />
        <polyline points={pts} fill="none" stroke="var(--accent)" strokeWidth="1.5" />
      </svg>
      <div className="metric-row" style={{ marginTop: 0 }}>
        <div className="metric"><div className="k">Reward μ</div><div className="v mono">{(metrics && metrics.reward != null) ? metrics.reward.toFixed(3) : '—'}</div></div>
        <div className="metric"><div className="k">Episodes</div><div className="v mono">{(metrics && metrics.episodes) ?? '—'}</div></div>
        <div className="metric"><div className="k">Atropos</div><div className="v mono" style={{ fontSize: 13, color: 'var(--ink-3)' }}>{(metrics && metrics.pipeline) || 'IDLE'}</div></div>
      </div>
    </Card>
  );
};

Object.assign(window, { SandboxPanel, MCPPanel, GatewayPanel, SubagentsPanel, SkillsPanel, CLIPanel, LearningPanel });
