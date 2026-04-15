import { useState, useEffect, useCallback } from "react";

const API = import.meta.env.VITE_API_URL || "http://localhost:5050";

// ── Design tokens ─────────────────────────────────────────────────────────────
const C = {
  bg:      "#0a0e14", surface: "#111720", border: "#1e2733",
  accent:  "#4d9ef7", green:   "#3fb950", warn:   "#d29922",
  red:     "#f85149", text:    "#dce6f0", muted:  "#6e8098",
  input:   "#0d1219",
};

const BASE = {
  fontFamily: "'IBM Plex Mono', 'JetBrains Mono', monospace",
  fontSize: "13px", color: C.text, background: C.bg,
  minHeight: "100vh", margin: 0, padding: 0,
};

const card = (extra={}) => ({
  background: C.surface, border: `1px solid ${C.border}`,
  borderRadius: "10px", padding: "24px", ...extra,
});

const input = (extra={}) => ({
  width: "100%", background: C.input, border: `1px solid ${C.border}`,
  borderRadius: "6px", color: C.text, padding: "8px 12px",
  fontSize: "12px", fontFamily: "inherit", boxSizing: "border-box",
  outline: "none", ...extra,
});

const btn = (variant="primary", extra={}) => ({
  display: "inline-flex", alignItems: "center", justifyContent: "center",
  gap: "6px", padding: "8px 18px", borderRadius: "6px", fontFamily: "inherit",
  fontSize: "12px", fontWeight: 700, cursor: "pointer", border: "none",
  transition: "opacity 0.15s",
  ...(variant === "primary"  ? { background: C.accent, color: "#000" } :
      variant === "green"   ? { background: C.green,  color: "#000" } :
      variant === "ghost"   ? { background: "transparent", color: C.accent,
                                border: `1px solid ${C.border}` } :
      variant === "danger"  ? { background: "transparent", color: C.red,
                                border: `1px solid ${C.red}33` } : {}),
  ...extra,
});

const label = { display: "block", fontSize: "10px", color: C.muted,
  fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.08em",
  marginBottom: "5px" };

// ── API helper ────────────────────────────────────────────────────────────────
async function apiFetch(path, opts={}) {
  const token = localStorage.getItem("fp_token");
  const headers = { "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}), ...opts.headers };
  const r = await fetch(`${API}${path}`, { ...opts, headers });
  if (!r.ok) {
    const e = await r.json().catch(() => ({}));
    throw new Error(e.error || r.statusText);
  }
  return r.json();
}

// ── Components ────────────────────────────────────────────────────────────────

function Logo() {
  return (
    <svg width="32" height="32" viewBox="0 0 32 32" fill="none">
      <circle cx="16" cy="16" r="14.5" stroke={C.accent} strokeWidth="1.5"/>
      <circle cx="16" cy="16" r="8"    stroke={C.accent} strokeWidth="1" strokeDasharray="2.5 2"/>
      <circle cx="16" cy="16" r="3"    fill={C.red}/>
      <line x1="16" y1="1.5" x2="16" y2="30.5" stroke={C.accent} strokeWidth="0.6" strokeDasharray="2 3"/>
      <line x1="1.5" y1="16" x2="30.5" y2="16" stroke={C.accent} strokeWidth="0.6" strokeDasharray="2 3"/>
    </svg>
  );
}

// ── Auth page ─────────────────────────────────────────────────────────────────
function AuthPage({ onLogin }) {
  const [mode, setMode]   = useState("login");
  const [form, setForm]   = useState({ email:"", password:"", name:"" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const set = (k,v) => setForm(f=>({...f,[k]:v}));

  const submit = async () => {
    setError(""); setLoading(true);
    try {
      const path  = mode === "login" ? "/api/auth/login" : "/api/auth/register";
      const body  = mode === "login"
        ? { email: form.email, password: form.password }
        : { email: form.email, password: form.password, name: form.name };
      const data  = await apiFetch(path, { method:"POST", body: JSON.stringify(body) });
      localStorage.setItem("fp_token", data.token);
      onLogin(data.user);
    } catch(e) { setError(e.message); }
    setLoading(false);
  };

  return (
    <div style={{...BASE, display:"flex", alignItems:"center", justifyContent:"center"}}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600;700&display=swap');
        * { box-sizing: border-box; }
        input:focus { border-color: ${C.accent} !important; box-shadow: 0 0 0 2px ${C.accent}22; }
        button:hover { opacity: 0.82; }
      `}</style>
      <div style={{...card(), width:"100%", maxWidth:"400px", margin:"0 20px"}}>
        <div style={{display:"flex", alignItems:"center", gap:"12px", marginBottom:"28px"}}>
          <Logo/>
          <div>
            <div style={{fontWeight:700, fontSize:"16px"}}>FlightPlume</div>
            <div style={{fontSize:"11px", color:C.muted}}>Plume intersection analysis</div>
          </div>
        </div>

        {mode === "register" && (
          <div style={{marginBottom:"14px"}}>
            <div style={label}>Name</div>
            <input style={input()} placeholder="Your name"
              value={form.name} onChange={e=>set("name",e.target.value)}/>
          </div>
        )}
        <div style={{marginBottom:"14px"}}>
          <div style={label}>Email</div>
          <input style={input()} placeholder="you@example.com" type="email"
            value={form.email} onChange={e=>set("email",e.target.value)}
            onKeyDown={e=>e.key==="Enter"&&submit()}/>
        </div>
        <div style={{marginBottom:"20px"}}>
          <div style={label}>Password</div>
          <input style={input()} placeholder="••••••••" type="password"
            value={form.password} onChange={e=>set("password",e.target.value)}
            onKeyDown={e=>e.key==="Enter"&&submit()}/>
        </div>

        {error && <div style={{color:C.red, fontSize:"11px", marginBottom:"14px"}}>{error}</div>}

        <button style={btn("primary",{width:"100%"})} onClick={submit} disabled={loading}>
          {loading ? "…" : mode==="login" ? "Sign In" : "Create Account"}
        </button>

        <div style={{textAlign:"center", marginTop:"16px", fontSize:"11px", color:C.muted}}>
          {mode==="login" ? "No account? " : "Have an account? "}
          <span style={{color:C.accent, cursor:"pointer"}}
            onClick={()=>{setMode(mode==="login"?"register":"login"); setError("");}}>
            {mode==="login" ? "Register" : "Sign in"}
          </span>
        </div>
      </div>
    </div>
  );
}

// ── Config editor ─────────────────────────────────────────────────────────────
const DEFAULT_ENVELOPE = `"1e-2": [
    (0.0,    0.0),
    (500.0,  5000.0),
    (1000.0, 8000.0),
    (2000.0, 10000.0),
    (5000.0, 10000.0),
    (5001.0, 0.0)
],
"1e-3": [
    (0.0,    0.0),
    (500.0,  3000.0),
    (1000.0, 5000.0),
    (2000.0, 7000.0),
    (5000.0, 7000.0),
    (5001.0, 0.0)
]`;

const BLANK_CONFIG = {
  name: "New Config",
  data_dir: "",
  envelope_text: DEFAULT_ENVELOPE,
  center_easting: "3236403.3986",
  center_northing: "1344402.1416",
  ground_elev_msl: "5900.0",
  arp_lat: "38.80582",
  arp_lon: "-104.700776",
  category_filter: "Light GA",
  zoom_range: "30000",
  col_flight_id: "Flight ID",
  col_lat: "Latitude",
  col_lon: "Longitude",
  col_alt: "Altitude (ft)",
  col_time: "Time (UTC)",
  col_ac_type: "Type",
};

function ConfigEditor({ initial, onSave, onCancel }) {
  const [form, setForm] = useState(initial || BLANK_CONFIG);
  const [saving, setSaving] = useState(false);
  const [showAdv, setShowAdv] = useState(false);
  const [msg, setMsg] = useState("");

  const set = (k,v) => setForm(f=>({...f,[k]:v}));

  const save = async () => {
    setSaving(true); setMsg("");
    try {
      await apiFetch("/api/configs", {
        method:"POST",
        body: JSON.stringify({ id: form.id, name: form.name, config: form })
      });
      setMsg("Saved ✓");
      onSave();
    } catch(e) { setMsg("Error: " + e.message); }
    setSaving(false);
  };

  const Field = ({k, label:lbl, placeholder, type="text", rows}) => (
    <div style={{marginBottom:"13px"}}>
      <div style={label}>{lbl}</div>
      {rows
        ? <textarea style={input({minHeight:`${rows*18}px`, resize:"vertical", fontSize:"11px"})}
            value={form[k]} onChange={e=>set(k,e.target.value)} placeholder={placeholder}/>
        : <input style={input()} type={type} value={form[k]}
            onChange={e=>set(k,e.target.value)} placeholder={placeholder}/>
      }
    </div>
  );

  return (
    <div style={{maxWidth:"700px"}}>
      <div style={{display:"flex", alignItems:"center", justifyContent:"space-between", marginBottom:"20px"}}>
        <div style={{fontWeight:700, fontSize:"15px"}}>{form.id ? "Edit Config" : "New Config"}</div>
        <div style={{display:"flex", gap:"8px"}}>
          <button style={btn("ghost")} onClick={onCancel}>Cancel</button>
          <button style={btn("primary")} onClick={save} disabled={saving}>
            {saving ? "Saving…" : "Save Config"}
          </button>
        </div>
      </div>
      {msg && <div style={{fontSize:"11px", color: msg.startsWith("Error") ? C.red : C.green,
        marginBottom:"14px"}}>{msg}</div>}

      <div style={card({marginBottom:"16px"})}>
        <div style={{fontSize:"10px", fontWeight:700, color:C.muted, textTransform:"uppercase",
          letterSpacing:"0.08em", marginBottom:"14px", paddingBottom:"10px",
          borderBottom:`1px solid ${C.border}`}}>General</div>
        <Field k="name" label="Config Name" placeholder="e.g. KCOS Light GA — 2024"/>
        <Field k="data_dir" label="Local Data Directory (path on your machine)"
          placeholder="/Users/yourname/Desktop/kcos_flights"/>
        <div style={{marginBottom:"13px"}}>
          <div style={label}>Aircraft Category</div>
          <select style={input({cursor:"pointer"})} value={form.category_filter}
            onChange={e=>set("category_filter",e.target.value)}>
            <option value="">All Categories</option>
            {["Light GA","Business Jet","Narrow Body Jet","Light Sport"].map(c=>(
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>
      </div>

      <div style={card({marginBottom:"16px"})}>
        <div style={{fontSize:"10px", fontWeight:700, color:C.muted, textTransform:"uppercase",
          letterSpacing:"0.08em", marginBottom:"14px", paddingBottom:"10px",
          borderBottom:`1px solid ${C.border}`}}>Spatial Parameters</div>
        <div style={{display:"grid", gridTemplateColumns:"1fr 1fr", gap:"10px"}}>
          <Field k="center_easting"  label="Center Easting (ft, EPSG:2232)"/>
          <Field k="center_northing" label="Center Northing (ft, EPSG:2232)"/>
          <Field k="ground_elev_msl" label="Ground Elevation MSL (ft)"/>
          <Field k="zoom_range"      label="Map Zoom Range (ft)"/>
          <Field k="arp_lat"         label="ARP Latitude (°)"/>
          <Field k="arp_lon"         label="ARP Longitude (°)"/>
        </div>
      </div>

      <div style={card({marginBottom:"16px"})}>
        <div style={{fontSize:"10px", fontWeight:700, color:C.muted, textTransform:"uppercase",
          letterSpacing:"0.08em", marginBottom:"8px", paddingBottom:"10px",
          borderBottom:`1px solid ${C.border}`}}>Plume Envelopes</div>
        <div style={{fontSize:"11px", color:C.muted, marginBottom:"8px"}}>
          Heights in AGL (ft), radii in ft. Add as many probability levels as needed.
        </div>
        <Field k="envelope_text" label="Envelope Definitions" rows={10}
          placeholder={`"1e-3": [\n    (0.0, 0.0),\n    (500.0, 5000.0),\n    ...\n]`}/>
      </div>

      <div style={card()}>
        <div style={{fontSize:"10px", fontWeight:700, color:C.muted, textTransform:"uppercase",
          letterSpacing:"0.08em", marginBottom: showAdv ? "14px" : "0",
          paddingBottom: showAdv ? "10px" : "0",
          borderBottom: showAdv ? `1px solid ${C.border}` : "none",
          cursor:"pointer", userSelect:"none"}}
          onClick={()=>setShowAdv(v=>!v)}>
          ⚙ CSV Column Names {showAdv?"▲":"▼"}
        </div>
        {showAdv && (
          <div style={{display:"grid", gridTemplateColumns:"1fr 1fr", gap:"10px", marginTop:"14px"}}>
            <Field k="col_flight_id" label="Flight ID Column"/>
            <Field k="col_lat"       label="Latitude Column"/>
            <Field k="col_lon"       label="Longitude Column"/>
            <Field k="col_alt"       label="Altitude Column"/>
            <Field k="col_time"      label="Time Column"/>
            <Field k="col_ac_type"   label="Aircraft Type Column"/>
          </div>
        )}
      </div>
    </div>
  );
}

// ── Results viewer ────────────────────────────────────────────────────────────
function ResultViewer({ resultId, onBack }) {
  const [data, setData]   = useState(null);
  const [activeMap, setActiveMap] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch(`/api/results/${resultId}`).then(d=>{
      setData(d);
      if (d.result?.prob_levels?.length) setActiveMap(d.result.prob_levels[0]);
      setLoading(false);
    });
  }, [resultId]);

  const downloadCSV = () => {
    const rows = data.result.stats.map(r =>
      `${r.prob},${r.unique_flights},${r.multi_flights},${r.total_intersections},${r.avg_duration_hr??""}`
    );
    const blob = new Blob([["Probability,Unique Flights,Flights >1x,Total Intersections,Avg Duration (hr)",
      ...rows].join("\n")], { type:"text/csv" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${data.name}.csv`; a.click();
  };

  const downloadMap = () => {
    if (!activeMap) return;
    const a = document.createElement("a");
    a.href = `data:image/png;base64,${data.result.map_images[activeMap]}`;
    a.download = `${data.name}_${activeMap}.png`; a.click();
  };

  if (loading) return <div style={{color:C.muted, padding:"40px"}}>Loading result…</div>;

  const r = data.result;
  return (
    <div>
      <div style={{display:"flex", alignItems:"center", gap:"12px", marginBottom:"24px"}}>
        <button style={btn("ghost",{padding:"6px 12px", fontSize:"11px"})} onClick={onBack}>← Back</button>
        <div>
          <div style={{fontWeight:700, fontSize:"15px"}}>{data.name}</div>
          <div style={{fontSize:"11px", color:C.muted}}>{data.created_at?.slice(0,10)}</div>
        </div>
        <div style={{marginLeft:"auto", display:"flex", gap:"8px"}}>
          <button style={btn("ghost",{fontSize:"11px"})} onClick={downloadCSV}>↓ CSV</button>
          <button style={btn("ghost",{fontSize:"11px"})} onClick={downloadMap}>↓ Map PNG</button>
        </div>
      </div>

      {/* Stats */}
      <div style={card({marginBottom:"20px", padding:"0", overflow:"hidden"})}>
        <table style={{width:"100%", borderCollapse:"collapse", fontSize:"12px"}}>
          <thead>
            <tr>{["Probability","Unique Flights","Flights >1×","Total Intersections","Avg Duration (hr)"].map(h=>(
              <th key={h} style={{textAlign:"left", padding:"10px 16px", background:C.bg,
                color:C.muted, fontSize:"10px", textTransform:"uppercase",
                letterSpacing:"0.07em", fontWeight:700,
                borderBottom:`1px solid ${C.border}`}}>{h}</th>
            ))}</tr>
          </thead>
          <tbody>
            {r.stats.map((row,i)=>(
              <tr key={row.prob} style={{background: i%2===0?"transparent":C.bg+"55"}}>
                <td style={{padding:"10px 16px", borderBottom:`1px solid ${C.border}`}}>
                  <span style={{background:C.accent+"22", color:C.accent,
                    padding:"2px 8px", borderRadius:"4px", fontSize:"11px",
                    fontWeight:700}}>{row.prob}</span>
                </td>
                <td style={{padding:"10px 16px", borderBottom:`1px solid ${C.border}`}}>{row.unique_flights.toLocaleString()}</td>
                <td style={{padding:"10px 16px", borderBottom:`1px solid ${C.border}`}}>{row.multi_flights.toLocaleString()}</td>
                <td style={{padding:"10px 16px", borderBottom:`1px solid ${C.border}`}}>{row.total_intersections.toLocaleString()}</td>
                <td style={{padding:"10px 16px", borderBottom:`1px solid ${C.border}`}}>{row.avg_duration_hr??<span style={{color:C.muted}}>N/A</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Maps */}
      {r.map_images && (
        <div style={card()}>
          <div style={{display:"flex", gap:"8px", marginBottom:"14px", flexWrap:"wrap"}}>
            {r.prob_levels.map(p=>(
              <button key={p} style={{
                padding:"4px 14px", borderRadius:"5px", fontFamily:"inherit",
                fontSize:"11px", fontWeight:700, cursor:"pointer",
                border:`1px solid ${p===activeMap?C.accent:C.border}`,
                background: p===activeMap ? C.accent+"22":"transparent",
                color: p===activeMap ? C.accent : C.muted,
              }} onClick={()=>setActiveMap(p)}>{p}</button>
            ))}
          </div>
          {activeMap && r.map_images[activeMap] && (
            <img style={{width:"100%", borderRadius:"6px", border:`1px solid ${C.border}`, display:"block"}}
              src={`data:image/png;base64,${r.map_images[activeMap]}`}
              alt={`Map ${activeMap}`}/>
          )}
        </div>
      )}
    </div>
  );
}

// ── Main app ──────────────────────────────────────────────────────────────────
export default function App() {
  const [user, setUser]       = useState(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [tab, setTab]         = useState("configs");   // configs | results
  const [configs, setConfigs] = useState([]);
  const [results, setResults] = useState([]);
  const [editing, setEditing] = useState(null);        // null | config object
  const [viewing, setViewing] = useState(null);        // null | result id
  const [deleting, setDeleting] = useState(null);

  // Check existing token
  useEffect(()=>{
    const token = localStorage.getItem("fp_token");
    if (!token) { setAuthChecked(true); return; }
    apiFetch("/api/auth/me")
      .then(u=>{ setUser(u); setAuthChecked(true); })
      .catch(()=>{ localStorage.removeItem("fp_token"); setAuthChecked(true); });
  }, []);

  const loadConfigs = useCallback(()=>{
    apiFetch("/api/configs").then(setConfigs).catch(()=>{});
  },[]);

  const loadResults = useCallback(()=>{
    apiFetch("/api/results").then(setResults).catch(()=>{});
  },[]);

  useEffect(()=>{ if(user){ loadConfigs(); loadResults(); } },[user]);

  const logout = () => {
    localStorage.removeItem("fp_token");
    setUser(null); setConfigs([]); setResults([]);
  };

  const deleteConfig = async (id) => {
    await apiFetch(`/api/configs/${id}`, { method:"DELETE" });
    loadConfigs();
  };

  const deleteResult = async (id) => {
    await apiFetch(`/api/results/${id}`, { method:"DELETE" });
    loadResults();
  };

  if (!authChecked) return null;
  if (!user) return <AuthPage onLogin={u=>{ setUser(u); }}/>;

  if (viewing) return (
    <AppShell user={user} onLogout={logout}>
      <ResultViewer resultId={viewing} onBack={()=>{ setViewing(null); loadResults(); }}/>
    </AppShell>
  );

  if (editing !== null) return (
    <AppShell user={user} onLogout={logout}>
      <ConfigEditor
        initial={editing === "new" ? BLANK_CONFIG : editing}
        onSave={()=>{ setEditing(null); loadConfigs(); }}
        onCancel={()=>setEditing(null)}
      />
    </AppShell>
  );

  return (
    <AppShell user={user} onLogout={logout}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600;700&display=swap');
        * { box-sizing: border-box; }
        input:focus,select:focus,textarea:focus { border-color: ${C.accent} !important; box-shadow: 0 0 0 2px ${C.accent}22; }
        button:hover { opacity: 0.82; }
        ::-webkit-scrollbar { width:5px; height:5px; }
        ::-webkit-scrollbar-track { background:#0a0e14; }
        ::-webkit-scrollbar-thumb { background:#1e2733; border-radius:3px; }
      `}</style>

      {/* Tabs */}
      <div style={{display:"flex", gap:"4px", marginBottom:"24px",
        borderBottom:`1px solid ${C.border}`, paddingBottom:"0"}}>
        {[["configs","⚙ Configs"],["results","📊 Results"]].map(([t,lbl])=>(
          <button key={t} style={{
            background:"transparent", border:"none", fontFamily:"inherit",
            fontSize:"12px", fontWeight:700, cursor:"pointer", padding:"10px 16px",
            color: tab===t ? C.accent : C.muted,
            borderBottom: tab===t ? `2px solid ${C.accent}` : "2px solid transparent",
            marginBottom:"-1px",
          }} onClick={()=>setTab(t)}>{lbl}</button>
        ))}
      </div>

      {/* Configs tab */}
      {tab==="configs" && (
        <div>
          <div style={{display:"flex", justifyContent:"space-between", alignItems:"center", marginBottom:"16px"}}>
            <div style={{fontWeight:700}}>Saved Configurations</div>
            <button style={btn("primary",{fontSize:"11px"})} onClick={()=>setEditing("new")}>
              + New Config
            </button>
          </div>

          {configs.length === 0 ? (
            <div style={card({textAlign:"center", padding:"48px", color:C.muted})}>
              <div style={{fontSize:"28px", marginBottom:"12px"}}>⚙</div>
              <div style={{marginBottom:"6px"}}>No configs yet</div>
              <div style={{fontSize:"11px"}}>Create a config to define your analysis parameters</div>
            </div>
          ) : configs.map(c=>(
            <div key={c.id} style={card({marginBottom:"10px", display:"flex",
              alignItems:"center", gap:"12px"})}>
              <div style={{flex:1}}>
                <div style={{fontWeight:700}}>{c.name}</div>
                <div style={{fontSize:"11px", color:C.muted}}>Updated {c.updated_at?.slice(0,10)}</div>
              </div>
              <button style={btn("ghost",{fontSize:"11px"})} onClick={()=>{
                apiFetch(`/api/configs/${c.id}`).then(d=>{
                  setEditing({...d.config, id:d.id, name:d.name});
                });
              }}>Edit</button>
              <button style={btn("danger",{fontSize:"11px"})} onClick={()=>setDeleting({type:"config",id:c.id,name:c.name})}>
                Delete
              </button>
            </div>
          ))}

          {/* Runner instructions */}
          <div style={card({marginTop:"24px", borderColor:C.accent+"44"})}>
            <div style={{fontWeight:700, color:C.accent, marginBottom:"12px", fontSize:"12px"}}>
              ▶ How to run an analysis
            </div>
            <div style={{fontSize:"11px", color:C.muted, lineHeight:"1.9"}}>
              <div>1. Save a config above with your parameters</div>
              <div>2. Download the <strong style={{color:C.text}}>local runner</strong> (see GitHub or ask Kurt)</div>
              <div>3. Run: <code style={{background:C.bg, padding:"1px 6px", borderRadius:"3px",
                color:C.green}}>python runner.py</code></div>
              <div>4. Log in with your account credentials when prompted</div>
              <div>5. Pick your config → point it at your local zip folder → results upload here automatically</div>
            </div>
          </div>
        </div>
      )}

      {/* Results tab */}
      {tab==="results" && (
        <div>
          <div style={{fontWeight:700, marginBottom:"16px"}}>Analysis Results</div>

          {results.length === 0 ? (
            <div style={card({textAlign:"center", padding:"48px", color:C.muted})}>
              <div style={{fontSize:"28px", marginBottom:"12px"}}>📊</div>
              <div style={{marginBottom:"6px"}}>No results yet</div>
              <div style={{fontSize:"11px"}}>Run an analysis with the local runner to see results here</div>
            </div>
          ) : results.map(r=>(
            <div key={r.id} style={card({marginBottom:"10px", display:"flex",
              alignItems:"center", gap:"12px", cursor:"pointer"})}
              onClick={()=>setViewing(r.id)}>
              <div style={{flex:1}}>
                <div style={{fontWeight:700}}>{r.name}</div>
                <div style={{fontSize:"11px", color:C.muted}}>{r.created_at?.slice(0,10)}</div>
              </div>
              <span style={{fontSize:"11px", color:C.accent}}>View →</span>
              <button style={btn("danger",{fontSize:"11px"})} onClick={e=>{
                e.stopPropagation();
                setDeleting({type:"result",id:r.id,name:r.name});
              }}>Delete</button>
            </div>
          ))}
        </div>
      )}

      {/* Delete modal */}
      {deleting && (
        <div style={{position:"fixed", inset:0, background:"#000a",
          display:"flex", alignItems:"center", justifyContent:"center", zIndex:100}}>
          <div style={card({maxWidth:"360px", width:"90%"})}>
            <div style={{fontWeight:700, marginBottom:"8px"}}>Delete {deleting.type}?</div>
            <div style={{fontSize:"12px", color:C.muted, marginBottom:"20px"}}>
              "{deleting.name}" will be permanently deleted.
            </div>
            <div style={{display:"flex", gap:"8px", justifyContent:"flex-end"}}>
              <button style={btn("ghost")} onClick={()=>setDeleting(null)}>Cancel</button>
              <button style={btn("danger",{background:C.red, color:"#fff"})} onClick={()=>{
                if (deleting.type==="config") deleteConfig(deleting.id);
                else deleteResult(deleting.id);
                setDeleting(null);
              }}>Delete</button>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}

function AppShell({ user, onLogout, children }) {
  return (
    <div style={{...BASE, display:"flex", flexDirection:"column"}}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600;700&display=swap');
        * { box-sizing: border-box; }
        input:focus,select:focus,textarea:focus { border-color: ${C.accent} !important; box-shadow: 0 0 0 2px ${C.accent}22; }
        button:hover { opacity: 0.82; }
        ::-webkit-scrollbar { width:5px; height:5px; }
        ::-webkit-scrollbar-track { background:#0a0e14; }
        ::-webkit-scrollbar-thumb { background:#1e2733; border-radius:3px; }
      `}</style>

      {/* Header */}
      <div style={{background:C.surface, borderBottom:`1px solid ${C.border}`,
        padding:"14px 28px", display:"flex", alignItems:"center", gap:"14px",
        position:"sticky", top:0, zIndex:50}}>
        <Logo/>
        <div style={{fontWeight:700, fontSize:"15px"}}>FlightPlume</div>
        <div style={{marginLeft:"auto", display:"flex", alignItems:"center", gap:"14px"}}>
          <div style={{fontSize:"11px", color:C.muted}}>{user?.name}</div>
          <button style={btn("ghost",{fontSize:"11px", padding:"5px 12px"})} onClick={onLogout}>
            Sign out
          </button>
        </div>
      </div>

      <div style={{flex:1, maxWidth:"900px", width:"100%", margin:"0 auto",
        padding:"32px 24px"}}>
        {children}
      </div>
    </div>
  );
}
