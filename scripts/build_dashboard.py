"""Build the static verification dashboard (dashboard/index.html). From the repo root:

    python scripts/run_poisson_study.py      # measured data   -> results/
    python scripts/run_verification.py       # physics checks  -> reports/
    python scripts/run_ai_evaluation.py      # grader results  -> reports/
    python scripts/make_plots.py             # figures         -> figures/
    python scripts/build_dashboard.py        # this page

The dashboard only *displays* files those scripts wrote. It computes nothing,
so it cannot show a number that was not measured. It refuses to build if the
verification report is not PASS or the AI evaluation has mismatches.
The output is one self-contained HTML file (figures embedded), viewable offline.
"""

import base64
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dashboard" / "index.html"

FIGURES = [
    ("poisson_convergence.png", "Poisson mesh-refinement study (FD, FEM P1, FEM P2)"),
    ("poisson_fem_mesh.png", "Gmsh triangular mesh and P1 nodal error field"),
    ("poisson_fields.png", "Analytical vs numerical solution and FD error field"),
    ("orbit_convergence.png", "Orbit integrators: observed order of accuracy"),
    ("orbit_energy_longrun.png", "Orbit: long-run energy error"),
    ("oscillator.png", "Damped oscillator: under-, critically and overdamped"),
    ("heat1d.png", "Heat equation: FTCS stable vs unstable"),
]


def read_json(rel: str) -> dict:
    path = ROOT / rel
    if not path.exists():
        sys.exit(f"missing {rel}: run the scripts listed in this file's docstring first")
    return json.loads(path.read_text())


def esc(x) -> str:
    return html.escape(str(x))


def fmt_value(value) -> str:
    """Measured value for display: None -> dash; non-finite values arrive as strings ("inf")."""
    if value is None:
        return "—"
    if isinstance(value, str):
        return value
    return f"{value:.3g}"


def img(name: str) -> str:
    data = base64.b64encode((ROOT / "figures" / name).read_bytes()).decode()
    return f"data:image/png;base64,{data}"


def main() -> int:
    ver = read_json("reports/verification_report.json")
    ai = read_json("reports/ai_evaluation.json")
    fd = read_json("results/poisson_fd.json")
    fem = read_json("results/poisson_fem.json")

    # Gate: presentation only after numerical verification passes.
    if ver["overall"] != "PASS":
        sys.exit(f"verification overall = {ver['overall']}: dashboard not built")
    if ai["mismatches"]:
        sys.exit(f"AI evaluation has {ai['mismatches']} mismatches: dashboard not built")

    # Convergence series for the interactive chart: exactly the measured rows.
    series = [{"name": "FD 5-point", "rows": [
        {"h": r["h"], "size": f"n = {r['n']} ({r['unknowns']} unknowns)", **r["errors"]} for r in fd["rows"]],
        "orders": {k: v["fitted"] for k, v in fd["orders"].items()}}]
    if fem["status"] == "OK":
        for p, d in fem["degrees"].items():
            series.append({"name": f"FEM P{p}", "rows": [
                {"h": r["h_max"], "size": f"{r['n_cells']} cells, {r['n_dofs']} dofs", **r["errors"]}
                for r in d["rows"]], "orders": {k: v["fitted"] for k, v in d["orders"].items()}})

    n = ver["counts"]
    md = ver["metadata"]
    status_rows = "\n".join(
        f'<tr><td><span class="st st-{esc(c["status"]).lower()}">{esc(c["status"])}</span></td>'
        f'<td>{esc(c["category"])}</td><td>{esc(c["name"])}</td>'
        f'<td class="num">{esc(fmt_value(c["value"]))}</td>'
        f'<td class="num">{esc(c["threshold"] or "—")}</td><td class="dim">{esc(c["detail"])}</td></tr>'
        for c in ver["checks"])
    ai_rows = "\n".join(
        f'<tr><td>{esc(e["task"].replace("_", " "))}</td><td><code>{esc(e["candidate"])}</code></td>'
        f'<td>{esc(e["kind"])}</td><td class="num">{e["score"]}/{e["max_score"]}</td><td>'
        + " ".join(f'<span class="st st-{s.lower()}">{c.upper()} {s}</span>' for c, s in e["criteria"].items())
        + f'</td><td>{"yes" if e["matches_expectation"] else "NO"}</td></tr>'
        for e in ai["results"])
    figs = "\n".join(
        f'<figure class="plate"><img src="{img(f)}" alt="{esc(cap)}"><figcaption>{esc(cap)}</figcaption></figure>'
        for f, cap in FIGURES if (ROOT / "figures" / f).exists())
    fem_note = ("FEniCSx + Gmsh results: <b>executed</b> "
                f"(dolfinx {esc(fem['metadata']['packages'].get('fenics-dolfinx'))}, "
                f"gmsh {esc(fem['metadata']['packages'].get('gmsh'))}, measured {esc(fem['metadata']['timestamp_utc'])})"
                if fem["status"] == "OK" else f"FEniCSx + Gmsh: <b>SKIPPED</b> — {esc(fem.get('reason'))}")

    page = TEMPLATE
    for key, val in {
        "%%OVERALL_CLASS%%": esc(ver["overall"].lower()), "%%OVERALL%%": esc(ver["overall"]), "%%NPASS%%": str(n["PASS"]), "%%NFAIL%%": str(n["FAIL"]),
        "%%NERR%%": str(n["ERROR"]), "%%NSKIP%%": str(n["SKIPPED"]),
        "%%AIOK%%": str(len(ai["results"]) - ai["mismatches"]), "%%AITOTAL%%": str(len(ai["results"])),
        "%%TIME%%": esc(md["timestamp_utc"]), "%%COMMIT%%": esc(md["git_commit"]),
        "%%PY%%": esc(md["python"]), "%%PLATFORM%%": esc(md["platform"]),
        "%%PKGS%%": esc(", ".join(f"{k} {v}" for k, v in md["packages"].items() if v)),
        "%%FEMNOTE%%": fem_note, "%%STATUSROWS%%": status_rows, "%%AIROWS%%": ai_rows, "%%FIGS%%": figs,
        "%%SERIES%%": json.dumps(series).replace("</", "<\\/"),
    }.items():
        page = page.replace(key, val)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(page)
    print(f"Wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.1f} MB)")
    return 0


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Physics verification dashboard</title>
<style>
  :root {
    --bg: #0b0f14; --surface: #0f1419; --surface-2: #151c23; --line: #24303b;
    --ink: #e6edf3; --ink-2: #9aa7b2; --accent: #22d3ee;
    --s1: #338ced; --s2: #e76624; --s3: #00a888;
    --good: #0aac23; --warning: #fbb315; --serious: #f18a59; --critical: #dc3c3d;
    --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--ink);
         font: 14px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }
  header { border-bottom: 1px solid var(--line); padding: 20px 32px; display: flex;
           align-items: baseline; gap: 16px; flex-wrap: wrap; }
  header h1 { font-size: 18px; margin: 0; letter-spacing: .02em; }
  header h1 span { color: var(--accent); font-family: var(--mono); font-weight: 500; }
  header .meta { color: var(--ink-2); font-family: var(--mono); font-size: 12px; }
  main { padding: 24px 32px 48px; max-width: 1400px; margin: 0 auto; }
  section { margin-top: 32px; }
  h2 { font-size: 13px; text-transform: uppercase; letter-spacing: .12em; color: var(--ink-2);
       margin: 0 0 12px; font-weight: 600; }
  h2::before { content: ""; display: inline-block; width: 8px; height: 8px; margin-right: 8px;
               background: var(--accent); border-radius: 2px; }
  .tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }
  .tile { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 14px 16px; }
  .tile .k { color: var(--ink-2); font-size: 12px; }
  .tile .v { font-family: var(--mono); font-size: 26px; margin-top: 4px; }
  .note { color: var(--ink-2); font-size: 13px; margin: 8px 0 0; }
  .card { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 16px; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { text-align: left; padding: 7px 10px; border-bottom: 1px solid var(--line); vertical-align: top; }
  th { color: var(--ink-2); font-weight: 600; font-size: 12px; position: sticky; top: 0; background: var(--surface); }
  td.num { font-family: var(--mono); white-space: nowrap; }
  td.dim { color: var(--ink-2); }
  code { font-family: var(--mono); font-size: 12px; color: var(--ink); }
  .scroll { max-height: 520px; overflow: auto; }
  .st { font-family: var(--mono); font-size: 11px; padding: 1px 6px; border-radius: 4px;
        border: 1px solid; white-space: nowrap; display: inline-block; margin: 1px 0; }
  .st-pass { color: var(--good); border-color: var(--good); }
  .st-pass::before { content: "✓ "; }
  .st-fail { color: var(--critical); border-color: var(--critical); }
  .st-fail::before { content: "✗ "; }
  .st-skipped { color: var(--warning); border-color: var(--warning); }
  .st-skipped::before { content: "– "; }
  .st-error { color: var(--serious); border-color: var(--serious); }
  .st-error::before { content: "! "; }
  .controls { display: flex; gap: 6px; margin-bottom: 10px; }
  .controls button { background: var(--surface-2); color: var(--ink-2); border: 1px solid var(--line);
                     border-radius: 6px; padding: 5px 12px; font: inherit; font-size: 13px; cursor: pointer; }
  .controls button[aria-pressed="true"] { color: var(--ink); border-color: var(--accent); }
  #chart { width: 100%; height: 420px; display: block; }
  #chart text { fill: var(--ink-2); font-size: 11px; font-family: var(--mono); }
  #chart .grid line { stroke: var(--line); }
  #tip { position: fixed; pointer-events: none; background: var(--surface-2); border: 1px solid var(--line);
         border-radius: 6px; padding: 8px 10px; font-size: 12px; font-family: var(--mono); display: none; z-index: 5; }
  .legend { display: flex; gap: 18px; flex-wrap: wrap; font-size: 13px; margin-top: 6px; color: var(--ink); }
  .legend i { display: inline-block; width: 14px; height: 3px; border-radius: 2px; vertical-align: middle; margin-right: 6px; }
  .plates { display: grid; grid-template-columns: repeat(auto-fit, minmax(560px, 1fr)); gap: 16px; }
  .plate { margin: 0; background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 10px; }
  .plate img { width: 100%; display: block; border-radius: 4px; background: #fff; }
  .plate figcaption { color: var(--ink-2); font-size: 12px; padding: 8px 4px 0; }
  footer { color: var(--ink-2); font-size: 12px; font-family: var(--mono); padding: 0 32px 32px; max-width: 1400px; margin: 0 auto; }
</style>
</head>
<body>
<header>
  <h1>Physics verification lab <span>/ dashboard</span></h1>
  <div class="meta">generated %%TIME%% UTC · commit %%COMMIT%%</div>
</header>
<main>
  <section>
    <h2>Verification status</h2>
    <div class="tiles">
      <div class="tile"><div class="k">Overall</div><div class="v"><span class="st st-%%OVERALL_CLASS%%">%%OVERALL%%</span></div></div>
      <div class="tile"><div class="k">Checks passed</div><div class="v">%%NPASS%%</div></div>
      <div class="tile"><div class="k">Failed</div><div class="v">%%NFAIL%%</div></div>
      <div class="tile"><div class="k">Errors</div><div class="v">%%NERR%%</div></div>
      <div class="tile"><div class="k">Skipped (not verified)</div><div class="v">%%NSKIP%%</div></div>
      <div class="tile"><div class="k">AI grader results as documented</div><div class="v">%%AIOK%%/%%AITOTAL%%</div></div>
    </div>
    <p class="note">%%FEMNOTE%%. Every value on this page is read from files written by the repo's scripts; nothing is typed in by hand.</p>
  </section>

  <section>
    <h2>Poisson benchmark — mesh refinement (measured)</h2>
    <div class="card">
      <div class="controls" role="group" aria-label="Error norm">
        <button data-norm="l2" aria-pressed="true">L² error</button>
        <button data-norm="energy" aria-pressed="false">Energy (H¹) error</button>
        <button data-norm="max" aria-pressed="false">Max nodal error</button>
      </div>
      <svg id="chart" role="img" aria-label="Log-log plot of error versus mesh size"></svg>
      <div class="legend" id="legend"></div>
      <p class="note">u = sin(πx) sin(πy) on the unit square, −Δu = 2π² u, u = 0 on the boundary. h is 1/n for FD and the maximum cell diameter for FEM. The fitted order is the least-squares slope of log(error) vs log(h). The full numbers are in the table below.</p>
      <div class="scroll" style="max-height:260px"><table id="convtable"></table></div>
    </div>
  </section>

  <section>
    <h2>Figures</h2>
    <div class="plates">%%FIGS%%</div>
  </section>

  <section>
    <h2>Physics verification checks</h2>
    <div class="card scroll"><table>
      <thead><tr><th>Status</th><th>Category</th><th>Check</th><th>Measured</th><th>Threshold</th><th>Detail</th></tr></thead>
      <tbody>%%STATUSROWS%%</tbody></table></div>
  </section>

  <section>
    <h2>AI evaluation — graders run on reference and flawed answers</h2>
    <div class="card scroll"><table>
      <thead><tr><th>Task</th><th>Candidate</th><th>Kind</th><th>Score</th><th>Criteria</th><th>Matches critique</th></tr></thead>
      <tbody>%%AIROWS%%</tbody></table></div>
  </section>
</main>
<footer>Python %%PY%% · %%PLATFORM%%<br>%%PKGS%%</footer>
<div id="tip"></div>
<script>
const SERIES = %%SERIES%%;
const COLORS = ["#338ced", "#e76624", "#00a888"];
const DASH = ["", "6 4", "2 3"];
const NORMS = { l2: "L² error", energy: "energy (H¹) error", max: "max nodal error" };
const svg = document.getElementById("chart"), tip = document.getElementById("tip");
const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs, parent) { const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]); parent.appendChild(e); return e; }
const fmt = v => v.toExponential(2);

function draw(norm) {
  svg.innerHTML = "";
  const W = svg.clientWidth, H = svg.clientHeight, m = { l: 64, r: 120, t: 12, b: 40 };
  const pts = SERIES.flatMap(s => s.rows.map(r => [r.h, r[norm]]));
  const lx = pts.map(p => Math.log10(p[0])), ly = pts.map(p => Math.log10(p[1]));
  const x0 = Math.floor(Math.min(...lx) * 2) / 2, x1 = Math.ceil(Math.max(...lx) * 2) / 2;
  const y0 = Math.floor(Math.min(...ly)), y1 = Math.ceil(Math.max(...ly));
  const X = h => m.l + (Math.log10(h) - x0) / (x1 - x0) * (W - m.l - m.r);
  const Y = e => H - m.b - (Math.log10(e) - y0) / (y1 - y0) * (H - m.t - m.b);
  const g = el("g", { class: "grid" }, svg);
  for (let d = y0; d <= y1; d++) {
    el("line", { x1: m.l, x2: W - m.r, y1: Y(10 ** d), y2: Y(10 ** d) }, g);
    el("text", { x: m.l - 8, y: Y(10 ** d) + 4, "text-anchor": "end" }, svg).textContent = "1e" + d;
  }
  for (let d = Math.ceil(x0); d <= Math.floor(x1); d++) {
    el("line", { x1: X(10 ** d), x2: X(10 ** d), y1: m.t, y2: H - m.b }, g);
    el("text", { x: X(10 ** d), y: H - m.b + 16, "text-anchor": "middle" }, svg).textContent = "1e" + d;
  }
  el("text", { x: (m.l + W - m.r) / 2, y: H - 6, "text-anchor": "middle" }, svg).textContent = "mesh size h";
  const legend = document.getElementById("legend"); legend.innerHTML = "";
  SERIES.forEach((s, i) => {
    const c = COLORS[i], path = s.rows.map((r, k) => (k ? "L" : "M") + X(r.h) + "," + Y(r[norm])).join("");
    el("path", { d: path, fill: "none", stroke: c, "stroke-width": 2, "stroke-dasharray": DASH[i] }, svg);
    s.rows.forEach(r => {
      el("circle", { cx: X(r.h), cy: Y(r[norm]), r: 4.5, fill: c, stroke: "#0f1419", "stroke-width": 2 }, svg);
      const hit = el("circle", { cx: X(r.h), cy: Y(r[norm]), r: 12, fill: "transparent" }, svg);
      hit.addEventListener("mousemove", ev => { tip.style.display = "block";
        tip.style.left = ev.clientX + 14 + "px"; tip.style.top = ev.clientY + 14 + "px";
        tip.innerHTML = `<b>${s.name}</b><br>h = ${r.h.toFixed(5)}<br>${NORMS[norm]} = ${fmt(r[norm])}<br>${r.size}`; });
      hit.addEventListener("mouseleave", () => tip.style.display = "none");
    });
    const last = s.rows[0];  // coarsest mesh: right-hand end of the line
    el("text", { x: X(last.h) + 10, y: Y(last[norm]) + 4, style: "fill:#e6edf3" }, svg)
      .textContent = `${s.name} · p=${s.orders[norm].toFixed(2)}`;
    legend.insertAdjacentHTML("beforeend",
      `<span><i style="background:${c}"></i>${s.name}: fitted order ${s.orders[norm].toFixed(2)}</span>`);
  });
  const t = document.getElementById("convtable");
  t.innerHTML = "<thead><tr><th>Method</th><th>h</th><th>Size</th><th>L²</th><th>Energy</th><th>Max</th></tr></thead><tbody>" +
    SERIES.flatMap(s => s.rows.map(r => `<tr><td>${s.name}</td><td class="num">${r.h.toFixed(5)}</td><td>${r.size}</td>` +
      `<td class="num">${fmt(r.l2)}</td><td class="num">${fmt(r.energy)}</td><td class="num">${fmt(r.max)}</td></tr>`)).join("") + "</tbody>";
}
let current = "l2";
document.querySelectorAll(".controls button").forEach(b => b.addEventListener("click", () => {
  document.querySelectorAll(".controls button").forEach(x => x.setAttribute("aria-pressed", x === b));
  current = b.dataset.norm; draw(current); }));
window.addEventListener("resize", () => draw(current));
draw(current);
</script>
</body>
</html>
"""

if __name__ == "__main__":
    sys.exit(main())
