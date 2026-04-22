// Provider catalogue mirrored from hermes/providers/__init__.py::_BUILTIN
const PROVIDERS = [
  { id: 'anthropic',   name: 'Anthropic',   meta: 'messages · tool_use',          glyph: 'A',  defaultModel: 'claude-opus-4-7' },
  { id: 'openai',      name: 'OpenAI',      meta: 'chat.completions',             glyph: 'AI', defaultModel: 'gpt-4o' },
  { id: 'gemini',      name: 'Gemini',      meta: 'functionDeclarations · SSE',   glyph: 'G',  defaultModel: 'gemini-2.0-flash' },
  { id: 'openrouter',  name: 'OpenRouter',  meta: '200+ models · routed',         glyph: 'OR', defaultModel: 'openrouter/auto' },
  { id: 'nvidia_nim',  name: 'NVIDIA NIM',  meta: 'Nemotron · OpenAI-compat',     glyph: 'N',  defaultModel: 'nvidia/nemotron-4-340b-instruct' },
  { id: 'huggingface', name: 'HuggingFace', meta: 'inference API',                glyph: 'HF', defaultModel: 'meta-llama/Llama-3.3-70B-Instruct' },
  { id: 'custom',      name: 'Custom',      meta: 'self-hosted · OpenAI-compat',  glyph: '⚙', defaultModel: '' },
  { id: 'fake',        name: 'Fake',        meta: 'offline echo · tests',         glyph: 'F',  defaultModel: 'fake-1' },
];

const ProvidersPanel = ({
  active, onSelectProvider, model, setModel,
  baseURL, setBaseURL, apiKey, setApiKey, onSaveKey,
  temp, setTemp, maxTok, setMaxTok, stream, setStream,
  hasKey,
}) => {
  return (
    <div className="glass card">
      <div className="card-head">
        <div className="card-title">
          <span className="dot"></span>
          <span>Providers · Model</span>
          <span className="tag">{(active || '').toUpperCase()}</span>
        </div>
        <div className="card-actions">
          <span className={`chip ${hasKey ? 'on' : ''}`}>
            <Icon name="key" size={10} /> {hasKey ? 'KEYRING' : 'NO KEY'}
          </span>
        </div>
      </div>

      <div className="provider-row" style={{ gridTemplateColumns: 'repeat(4, 1fr)' }}>
        {PROVIDERS.map(p => (
          <div key={p.id} className={`provider-tile ${active === p.id ? 'active' : ''}`}
            onClick={() => onSelectProvider(p.id, p.defaultModel)}>
            <div className="logo">{p.glyph}</div>
            <div className="name">{p.name}</div>
            <div className="meta">{p.meta}</div>
          </div>
        ))}
      </div>

      {active === 'custom' ? (
        <div className="form-2col">
          <label className="field">
            <span>Base URL</span>
            <input className="input" value={baseURL} onChange={e => setBaseURL(e.target.value)}
              placeholder="http://localhost:11434/v1" />
          </label>
          <label className="field">
            <span>Model ID</span>
            <input className="input" value={model} onChange={e => setModel(e.target.value)}
              placeholder="llama3.1:8b-instruct" />
          </label>
        </div>
      ) : (
        <div className="form-2col">
          <label className="field">
            <span>Model</span>
            <input className="input" value={model} onChange={e => setModel(e.target.value)}
              placeholder="model id (free-form)" />
          </label>
          <label className="field">
            <span>API Key</span>
            <div style={{ display: 'flex', gap: 8 }}>
              <input className="input" type="password" value={apiKey} onChange={e => setApiKey(e.target.value)}
                placeholder={hasKey ? '•••• stored ••••' : 'paste API key'} style={{ flex: 1 }} />
              <button className="btn btn-sm primary" onClick={() => onSaveKey(active, apiKey)} disabled={!apiKey}>
                Save
              </button>
            </div>
          </label>
        </div>
      )}

      <div className="form-3col" style={{ marginTop: 12 }}>
        <label className="field">
          <span>Temperature · {Number(temp).toFixed(2)}</span>
          <input type="range" min="0" max="2" step="0.05" value={temp}
            onChange={e => setTemp(parseFloat(e.target.value))}
            style={{ WebkitAppearance: 'none', height: 6,
              background: 'color-mix(in oklch, var(--accent) 40%, var(--bg-0))',
              borderRadius: 6, accentColor: 'var(--accent)' }} />
        </label>
        <label className="field">
          <span>Max tokens</span>
          <input className="input" value={maxTok} onChange={e => setMaxTok(e.target.value)} />
        </label>
        <label className="field">
          <span>Stream SSE</span>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, paddingTop: 4 }}>
            <div className={`toggle ${stream ? 'on' : ''}`} onClick={() => setStream(!stream)}></div>
            <span className="mini">{stream ? 'streaming' : 'one-shot'}</span>
          </div>
        </label>
      </div>
    </div>
  );
};

window.ProvidersPanel = ProvidersPanel;
window.PROVIDERS = PROVIDERS;
