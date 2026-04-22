const NAV = [
  { group: 'OVERVIEW', items: [
    { id: 'agent',     name: 'Agent Loop',       icon: 'brain',    badge: 'LIVE', hot: true },
    { id: 'providers', name: 'Providers · Model', icon: 'cpu' },
  ]},
  { group: 'RUNTIME', items: [
    { id: 'mcp',       name: 'MCP Clients', icon: 'plug' },
    { id: 'skills',    name: 'Skills',      icon: 'skill' },
    { id: 'subagents', name: 'Subagents',   icon: 'branch' },
    { id: 'sandbox',   name: 'CubeSandbox', icon: 'cube' },
  ]},
  { group: 'SURFACE', items: [
    { id: 'gateway',   name: 'Gateways',     icon: 'gateway' },
    { id: 'cli',       name: 'CLI Mirror',   icon: 'terminal' },
    { id: 'learning',  name: 'Learning / RL', icon: 'graph', badge: 'β' },
  ]},
];

const Sidebar = ({ active, setActive, version, badges }) => (
  <div className="glass sidebar">
    <div className="sidebar-scroll">
      {NAV.map(g => (
        <React.Fragment key={g.group}>
          <div className="nav-group-label">{g.group}</div>
          {g.items.map(item => {
            const dynBadge = (badges && badges[item.id] != null) ? String(badges[item.id]) : item.badge;
            return (
              <div key={item.id}
                className={`nav-item ${active === item.id ? 'active' : ''}`}
                onClick={() => setActive(item.id)}>
                <span className="nav-icon"><Icon name={item.icon} size={15} /></span>
                <span>{item.name}</span>
                {dynBadge && <span className={`badge ${item.hot ? 'hot' : ''}`}>{dynBadge}</span>}
              </div>
            );
          })}
        </React.Fragment>
      ))}
    </div>
    <div className="side-foot">
      <div className="avatar"></div>
      <div>
        <div style={{ color: 'var(--ink-0)', fontSize: 13 }}>hermes-win</div>
        <div className="mini mono">{version || 'v0.1.0a1'} · windows</div>
      </div>
    </div>
  </div>
);

window.Sidebar = Sidebar;
window.NAV = NAV;
