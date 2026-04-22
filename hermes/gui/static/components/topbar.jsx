// Top bar: brand + live FTS5 search + state pill + bell/theme/tweaks
const Topbar = ({ state, onShowApproval, onShowTweaks, theme, setTheme, fts, onSearch }) => {
  const [q, setQ] = React.useState('');
  const [focus, setFocus] = React.useState(false);
  const [results, setResults] = React.useState([]);
  const debounceRef = React.useRef();

  React.useEffect(() => {
    if (!q) { setResults([]); return; }
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(async () => {
      try { setResults(await onSearch(q)); }
      catch { setResults([]); }
    }, 220);
    return () => clearTimeout(debounceRef.current);
  }, [q]);

  const highlight = (text) => {
    if (!q) return text;
    const i = text.toLowerCase().indexOf(q.toLowerCase());
    if (i < 0) return text;
    return <>{text.slice(0, i)}<mark>{text.slice(i, i + q.length)}</mark>{text.slice(i + q.length)}</>;
  };

  const stateLabel = {
    idle: 'ONLINE', running: 'RUNNING',
    approval: 'AWAITING APPROVAL', error: 'DEGRADED'
  }[state] || state.toUpperCase();

  return (
    <div className="glass topbar">
      <div className="brand">
        <div className="brand-mark"></div>
        <div>
          <div className="brand-name">Agent Control Centre</div>
          <div className="brand-sub">hermes · windows rebuild</div>
        </div>
      </div>

      <div className="fts" onBlur={() => setTimeout(() => setFocus(false), 150)}>
        <span className="icn"><Icon name="search" size={15} /></span>
        <input
          placeholder="Search memory · tools · skills · sessions …"
          value={q}
          onChange={e => setQ(e.target.value)}
          onFocus={() => setFocus(true)}
        />
        <span className="kbd">SQLite FTS5</span>
        {focus && q && (
          <div className="glass fts-results">
            {results.length === 0 && (
              <div style={{ padding: 14, color: 'var(--ink-3)', fontSize: 13 }}>
                No matches in FTS5 index.
              </div>
            )}
            {results.map((r, i) => (
              <div key={i} className="fts-row">
                <Icon name={r.tag === 'tool' ? 'bolt' : r.tag === 'skill' ? 'skill'
                  : r.tag === 'memory' ? 'brain' : r.tag === 'mcp' ? 'plug'
                  : r.tag === 'plugin' ? 'cpu' : 'settings'} size={14} />
                <span>{highlight(r.text)}</span>
                <span className="tag">{r.tag}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="topbar-actions">
        <span className="state-pill" data-kind={state}>
          <span className="dot"></span>{stateLabel}
        </span>
        <button className="ibtn" onClick={onShowApproval} title="Pending approvals">
          <Icon name="bell" size={16} />
        </button>
        <button className="ibtn" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
          title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}>
          {theme === 'dark'
            ? <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>
            : <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1"/></svg>}
        </button>
        <button className="ibtn" onClick={onShowTweaks} title="Tweaks">
          <Icon name="sliders" size={16} />
        </button>
      </div>
    </div>
  );
};

window.Topbar = Topbar;
