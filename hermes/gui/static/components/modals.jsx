// Approval gate modal — renders the *first* pending approval from the queue.
// Approve/Deny callbacks resolve the request via /api/approvals/{id}.
const ApprovalModal = ({ open, pending, onApprove, onDeny, onClose }) => {
  if (!open) return null;
  const item = pending && pending[0];

  if (!item) {
    return (
      <div className="modal-scrim" onClick={onClose}>
        <div className="glass modal" onClick={e => e.stopPropagation()}>
          <div className="hstack" style={{ marginBottom: 6 }}>
            <span className="chip"><Icon name="bell" size={10}/> APPROVALS</span>
          </div>
          <h2>No pending approvals</h2>
          <div className="sub">When the agent requests a side-effectful tool call, it appears here.</div>
          <div className="modal-actions">
            <button className="btn primary" onClick={onClose}>Close</button>
          </div>
        </div>
      </div>
    );
  }

  const args = Object.entries(item.arguments || {}).map(([k, v]) => ({
    k, v: typeof v === 'string' ? v : JSON.stringify(v),
  }));

  return (
    <div className="modal-scrim" onClick={onClose}>
      <div className="glass modal" onClick={e => e.stopPropagation()}>
        <div className="hstack" style={{ marginBottom: 6 }}>
          <span className="chip warn"><Icon name="bell" size={10}/> APPROVAL GATE</span>
          {pending.length > 1 && <span className="chip">{pending.length} QUEUED</span>}
        </div>
        <h2>Allow tool call?</h2>
        <div className="sub">Agent requested a side-effectful tool. Review arguments before approving.</div>
        <div className="tool-card">
          <div className="t-name">{item.name}</div>
          {args.length === 0 && <div className="arg"><span className="k">(no args)</span><span className="v">—</span></div>}
          {args.map((a, i) => (
            <div className="arg" key={i}>
              <span className="k">{a.k}</span>
              <span className="v">{a.v}</span>
            </div>
          ))}
        </div>
        <div className="hstack" style={{ marginBottom: 16 }}>
          <span className="chip">id: <span className="mono" style={{ marginLeft: 6 }}>{item.id.slice(0, 8)}</span></span>
          <span className="chip">timeout: 5m</span>
        </div>
        <div className="modal-actions">
          <button className="btn" onClick={() => onDeny(item.id)}><Icon name="x" size={12} /> Deny</button>
          <button className="btn primary" onClick={() => onApprove(item.id)}><Icon name="check" size={12} /> Approve once</button>
        </div>
      </div>
    </div>
  );
};

window.ApprovalModal = ApprovalModal;
