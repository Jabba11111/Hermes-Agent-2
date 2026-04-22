// Floating Tweaks panel — vibe / accent hue / density / demo state
const TweaksPanel = ({ open, setOpen, hue, setHue, density, setDensity, vibe, setVibe, demoState, setDemoState }) => (
  <>
    <button className="tweaks-fab" onClick={() => setOpen(!open)} title="Tweaks">
      <Icon name="sliders" size={18} />
    </button>
    {open && (
      <div className="glass tweaks-panel">
        <h3>Tweaks <small>CONTROL CENTRE</small></h3>

        <div className="tw-group">
          <span className="lbl">Vibe</span>
          <div className="seg">
            {[['aurora', 'Aurora'], ['deep', 'Deep Space'], ['dusk', 'Dusk']].map(([k, l]) => (
              <button key={k} className={vibe === k ? 'on' : ''} onClick={() => setVibe(k)}>{l}</button>
            ))}
          </div>
        </div>

        <div className="tw-group">
          <span className="lbl">Accent hue · {hue}°</span>
          <input type="range" className="slider" min="0" max="360" value={hue}
            onChange={e => setHue(+e.target.value)} />
        </div>

        <div className="tw-group">
          <span className="lbl">Panel density</span>
          <div className="seg">
            {[['comfort', 'Comfort'], ['compact', 'Compact']].map(([k, l]) => (
              <button key={k} className={density === k ? 'on' : ''} onClick={() => setDensity(k)}>{l}</button>
            ))}
          </div>
        </div>

        <div className="tw-group">
          <span className="lbl">Demo state</span>
          <div className="seg">
            {[['idle', 'Idle'], ['running', 'Running'], ['approval', 'Gate'], ['error', 'Error']].map(([k, l]) => (
              <button key={k} className={demoState === k ? 'on' : ''} onClick={() => setDemoState(k)}>{l}</button>
            ))}
          </div>
        </div>
      </div>
    )}
  </>
);

window.TweaksPanel = TweaksPanel;
