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

const SkillEditorModal = ({ open, initialName, initialBody, onCancel, onSave }) => {
  const [name, setName] = React.useState(initialName || "");
  const [body, setBody] = React.useState(initialBody || "");
  const [saving, setSaving] = React.useState(false);
  const [error, setError] = React.useState(null);

  React.useEffect(() => { setName(initialName || ""); setBody(initialBody || ""); setError(null); }, [open, initialName, initialBody]);

  if (!open) return null;

  const handleSave = async () => {
    if (!name.trim()) { setError("name is required"); return; }
    setSaving(true); setError(null);
    try {
      await onSave(name.trim(), body);
    } catch (e) {
      setError(e.message || String(e));
      setSaving(false);
      return;
    }
    setSaving(false);
  };

  const editing = !!initialName;
  return (
    <div className="modal-scrim" onClick={onCancel}>
      <div className="glass modal" style={{ width: 'min(720px, 94vw)' }} onClick={e => e.stopPropagation()}>
        <div className="hstack" style={{ marginBottom: 6 }}>
          <span className="chip on"><Icon name="skill" size={10}/> SKILL</span>
          <span className="chip">{editing ? 'EDIT' : 'NEW'}</span>
        </div>
        <h2>{editing ? `Edit "${initialName}"` : "New skill"}</h2>
        <div className="sub">Skills are markdown files stored under %LOCALAPPDATA%\Hermes\skills. Paste or type below; we'll add YAML front-matter automatically if you don't supply any.</div>

        <label className="field" style={{ marginBottom: 14 }}>
          <span>Name</span>
          <input className="input" value={name} onChange={e => setName(e.target.value)}
            placeholder="e.g. windows-troubleshooter" disabled={editing} />
        </label>

        <label className="field" style={{ marginBottom: 14 }}>
          <span>Markdown body</span>
          <textarea className="textarea" value={body} onChange={e => setBody(e.target.value)}
            rows={14} placeholder={`---\nname: my-skill\ntriggers: [when to invoke]\n---\nSkill instructions...`} />
        </label>

        {error && <div className="chip err" style={{ marginBottom: 14 }}>{error}</div>}

        <div className="modal-actions">
          <button className="btn" onClick={onCancel} disabled={saving}><Icon name="x" size={12} /> Cancel</button>
          <button className="btn primary" onClick={handleSave} disabled={saving}>
            <Icon name="check" size={12} /> {saving ? 'Saving…' : 'Save skill'}
          </button>
        </div>
      </div>
    </div>
  );
};

window.SkillEditorModal = SkillEditorModal;
