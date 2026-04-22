// Signature ReAct visualization — animated loop graph + live trace
const AgentLoopPanel = ({ state, trace, onStart, onStop, prompt, setPrompt, activeNode, providerLabel }) => {
  const nodes = [
    { id: 'user',  x: 12, y: 50, label: 'USER',    name: 'prompt' },
    { id: 'llm',   x: 38, y: 28, label: 'LLM',     name: providerLabel || 'provider' },
    { id: 'think', x: 62, y: 28, label: 'REACT',   name: 'thought' },
    { id: 'tool',  x: 84, y: 50, label: 'TOOL',    name: 'invoke' },
    { id: 'obs',   x: 62, y: 78, label: 'OBSERVE', name: 'result' },
    { id: 'loop',  x: 38, y: 78, label: 'LOOP',    name: 'continue' },
  ];
  const edges = [
    ['user', 'llm'], ['llm', 'think'], ['think', 'tool'],
    ['tool', 'obs'], ['obs', 'loop'], ['loop', 'llm'],
  ];
  const traceRef = React.useRef();
  React.useEffect(() => {
    if (traceRef.current) traceRef.current.scrollTop = traceRef.current.scrollHeight;
  }, [trace]);

  return (
    <div className="glass card" style={{ gridColumn: '1 / -1' }}>
      <div className="card-head">
        <div className="card-title">
          <span className="dot" style={{
            background: state === 'running' ? 'var(--accent)' :
                        state === 'error' ? 'var(--err)' :
                        state === 'approval' ? 'var(--warn)' : 'var(--ok)' }}></span>
          <span>Agent Loop</span>
          <span className="tag">ReAct</span>
          <span className="tag" style={{ color: 'var(--accent)' }}>{state.toUpperCase()}</span>
        </div>
        <div className="card-actions">
          <span className="kbd">⌘ K</span>
          <button className="btn btn-sm"><Icon name="graph" size={12} /> Trace</button>
        </div>
      </div>

      <div className="agent-grid">
        <div className="loop-canvas">
          <svg viewBox="0 0 100 100" preserveAspectRatio="none">
            <defs>
              <linearGradient id="edgeGrad" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stopColor="var(--accent)" stopOpacity="0.5"/>
                <stop offset="100%" stopColor="var(--accent-2)" stopOpacity="0.9"/>
              </linearGradient>
              <filter id="glow"><feGaussianBlur stdDeviation="0.8" /></filter>
            </defs>
            {edges.map(([a, b], i) => {
              const na = nodes.find(n => n.id === a);
              const nb = nodes.find(n => n.id === b);
              const hot = activeNode === a || activeNode === b;
              return (
                <g key={i}>
                  <line x1={na.x} y1={na.y} x2={nb.x} y2={nb.y}
                    stroke={hot ? 'var(--accent)' : 'color-mix(in oklch, var(--ink-0) 15%, transparent)'}
                    strokeWidth={hot ? 0.5 : 0.2}
                    strokeDasharray={hot ? '0' : '0.8 0.8'}
                    filter={hot ? 'url(#glow)' : ''} />
                  {hot && state === 'running' && (
                    <circle r="0.8" fill="var(--accent)">
                      <animateMotion dur="1.2s" repeatCount="indefinite"
                        path={`M${na.x} ${na.y} L${nb.x} ${nb.y}`} />
                    </circle>
                  )}
                </g>
              );
            })}
          </svg>
          {nodes.map(n => (
            <div key={n.id} className={`loop-node ${activeNode === n.id ? 'active' : ''}`}
              style={{ left: `${n.x}%`, top: `${n.y}%` }}>
              <span className="lbl">{n.label}</span>
              {n.name}
            </div>
          ))}
        </div>

        <div>
          <div className="trace" ref={traceRef}>
            {trace.length === 0 && (
              <div style={{ padding: '6px 10px', color: 'var(--ink-3)', fontFamily: 'Geist Mono', fontSize: 12 }}>
                no trace yet · press Run to dispatch the agent
              </div>
            )}
            {trace.map((t, i) => (
              <div className="trace-line" key={i} data-k={t.kind}>
                <span className="t">{t.t}</span>
                <span className="k">{t.kind.slice(0, 3).toUpperCase()}</span>
                <span className="c" dangerouslySetInnerHTML={{ __html: t.text }} />
              </div>
            ))}
            {state === 'running' && (
              <div style={{ padding: '6px 10px', color: 'var(--ink-2)', fontFamily: 'Geist Mono', fontSize: 12 }}>
                streaming<span className="caret"></span>
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="agent-controls">
        <Icon name="lightning" size={16} />
        <input className="agent-input" value={prompt} onChange={e => setPrompt(e.target.value)}
          onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey && state !== 'running') { e.preventDefault(); onStart(); } }}
          placeholder="Ask agent — e.g. summarize repo, write installer, search memory…" />
        <span className="kbd">⏎</span>
        {state === 'running'
          ? <button className="btn danger" onClick={onStop}><Icon name="stop" size={12}/> Stop</button>
          : <button className="btn primary" onClick={onStart}><Icon name="play" size={12}/> Run</button>}
      </div>
    </div>
  );
};

window.AgentLoopPanel = AgentLoopPanel;
