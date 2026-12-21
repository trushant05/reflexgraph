"""Interactive localhost Obsidian Graph Diff & 3xSFP+3xSC Taskboard Web Dashboard.

Self-contained Python stdlib HTTP server (default ``0.0.0.0:8081``, zero
external CDNs) rendering:

1. Interactive Before vs. After ReflexGraph DAG Diff SVG (red fault triggers ->
   shaded NVIDIA emerald ``#52a65a`` spliced recovery branches).
2. 3xSFP + 3xSC Datacenter Optics Taskboard Bay pass/fail heatmap.
3. Co-resident 96 GB VRAM gauge (Dell Pro Max T2 RTX PRO 6000 Blackwell).
4. ``v0 -> v3`` gauntlet pass-rate climb & 0% Bay 1 nominal regression chart.
"""

from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from reflexgraph.regression import run_full_gauntlet
from reflexgraph.sim_engine import EngineName, PhysicsEngine
from reflexgraph.taskboard import build_default_taskboard


def load_or_generate_state(state_dir: str | Path = "outputs", engine: EngineName = "mujoco") -> dict[str, Any]:
    """Load cached ``gauntlet_report.json`` or run the deterministic gauntlet on demand."""
    report_path = Path(state_dir) / "gauntlet_report.json"
    if report_path.exists():
        return json.loads(report_path.read_text(encoding="utf-8"))
    taskboard = build_default_taskboard()
    phys = PhysicsEngine(engine=engine)
    return run_full_gauntlet(taskboard, phys, out_dir=state_dir)


def render_dashboard_html(state: dict[str, Any]) -> str:
    """Render the self-contained pure-black Obsidian interactive HTML dashboard."""
    state_json = json.dumps(state).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>ReflexGraph — Live DAG Diff &amp; Optics Taskboard</title>
<style>
  :root {{
    --bg: #050505;
    --surface: #0b0b0e;
    --surface-2: #111116;
    --border: #1e1e26;
    --text: #f4f4f6;
    --muted: #8e8e9c;
    --accent: #52a65a;
    --accent-hover: #72c47a;
    --accent-soft: rgba(82, 166, 90, 0.14);
    --accent-border: rgba(82, 166, 90, 0.42);
    --fault: #ef4444;
    --fault-soft: rgba(239, 68, 68, 0.14);
    --warn: #f59e0b;
    --cyan: #38bdf8;
    --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: var(--sans);
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
  }}
  .shell {{
    max-width: 1380px;
    margin: 0 auto;
    padding: 20px 24px 40px;
  }}
  header {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 14px;
    padding: 18px 22px;
    background: radial-gradient(750px circle at 10% -30%, rgba(82, 166, 90, 0.14), transparent 58%), var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    margin-bottom: 18px;
  }}
  .brand {{ display: flex; align-items: center; gap: 12px; }}
  .logo-mark {{
    width: 38px; height: 38px; border-radius: 10px;
    background: #09090d; border: 1px solid var(--accent-border);
    display: grid; place-items: center;
  }}
  h1 {{ margin: 0; font-size: 1.3rem; letter-spacing: -0.025em; }}
  .subtitle {{ margin: 2px 0 0; font-size: 0.84rem; color: var(--muted); }}
  .header-right {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }}
  .pill {{
    display: inline-flex; align-items: center; gap: 6px;
    font-size: 0.75rem; font-weight: 600;
    padding: 5px 11px; border-radius: 999px;
    border: 1px solid var(--border); background: var(--surface-2); color: var(--text);
  }}
  .pill.emerald {{ border-color: var(--accent-border); background: var(--accent-soft); color: #86d68e; }}
  .dot {{ width: 7px; height: 7px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 8px var(--accent); }}
  button.action-btn {{
    cursor: pointer; border-radius: 9px; padding: 7px 14px;
    font-size: 0.82rem; font-weight: 600; font-family: var(--sans);
    background: var(--accent); color: #050505; border: 1px solid var(--accent);
    transition: background 0.15s ease, transform 0.15s ease;
  }}
  button.action-btn:hover {{ background: var(--accent-hover); transform: translateY(-1px); }}
  .kpi-row {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 12px;
    margin-bottom: 18px;
  }}
  .kpi {{
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 12px; padding: 14px 16px;
  }}
  .kpi-label {{ font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }}
  .kpi-val {{ font-size: 1.55rem; font-weight: 700; letter-spacing: -0.03em; margin-top: 3px; }}
  .kpi-val.emerald {{ color: #86d68e; }}
  .kpi-sub {{ font-size: 0.78rem; color: var(--muted); margin-top: 2px; }}
  .grid-main {{
    display: grid;
    grid-template-columns: 1.55fr 1fr;
    gap: 16px;
    margin-bottom: 16px;
  }}
  @media (max-width: 1020px) {{
    .grid-main {{ grid-template-columns: 1fr; }}
  }}
  .card {{
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 14px; padding: 16px 18px; overflow: hidden;
  }}
  .card-head {{
    display: flex; flex-wrap: wrap; justify-content: space-between;
    align-items: center; gap: 10px;
    padding-bottom: 12px; margin-bottom: 12px;
    border-bottom: 1px solid var(--border);
  }}
  .card-title {{ font-size: 0.96rem; font-weight: 650; letter-spacing: -0.015em; margin: 0; }}
  .tabs {{ display: inline-flex; gap: 6px; flex-wrap: wrap; }}
  .tab-btn {{
    cursor: pointer; font-family: var(--mono); font-size: 0.74rem; font-weight: 600;
    padding: 4px 10px; border-radius: 7px;
    border: 1px solid var(--border); background: var(--surface-2); color: var(--muted);
  }}
  .tab-btn.active {{
    border-color: var(--accent-border); background: var(--accent-soft); color: #86d68e;
  }}
  .svg-frame {{
    width: 100%; background: #07070a; border: 1px solid #16161d;
    border-radius: 11px; padding: 10px; overflow-x: auto;
  }}
  .inspector {{
    margin-top: 12px; padding: 12px 14px; border-radius: 10px;
    background: #08080c; border: 1px solid var(--border);
    font-family: var(--mono); font-size: 0.78rem; color: #d4d4dc;
  }}
  .inspector strong {{ color: #86d68e; }}
  .legend {{
    display: flex; flex-wrap: wrap; gap: 14px; margin-top: 10px;
    font-size: 0.76rem; color: var(--muted);
  }}
  .legend span {{ display: inline-flex; align-items: center; gap: 6px; }}
  .swatch {{ width: 10px; height: 10px; border-radius: 3px; display: inline-block; }}
  .grid-bottom {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
  }}
  @media (max-width: 960px) {{
    .grid-bottom {{ grid-template-columns: 1fr; }}
  }}
  .vram-bar {{
    height: 22px; width: 100%; border-radius: 8px; overflow: hidden;
    display: flex; background: #14141c; border: 1px solid var(--border);
    margin: 12px 0;
  }}
  .vram-rows {{
    display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px;
    font-size: 0.8rem;
  }}
  .vram-item {{
    padding: 9px 11px; border-radius: 9px; background: var(--surface-2);
    border: 1px solid var(--border); display: flex; justify-content: space-between;
  }}
  .mono {{ font-family: var(--mono); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.8rem; margin-top: 10px; }}
  th, td {{ padding: 8px 10px; text-align: left; border-bottom: 1px solid var(--border); }}
  th {{ color: var(--muted); font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.05em; }}
</style>
</head>
<body>
<div class="shell">
  <header>
    <div class="brand">
      <div class="logo-mark">
        <svg viewBox="0 0 64 64" width="24" height="24" fill="none">
          <polygon points="32,8 54,20 54,44 32,56 10,44 10,20" stroke="#52a65a" stroke-width="4" fill="rgba(82,166,90,0.14)"/>
          <circle cx="32" cy="32" r="7" fill="#f4f4f6"/>
        </svg>
      </div>
      <div>
        <h1>ReflexGraph — Surgical Policy DAG Diff &amp; Optics Taskboard</h1>
        <p class="subtitle">Online Real&rarr;Sim&rarr;Real Residual Calibration &middot; Dell Pro Max T2 RTX PRO 6000 (96 GB) &middot; Seeed reBot Arm + Orin AGX ZED X Nano</p>
      </div>
    </div>
    <div class="header-right">
      <span class="pill emerald"><span class="dot"></span>100% Local &middot; 0 Cloud Credits</span>
      <span class="pill mono" id="engine-pill">engine: mujoco</span>
      <button class="action-btn" id="rerun-btn">Re-run v0 &rarr; v3 Gauntlet</button>
    </div>
  </header>

  <section class="kpi-row" id="kpi-row"></section>

  <section class="grid-main">
    <div class="card">
      <div class="card-head">
        <h2 class="card-title">Before vs. After ReflexGraph DAG Diff</h2>
        <div class="tabs" id="diff-tabs"></div>
      </div>
      <div class="svg-frame" id="dag-container"></div>
      <div class="legend">
        <span><i class="swatch" style="background:#1a1a24;border:1px solid #3a3a4a"></i>Nominal Spine (Unmodified)</span>
        <span><i class="swatch" style="background:#ef4444"></i>Fault Trigger Edge</span>
        <span><i class="swatch" style="background:#52a65a"></i>Spliced Reflex Branch &amp; Rejoin</span>
      </div>
      <div class="inspector" id="node-inspector">Click any node in the DAG to inspect parameters, fault trigger, and safety envelope.</div>
    </div>

    <div class="card">
      <div class="card-head">
        <h2 class="card-title">3&times;SFP + 3&times;SC Taskboard Heatmap (180 &times; 120 mm)</h2>
        <div class="tabs" id="board-ver-tabs"></div>
      </div>
      <div class="svg-frame" id="taskboard-container"></div>
      <table id="bay-table"></table>
    </div>
  </section>

  <section class="grid-bottom">
    <div class="card">
      <div class="card-head">
        <h2 class="card-title">v0 &rarr; v3 Pass-Rate Climb &amp; Zero-Regression Lock</h2>
        <span class="pill emerald" id="reg-pill">0.0% Nominal Regression</span>
      </div>
      <div class="svg-frame" id="chart-container"></div>
    </div>

    <div class="card">
      <div class="card-head">
        <h2 class="card-title">Co-Resident 96 GB VRAM Telemetry</h2>
        <span class="pill mono" id="vram-source-pill">RTX PRO 6000</span>
      </div>
      <div id="vram-subtitle" class="subtitle"></div>
      <div class="vram-bar" id="vram-bar"></div>
      <div class="vram-rows" id="vram-rows"></div>
      <table id="cal-table"></table>
    </div>
  </section>
</div>

<script>
let STATE = {state_json};
let ACTIVE_PAIR = ["v0", "v3"];
let BOARD_VERSION = "v3";

const SPINE_POS = {{
  n0_pregrasp: {{ x: 60, y: 120 }},
  n1_grasp: {{ x: 185, y: 120 }},
  n2_lift: {{ x: 310, y: 120 }},
  n3_approach: {{ x: 435, y: 120 }},
  n4_insert: {{ x: 560, y: 120 }},
  n5_release_verify: {{ x: 695, y: 120 }}
}};

const REFLEX_POS = {{
  rx_force_ramp_regrasp: {{ x: 247, y: 24 }},
  rx_vertical_dropin: {{ x: 497, y: 24 }},
  rx_sfp_leadin_wiggle: {{ x: 625, y: 225 }},
  rx_sc_key_align: {{ x: 625, y: 310 }}
}};

function renderKPIs() {{
  const v0 = STATE.progression[0];
  const v3 = STATE.progression[STATE.progression.length - 1];
  const gain = (v3.perturbed_pass_rate_pct - v0.perturbed_pass_rate_pct).toFixed(1);
  document.getElementById("engine-pill").textContent = "engine: " + (STATE.engine.engine || "mujoco");
  document.getElementById("reg-pill").textContent = STATE.nominal_regression_pct.toFixed(1) + "% Bay 1 Regression";
  const items = [
    ["Perturbed Gauntlet (v0 → v3)", v0.perturbed_pass_rate_pct + "% → " + v3.perturbed_pass_rate_pct + "%", "+" + gain + " pp across 36 trials", true],
    ["Bay 1 Nominal Lock", v3.nominal_pass_rate_pct + "%", STATE.nominal_regression_pct.toFixed(1) + "% regression (12/12 pass)", true],
    ["Surgical Reflexes Spliced", "+" + STATE.diff_v0_to_v3.added_nodes.length + " nodes", "0 nominal nodes modified", false],
    ["Co-Resident VRAM Free", STATE.vram.vram_free_gb + " / " + STATE.vram.vram_total_gb + " GB", "PPLX 27B + Sim + ZED local", false]
  ];
  document.getElementById("kpi-row").innerHTML = items.map(([label, val, sub, em]) => `
    <div class="kpi">
      <div class="kpi-label">${{label}}</div>
      <div class="kpi-val ${{em ? "emerald" : ""}}">${{val}}</div>
      <div class="kpi-sub">${{sub}}</div>
    </div>
  `).join("");
}}

function renderTabs() {{
  const pairs = [["v0","v1"], ["v0","v2"], ["v0","v3"], ["v1","v2"], ["v2","v3"]];
  document.getElementById("diff-tabs").innerHTML = pairs.map(([a, b]) => `
    <button class="tab-btn ${{ACTIVE_PAIR[0]===a && ACTIVE_PAIR[1]===b ? "active" : ""}}"
      onclick="selectPair('${{a}}','${{b}}')">${{a}} &rarr; ${{b}}</button>
  `).join("");

  const vers = ["v0", "v1", "v2", "v3"];
  document.getElementById("board-ver-tabs").innerHTML = vers.map(v => `
    <button class="tab-btn ${{BOARD_VERSION===v ? "active" : ""}}"
      onclick="selectBoardVersion('${{v}}')">${{v}}</button>
  `).join("");
}}

function selectPair(a, b) {{
  ACTIVE_PAIR = [a, b];
  renderTabs();
  renderDAG();
}}

function selectBoardVersion(v) {{
  BOARD_VERSION = v;
  renderTabs();
  renderTaskboard();
}}

function inspectNode(nid) {{
  const g = STATE.graphs[ACTIVE_PAIR[1]];
  const node = g.nodes[nid];
  if (!node) return;
  const before = STATE.graphs[ACTIVE_PAIR[0]];
  const isNew = !(nid in before.nodes);
  document.getElementById("node-inspector").innerHTML =
    `<strong>${{node.node_id}}</strong> (${{node.skill}}) &middot; role=${{node.role}} &middot; connector=${{node.connector}} &middot; ` +
    `status=${{isNew ? "SPLICED IN " + ACTIVE_PAIR[1] : "UNCHANGED NOMINAL"}}<br/>` +
    `params: ${{JSON.stringify(node.params)}}`;
}}

function renderDAG() {{
  const gBefore = STATE.graphs[ACTIVE_PAIR[0]];
  const gAfter = STATE.graphs[ACTIVE_PAIR[1]];
  const w = 785, h = 368;
  const boxW = 108, boxH = 44;

  const posOf = (nid) => SPINE_POS[nid] || REFLEX_POS[nid] || {{ x: 400, y: 200 }};
  let edgesSvg = "";
  let nodesSvg = "";

  for (const edge of gAfter.edges) {{
    const p1 = posOf(edge.source);
    const p2 = posOf(edge.target);
    const isAdded = !gBefore.edges.some(e => e.edge_id === edge.edge_id);
    const isFault = edge.condition.startsWith("on_fault:");
    const stroke = isFault ? "#ef4444" : (edge.is_reflex ? "#52a65a" : "#3a3a4d");
    const dash = isFault ? 'stroke-dasharray="5 3"' : "";
    const width = isAdded ? 2.4 : (edge.is_reflex ? 1.8 : 1.6);

    const x1 = p1.x + (p2.x > p1.x ? boxW / 2 : 0);
    const y1 = p1.y + (p2.y > p1.y ? boxH / 2 : (p2.y < p1.y ? -boxH / 2 : 0));
    const x2 = p2.x + (p2.x > p1.x ? -boxW / 2 : 0);
    const y2 = p2.y + (p2.y > p1.y ? -boxH / 2 : (p2.y < p1.y ? boxH / 2 : 0));
    const mx = (x1 + x2) / 2;
    const my = (y1 + y2) / 2;
    const d = (p1.y === p2.y)
      ? `M ${{x1}} ${{y1}} L ${{x2}} ${{y2}}`
      : `M ${{p1.x}} ${{y1}} Q ${{mx}} ${{y2}}, ${{x2}} ${{p2.y}}`;

    edgesSvg += `<path d="${{d}}" fill="none" stroke="${{stroke}}" stroke-width="${{width}}" ${{dash}} marker-end="url(#arrow-${{isFault ? 'fault' : (edge.is_reflex ? 'rx' : 'nom')}})" />`;
    if (edge.is_reflex && edge.label) {{
      edgesSvg += `<rect x="${{mx - 44}}" y="${{my - 10}}" width="88" height="17" rx="5" fill="#09090d" stroke="${{stroke}}" stroke-width="1"/>`;
      edgesSvg += `<text x="${{mx}}" y="${{my + 2}}" text-anchor="middle" fill="${{isFault ? '#fca5a5' : '#86d68e'}}" font-size="9" font-family="monospace">${{edge.label}}</text>`;
    }}
  }}

  for (const [nid, node] of Object.entries(gAfter.nodes)) {{
    const p = posOf(nid);
    const isAdded = !(nid in gBefore.nodes);
    const isRx = node.role === "reflex";
    const fill = isRx ? (isAdded ? "rgba(82,166,90,0.20)" : "rgba(82,166,90,0.10)") : "#111118";
    const stroke = isRx ? "#52a65a" : "#2c2c3a";
    const sw = isAdded ? 2.4 : 1.4;
    const shortSkill = node.skill.length > 17 ? node.skill.slice(0, 16) + "…" : node.skill;
    nodesSvg += `
      <g style="cursor:pointer" onclick="inspectNode('${{nid}}')">
        <rect x="${{p.x - boxW/2}}" y="${{p.y - boxH/2}}" width="${{boxW}}" height="${{boxH}}" rx="9" fill="${{fill}}" stroke="${{stroke}}" stroke-width="${{sw}}"/>
        <text x="${{p.x}}" y="${{p.y - 4}}" text-anchor="middle" fill="#f4f4f6" font-size="10.2" font-weight="600">${{shortSkill}}</text>
        <text x="${{p.x}}" y="${{p.y + 11}}" text-anchor="middle" fill="${{isRx ? '#86d68e' : '#8e8e9c'}}" font-size="8.6" font-family="monospace">${{nid}}</text>
      </g>
    `;
  }}

  document.getElementById("dag-container").innerHTML = `
    <svg viewBox="0 0 ${{w}} ${{h}}" width="100%" height="auto">
      <defs>
        <marker id="arrow-nom" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#4d4d63"/>
        </marker>
        <marker id="arrow-fault" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#ef4444"/>
        </marker>
        <marker id="arrow-rx" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#52a65a"/>
        </marker>
      </defs>
      ${{edgesSvg}}
      ${{nodesSvg}}
    </svg>
  `;
}}

function heatColor(pct) {{
  if (pct >= 90) return ["#143519", "#52a65a", "#86d68e"];
  if (pct >= 50) return ["#352811", "#f59e0b", "#fcd34d"];
  return ["#381417", "#ef4444", "#fca5a5"];
}}

function renderTaskboard() {{
  const step = STATE.progression.find(s => s.version === BOARD_VERSION) || STATE.progression[0];
  const byBay = step.by_bay;
  const cols = [
    {{ id: "bay1", label: "Bay 1 · Nominal", sub: "0.40 mm · μ=0.42", x: 90 }},
    {{ id: "bay2", label: "Bay 2 · Tight-Fit", sub: "0.15 mm · μ=0.16", x: 240 }},
    {{ id: "bay3", label: "Bay 3 · Crowded", sub: "4 mm pitch boots", x: 390 }}
  ];
  let svg = `<rect x="18" y="14" width="444" height="216" rx="14" fill="#0d0d13" stroke="#252533" stroke-width="2"/>`;
  svg += `<text x="34" y="34" fill="#8e8e9c" font-size="10" font-family="monospace">180 × 120 × 28 mm · 3xSFP (13.9×9.2) + 3xSC (9.4×9.4 keyed)</text>`;

  for (const col of cols) {{
    svg += `<text x="${{col.x}}" y="56" text-anchor="middle" fill="#e4e4ec" font-size="10.5" font-weight="600">${{col.label}}</text>`;
    svg += `<text x="${{col.x}}" y="69" text-anchor="middle" fill="#8e8e9c" font-size="8.8" font-family="monospace">${{col.sub}}</text>`;

    for (const [rowIdx, conn] of [[0, "sfp"], [1, "sc"]]) {{
      const bid = `${{col.id}}_${{conn}}`;
      const stat = byBay[bid] || {{ passed: 0, total: 0, pass_rate_pct: 0 }};
      const [fill, stroke, txt] = heatColor(stat.pass_rate_pct);
      const y = rowIdx === 0 ? 84 : 154;
      const bw = conn === "sfp" ? 88 : 66;
      const bh = 52;

      if (col.id === "bay3") {{
        // Draw protruding occupied neighbor modules at 4 mm pitch
        svg += `<rect x="${{col.x - bw/2 - 18}}" y="${{y + 4}}" width="12" height="${{bh - 8}}" rx="3" fill="#231719" stroke="#ef4444" stroke-width="1" stroke-dasharray="2 2"/>`;
        svg += `<rect x="${{col.x + bw/2 + 6}}" y="${{y + 4}}" width="12" height="${{bh - 8}}" rx="3" fill="#231719" stroke="#ef4444" stroke-width="1" stroke-dasharray="2 2"/>`;
      }}
      svg += `<rect x="${{col.x - bw/2}}" y="${{y}}" width="${{bw}}" height="${{bh}}" rx="8" fill="${{fill}}" stroke="${{stroke}}" stroke-width="2"/>`;
      svg += `<text x="${{col.x}}" y="${{y + 21}}" text-anchor="middle" fill="#f4f4f6" font-size="10" font-weight="600">${{conn.toUpperCase()}}</text>`;
      svg += `<text x="${{col.x}}" y="${{y + 39}}" text-anchor="middle" fill="${{txt}}" font-size="11.5" font-weight="700" font-family="monospace">${{stat.pass_rate_pct}}%</text>`;
    }}
  }}
  document.getElementById("taskboard-container").innerHTML = `<svg viewBox="0 0 480 244" width="100%">${{svg}}</svg>`;

  const rows = Object.entries(byBay).map(([bid, st]) => `
    <tr>
      <td class="mono">${{bid}}</td>
      <td>${{st.passed}} / ${{st.total}}</td>
      <td class="mono" style="color:${{st.pass_rate_pct >= 90 ? '#86d68e' : (st.pass_rate_pct >= 50 ? '#fcd34d' : '#fca5a5')}}">${{st.pass_rate_pct}}%</td>
    </tr>
  `).join("");
  document.getElementById("bay-table").innerHTML = `
    <thead><tr><th>Bay (${{BOARD_VERSION}})</th><th>Passed</th><th>Rate</th></tr></thead>
    <tbody>${{rows}}</tbody>
  `;
}}

function renderChart() {{
  const steps = STATE.progression;
  const w = 540, h = 230, padL = 46, padR = 24, padT = 22, padB = 38;
  const plotW = w - padL - padR, plotH = h - padT - padB;
  const xAt = (i) => padL + (i / (steps.length - 1)) * plotW;
  const yAt = (pct) => padT + plotH - (pct / 100.0) * plotH;

  let grid = "";
  for (const pct of [0, 25, 50, 75, 100]) {{
    const y = yAt(pct);
    grid += `<line x1="${{padL}}" y1="${{y}}" x2="${{w - padR}}" y2="${{y}}" stroke="#1b1b24" stroke-width="1"/>`;
    grid += `<text x="${{padL - 8}}" y="${{y + 3}}" text-anchor="end" fill="#8e8e9c" font-size="9.5" font-family="monospace">${{pct}}%</text>`;
  }}

  const pertPts = steps.map((s, i) => `${{xAt(i)}},${{yAt(s.perturbed_pass_rate_pct)}}`).join(" ");
  const nomPts = steps.map((s, i) => `${{xAt(i)}},${{yAt(s.nominal_pass_rate_pct)}}`).join(" ");

  let markers = "";
  steps.forEach((s, i) => {{
    const x = xAt(i);
    const yp = yAt(s.perturbed_pass_rate_pct);
    const yn = yAt(s.nominal_pass_rate_pct);
    markers += `<circle cx="${{x}}" cy="${{yp}}" r="5" fill="#52a65a" stroke="#050505" stroke-width="2"/>`;
    markers += `<text x="${{x}}" y="${{yp - 10}}" text-anchor="middle" fill="#86d68e" font-size="10.5" font-weight="700" font-family="monospace">${{s.perturbed_pass_rate_pct}}%</text>`;
    markers += `<circle cx="${{x}}" cy="${{yn}}" r="4" fill="#38bdf8" stroke="#050505" stroke-width="1.5"/>`;
    markers += `<text x="${{x}}" y="${{h - 12}}" text-anchor="middle" fill="#d4d4dc" font-size="10.5" font-family="monospace">${{s.version}} (+${{s.reflex_count}}rx)</text>`;
  }});

  document.getElementById("chart-container").innerHTML = `
    <svg viewBox="0 0 ${{w}} ${{h}}" width="100%">
      ${{grid}}
      <polyline points="${{nomPts}}" fill="none" stroke="#38bdf8" stroke-width="2" stroke-dasharray="5 4"/>
      <polyline points="${{pertPts}}" fill="none" stroke="#52a65a" stroke-width="3"/>
      ${{markers}}
    </svg>
    <div class="legend" style="margin-top:4px">
      <span><i class="swatch" style="background:#52a65a"></i>Perturbed Gauntlet (36 trials)</span>
      <span><i class="swatch" style="background:#38bdf8"></i>Bay 1 Nominal Lock (12 trials, 0% regression)</span>
    </div>
  `;
}}

function renderVRAM() {{
  const v = STATE.vram;
  document.getElementById("vram-source-pill").textContent = v.telemetry_source === "nvidia_smi_live" ? "LIVE nvidia-smi" : "RTX PRO 6000 Profile";
  document.getElementById("vram-subtitle").textContent = `${{v.gpu_name}} — ${{v.vram_used_gb}} GB used / ${{v.vram_total_gb}} GB total (${{v.vram_free_gb}} GB free headroom)`;

  const alloc = v.allocations_gb || {{}};
  const pplx = alloc.pplx_27b_local || 18.4;
  const sim = alloc.physics_sim || alloc.sim_and_perception || 11.2;
  const zed = alloc.zed_perception || 0;
  const free = v.vram_free_gb;
  const tot = v.vram_total_gb || 96.0;

  document.getElementById("vram-bar").innerHTML = `
    <div style="width:${{(pplx/tot)*100}}%;background:#52a65a" title="PPLX 27B: ${{pplx}} GB"></div>
    <div style="width:${{(sim/tot)*100}}%;background:#38bdf8" title="Physics Sim: ${{sim}} GB"></div>
    <div style="width:${{(zed/tot)*100}}%;background:#a78bfa" title="ZED Perception: ${{zed}} GB"></div>
    <div style="width:${{(free/tot)*100}}%;background:#181822" title="Free Headroom: ${{free}} GB"></div>
  `;

  const rows = [
    ["PPLX 27B Local", pplx + " GB", "#86d68e"],
    ["Sim / RoboSim", sim + " GB", "#7dd3fc"],
    ["ZED Perception", zed + " GB", "#c4b5fd"],
    ["Free Headroom", free + " GB", "#d4d4dc"]
  ];
  document.getElementById("vram-rows").innerHTML = rows.map(([k, val, col]) => `
    <div class="vram-item"><span>${{k}}</span><strong class="mono" style="color:${{col}}">${{val}}</strong></div>
  `).join("");

  const calRows = STATE.calibrations.map(c => `
    <tr>
      <td class="mono">${{c.bay_id}}</td>
      <td class="mono" style="color:#fca5a5">${{c.primary_fault}}</td>
      <td class="mono">μ=${{c.inferred_perturbation.friction_mu}}, nb=${{c.inferred_perturbation.occupied_neighbors}}</td>
      <td class="mono" style="color:#86d68e">${{(c.sim_match_score * 100).toFixed(1)}}%</td>
    </tr>
  `).join("");
  document.getElementById("cal-table").innerHTML = `
    <thead><tr><th>Calibrated Bay</th><th>Primary Fault</th><th>Inferred Residual</th><th>Sim Match</th></tr></thead>
    <tbody>${{calRows}}</tbody>
  `;
}}

function renderAll() {{
  renderKPIs();
  renderTabs();
  renderDAG();
  renderTaskboard();
  renderChart();
  renderVRAM();
}}

document.getElementById("rerun-btn").addEventListener("click", async () => {{
  const btn = document.getElementById("rerun-btn");
  btn.textContent = "Running Gauntlet...";
  try {{
    const res = await fetch("/api/run-gauntlet", {{ method: "POST" }});
    if (res.ok) {{
      STATE = await res.json();
      renderAll();
    }}
  }} finally {{
    btn.textContent = "Re-run v0 → v3 Gauntlet";
  }}
}});

renderAll();
</script>
</body>
</html>
"""


def create_server(
    host: str = "0.0.0.0",
    port: int = 8081,
    state_dir: str | Path = "outputs",
    engine: EngineName = "mujoco",
) -> ThreadingHTTPServer:
    """Create a configured stdlib HTTP server for the ReflexGraph dashboard."""
    state_holder: dict[str, Any] = {"state": load_or_generate_state(state_dir, engine=engine)}

    class ReflexGraphHandler(BaseHTTPRequestHandler):
        def _send_bytes(self, body: bytes, content_type: str, status: int = HTTPStatus.OK) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            if self.path in ("/", "/index.html"):
                html = render_dashboard_html(state_holder["state"]).encode("utf-8")
                self._send_bytes(html, "text/html; charset=utf-8")
            elif self.path == "/api/state":
                body = json.dumps(state_holder["state"]).encode("utf-8")
                self._send_bytes(body, "application/json; charset=utf-8")
            elif self.path == "/api/health":
                body = json.dumps({"status": "ok", "project": "reflexgraph"}).encode("utf-8")
                self._send_bytes(body, "application/json; charset=utf-8")
            else:
                self._send_bytes(b'{"error":"not_found"}', "application/json", HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            if self.path == "/api/run-gauntlet":
                tb = build_default_taskboard()
                phys = PhysicsEngine(engine=engine)
                state_holder["state"] = run_full_gauntlet(tb, phys, out_dir=state_dir)
                body = json.dumps(state_holder["state"]).encode("utf-8")
                self._send_bytes(body, "application/json; charset=utf-8")
            else:
                self._send_bytes(b'{"error":"not_found"}', "application/json", HTTPStatus.NOT_FOUND)

        def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A002
            # Suppress noisy stderr access logs during interactive use
            return

    return ThreadingHTTPServer((host, port), ReflexGraphHandler)


def serve_dashboard(
    host: str = "0.0.0.0",
    port: int = 8081,
    state_dir: str | Path = "outputs",
    engine: EngineName = "mujoco",
) -> None:
    """Run the localhost ReflexGraph web dashboard until interrupted."""
    server = create_server(host=host, port=port, state_dir=state_dir, engine=engine)
    print(f"ReflexGraph Dashboard listening at http://{host}:{port} (0 external CDNs)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
