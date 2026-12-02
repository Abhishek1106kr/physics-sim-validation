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
        f'<tr data-status="{esc(c["status"])}" data-cat="{esc(c["category"])}"><td><span class="st st-{esc(c["status"]).lower()}">{esc(c["status"])}</span></td>'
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
        f'<figure class="plate rv"><button type="button" aria-label="Enlarge: {esc(cap)}"><img src="{img(f)}" alt="{esc(cap)}"></button>'
        f'<figcaption><b>Plate {i}</b>{esc(cap)}</figcaption></figure>'
        for i, (f, cap) in enumerate(FIGURES, 1) if (ROOT / "figures" / f).exists())
    fem_note = ("FEniCSx + Gmsh results: <b>executed</b> "
                f"(dolfinx {esc(fem['metadata']['packages'].get('fenics-dolfinx'))}, "
                f"gmsh {esc(fem['metadata']['packages'].get('gmsh'))}, measured {esc(fem['metadata']['timestamp_utc'])})"
                if fem["status"] == "OK" else f"FEniCSx + Gmsh: <b>SKIPPED</b> — {esc(fem.get('reason'))}")

    page = TEMPLATE
    for key, val in {
        "%%OVERALL_CLASS%%": esc(ver["overall"].lower()), "%%OVERALL%%": esc(ver["overall"]), "%%NPASS%%": str(n["PASS"]), "%%NFAIL%%": str(n["FAIL"]),
        "%%NERR%%": str(n["ERROR"]), "%%NSKIP%%": str(n["SKIPPED"]),
        "%%AIOK%%": str(len(ai["results"]) - ai["mismatches"]), "%%AITOTAL%%": str(len(ai["results"])),
        "%%TIME%%": esc(md["timestamp_utc"]),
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
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#f5f2ea">
<title>Physics Verification Lab</title>
<style>
  /* ---- Design tokens: every colour, size and font below comes from here. ---- */
  :root {
    --paper: #f5f2ea;  --paper-2: #ece8dc;  --white: #fdfcf8;
    --ink: #1c1b18;    --graphite: #55534c; --rule: #cdc7b8;
    --accent: #b4401c;                       /* the one scientific accent: oxide vermilion */
    --s-fd: #1f4e79;   --s-p1: #b4401c;  --s-p2: #17705f;   /* method series (also differ by marker + dash) */
    --pass: #2d6a3a;   --fail: #a3262a;  --skip: #85630f;   --err: #8a3b12;
    --serif: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
    --sans: system-ui, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif;
    --mono: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
    --u: 8px;                                /* spacing unit */
    --rail: 212px;
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; scroll-padding-top: calc(var(--u) * 3); }
  body { margin: 0; background: var(--paper); color: var(--ink); font: 15px/1.55 var(--sans); }
  a { color: inherit; }
  :focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .sr { position: absolute; left: -9999px; }
  .skip:focus { left: 8px; top: 8px; z-index: 20; background: var(--white); padding: 8px 12px; }

  /* ---- Shell: left rail + content ---- */
  .shell { display: grid; grid-template-columns: var(--rail) minmax(0, 1fr); min-height: 100vh; }
  nav.rail { position: sticky; top: 0; align-self: start; height: 100vh; padding: calc(var(--u)*4) calc(var(--u)*3);
             border-right: 1px solid var(--rule); display: flex; flex-direction: column; gap: calc(var(--u)*3); }
  .brand { font: 600 19px/1.2 var(--serif); letter-spacing: -.01em; }
  .brand small { display: block; font: 11px var(--mono); color: var(--graphite); letter-spacing: .04em; margin-top: 6px; }
  nav.rail ol { list-style: none; margin: 0; padding: 0; counter-reset: n; }
  nav.rail li a { display: block; padding: 7px 0 7px 12px; border-left: 2px solid transparent; text-decoration: none;
                  color: var(--graphite); font-size: 14px; counter-increment: n; }
  nav.rail li a::before { content: "0" counter(n); font: 11px var(--mono); margin-right: 10px; }
  nav.rail li a:hover { color: var(--ink); }
  nav.rail li a[aria-current="true"] { color: var(--ink); border-left-color: var(--accent); font-weight: 600; }
  .rail .prov { margin-top: auto; font: 11px/1.6 var(--mono); color: var(--graphite); word-break: break-all; }

  main { padding: calc(var(--u)*5) calc(var(--u)*5) calc(var(--u)*8); max-width: 1320px; }
  section { padding-top: calc(var(--u)*5); border-top: 1px solid var(--ink); margin-top: calc(var(--u)*6); }
  section:first-of-type { margin-top: 0; }
  .eyebrow { font: 11px var(--mono); letter-spacing: .1em; text-transform: uppercase; color: var(--accent); }
  h1, h2 { font-family: var(--serif); font-weight: 600; letter-spacing: -.015em; margin: 6px 0 12px; }
  h1 { font-size: 40px; line-height: 1.1; max-width: 22ch; }
  h2 { font-size: 27px; }
  .lede { font: 18px/1.5 var(--serif); max-width: 62ch; color: var(--ink); }
  .scope { display: grid; grid-template-columns: 1fr 1fr; gap: calc(var(--u)*3); margin: calc(var(--u)*2) 0 calc(var(--u)*3);
           font-size: 13px; color: var(--graphite); max-width: 900px; }
  .scope b { display: block; font: 11px var(--mono); letter-spacing: .08em; text-transform: uppercase; color: var(--ink); margin-bottom: 2px; }

  /* ---- Summary figures (a ledger, not cards) ---- */
  .ledger { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); border-top: 1px solid var(--rule);
            border-bottom: 1px solid var(--rule); margin: calc(var(--u)*3) 0 var(--u); }
  .ledger div { padding: 14px 16px 14px 0; }
  .ledger dt { font: 11px var(--mono); letter-spacing: .06em; text-transform: uppercase; color: var(--graphite); }
  .ledger dd { margin: 4px 0 0; font: 32px var(--mono); }
  .note { font-size: 13px; color: var(--graphite); max-width: 78ch; margin: 8px 0; }

  /* ---- Status marks: symbol + word + colour, never colour alone ---- */
  .st { font: 11px var(--mono); padding: 1px 6px; border: 1px solid; white-space: nowrap; display: inline-block; letter-spacing: .03em; }
  .st-pass { color: var(--pass); } .st-pass::before { content: "✓ "; }
  .st-fail { color: var(--fail); } .st-fail::before { content: "✗ "; }
  .st-skipped { color: var(--skip); } .st-skipped::before { content: "– "; }
  .st-error { color: var(--err); } .st-error::before { content: "! "; }

  /* ---- Instrument: chart + inspector ---- */
  .instrument { display: grid; grid-template-columns: minmax(0, 1fr) 280px; border: 1px solid var(--ink); background: var(--white); }
  .plot { padding: 16px 16px 8px; min-width: 0; }
  .toolbar { display: flex; flex-wrap: wrap; gap: 8px 24px; align-items: center; margin-bottom: 8px; font-size: 13px; }
  fieldset { border: 0; margin: 0; padding: 0; display: flex; gap: 4px; align-items: center; flex-wrap: wrap; }
  legend { float: left; font: 11px var(--mono); letter-spacing: .06em; text-transform: uppercase; color: var(--graphite); margin-right: 8px; padding: 0; }
  .seg label { cursor: pointer; }
  .seg input { position: absolute; opacity: 0; }
  .seg span { display: inline-block; padding: 4px 10px; border: 1px solid var(--rule); }
  .seg input:checked + span { background: var(--ink); color: var(--paper); border-color: var(--ink); }
  .seg input:focus-visible + span { outline: 2px solid var(--accent); outline-offset: 2px; }
  .ser label { cursor: pointer; display: inline-flex; align-items: center; gap: 6px; margin-right: 8px; }
  .ser svg { width: 26px; height: 12px; }
  #chart { width: 100%; height: 400px; display: block; }
  #chart text { font: 11px var(--mono); fill: var(--graphite); }
  #chart .dl { fill: var(--ink); paint-order: stroke; stroke: var(--white); stroke-width: 4px; stroke-linejoin: round; }
  #chart .grid line { stroke: var(--paper-2); }
  #chart .mark { cursor: pointer; }
  #chart .mark:focus { outline: none; }
  #chart .mark:focus .halo, #chart .mark.pinned .halo { stroke: var(--ink); stroke-width: 2; fill: none; }
  .halo { stroke: transparent; fill: transparent; }
  aside.inspector { border-left: 1px solid var(--ink); padding: 16px; background: var(--paper); font-size: 13px; }
  aside h3 { font: 11px var(--mono); letter-spacing: .1em; text-transform: uppercase; color: var(--graphite); margin: 0 0 12px; font-weight: 400; }
  aside .empty { color: var(--graphite); }
  aside dl { margin: 0; } aside dt { font: 11px var(--mono); color: var(--graphite); margin-top: 10px; }
  aside dd { margin: 0; font: 14px var(--mono); }
  aside .title { font: 600 19px var(--serif); }
  aside button { margin-top: 14px; font: inherit; font-size: 12px; padding: 4px 10px; background: none; border: 1px solid var(--graphite); cursor: pointer; }
  .tablewrap { overflow: auto; max-height: 300px; border-top: 1px solid var(--rule); margin-top: 8px; }

  /* ---- Tables ---- */
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { text-align: left; padding: 7px 12px 7px 0; border-bottom: 1px solid var(--rule); vertical-align: top; }
  th { font: 11px var(--mono); letter-spacing: .06em; text-transform: uppercase; color: var(--graphite); position: sticky; top: 0; background: var(--paper); font-weight: 400; }
  .instrument th { background: var(--white); }
  td.num { font-family: var(--mono); white-space: nowrap; }
  td.dim { color: var(--graphite); }
  code { font: 12px var(--mono); }
  tr[aria-selected="true"] td { background: var(--paper-2); }

  .filters { display: flex; flex-wrap: wrap; gap: 12px 20px; align-items: end; margin: 12px 0; font-size: 13px; }
  .filters label { display: grid; gap: 3px; font: 11px var(--mono); letter-spacing: .06em; text-transform: uppercase; color: var(--graphite); }
  .filters input, .filters select { font: 14px var(--sans); padding: 6px 8px; border: 1px solid var(--graphite); background: var(--white); color: var(--ink); min-width: 180px; }
  .count { font: 12px var(--mono); color: var(--graphite); margin-left: auto; }
  .scroll { max-height: 560px; overflow: auto; border-top: 1px solid var(--rule); }

  /* ---- Figures ---- */
  .plates { display: grid; grid-template-columns: repeat(auto-fill, minmax(380px, 1fr)); gap: 24px; }
  .plate { margin: 0; }
  .plate button { display: block; width: 100%; padding: 0; border: 1px solid var(--rule); background: #fff; cursor: zoom-in; }
  .plate img { width: 100%; display: block; }
  .plate figcaption { font-size: 12px; color: var(--graphite); padding-top: 6px; }
  .plate figcaption b { font: 11px var(--mono); color: var(--ink); margin-right: 6px; }
  dialog { border: 1px solid var(--ink); padding: 12px; max-width: 94vw; background: var(--white); }
  dialog img { max-width: 100%; max-height: 82vh; display: block; }
  dialog::backdrop { background: rgba(28,27,24,.6); }
  dialog form { text-align: right; margin-top: 8px; }
  dialog button { font: inherit; padding: 4px 12px; }

  /* ---- Landing motion: all of it is switched off under prefers-reduced-motion ---- */
  .progress { position: fixed; top: 0; left: 0; height: 3px; width: 100%; background: var(--accent); transform-origin: 0 50%; transform: scaleX(0); z-index: 30; }
  .hero { min-height: 88vh; display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: calc(var(--u)*4); align-items: center; padding-bottom: calc(var(--u)*6); }
  .hero h1 { font-size: clamp(32px, 4.4vw, 58px); max-width: 15ch; text-transform: uppercase; letter-spacing: -.005em; line-height: 1.05; }
  .eyebrow::before { content: "[ "; } .eyebrow::after { content: " ]"; }
  .steps { list-style: none; margin: 28px 0 0; padding: 0; display: grid; gap: 10px; max-width: 46ch; }
  .steps li { display: grid; grid-template-columns: 28px 1fr; font-size: 14px; color: var(--graphite); opacity: .25; transform: translateX(-8px); transition: opacity .6s, transform .6s, color .6s; }
  .steps li::before { content: "0" counter(st); counter-increment: st; font: 11px var(--mono); color: var(--accent); padding-top: 3px; }
  .steps { counter-reset: st; } .steps li.on { opacity: 1; transform: none; color: var(--ink); }
  .skip-btn { background: none; border: 0; font: 11px var(--mono); letter-spacing: .08em; text-transform: uppercase; color: var(--graphite); cursor: pointer; padding: 6px 0; margin-top: 8px; text-decoration: underline; }
  .how { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 0; border-top: 1px solid var(--ink); }
  .how > div { padding: 20px 24px 28px 0; border-right: 1px solid var(--rule); } .how > div + div { padding-left: 24px; } .how > div:last-child { border-right: 0; }
  .how .tag { font: 11px var(--mono); letter-spacing: .08em; text-transform: uppercase; color: var(--accent); }
  .how h3 { font: 600 22px/1.2 var(--serif); margin: 10px 0 8px; } .how p { font-size: 14px; color: var(--graphite); margin: 0; }
  .hero h1 em { font-style: italic; color: var(--accent); }
  .hero .cta { display: flex; gap: 12px; margin-top: 24px; flex-wrap: wrap; }
  .btn { display: inline-block; border-radius: 999px; padding: 10px 20px; border: 1px solid var(--ink); text-decoration: none; font: 13px var(--mono); letter-spacing: .04em; transition: background .2s, color .2s, transform .2s; }
  .btn:hover { transform: translateY(-2px); } .btn.solid { background: var(--ink); color: var(--paper); } .btn.solid:hover { background: var(--accent); border-color: var(--accent); }
  .btn:not(.solid):hover { background: var(--ink); color: var(--paper); }
  .stage { position: relative; border: 1px solid var(--ink); background: var(--white); aspect-ratio: 1 / 1; max-height: 70vh; width: 100%; }
  .stage canvas { width: 100%; height: 100%; display: block; }
  .stage .cap { position: absolute; left: 12px; bottom: 10px; right: 12px; font: 11px/1.5 var(--mono); color: var(--graphite); }
  .stage .key { position: absolute; left: 12px; top: 10px; font: 11px/1.7 var(--mono); }
  .key i { display: inline-block; width: 18px; height: 0; border-top: 2px solid; vertical-align: middle; margin-right: 6px; }
  .marquee { overflow: hidden; border-top: 1px solid var(--ink); border-bottom: 1px solid var(--ink); margin: 0 0 calc(var(--u)*6); background: var(--paper-2); }
  .marquee div { display: flex; gap: 40px; width: max-content; padding: 10px 0; animation: slide 70s linear infinite; font: 12px var(--mono); white-space: nowrap; }
  .marquee:hover div { animation-play-state: paused; }
  .marquee b { color: var(--pass); font-weight: 400; margin-right: 8px; }
  @keyframes slide { to { transform: translateX(-50%); } }
  .rv { opacity: 0; transform: translateY(26px); transition: opacity .7s ease, transform .7s cubic-bezier(.2,.7,.2,1); transition-delay: calc(var(--i, 0) * 90ms); }
  .rv.in { opacity: 1; transform: none; }
  .ledger dd { font-variant-numeric: tabular-nums; }
  #chart .line { stroke-dasharray: var(--len); stroke-dashoffset: var(--len); animation: draw 1.4s ease-out forwards; }
  #chart .pop { transform-box: fill-box; transform-origin: center; animation: pop .45s ease-out backwards; animation-delay: calc(.9s + var(--k) * 80ms); }
  @keyframes draw { to { stroke-dashoffset: 0; } }
  @keyframes pop { from { transform: scale(0); opacity: 0; } }
  .plate button { overflow: hidden; } .plate img { transition: transform .6s ease; } .plate button:hover img { transform: scale(1.04); }
  @media (prefers-reduced-motion: reduce) {
    .rv { opacity: 1; transform: none; transition: none; } .marquee div { animation: none; flex-wrap: wrap; width: auto; padding: 10px 16px; }
    #chart .line, #chart .pop { animation: none; stroke-dasharray: none; stroke-dashoffset: 0; } .progress { display: none; }
    .btn, .plate img { transition: none; }
  }
  /* ---- Playground ---- */
  .pg { border: 1px solid var(--ink); background: var(--white); }
  .tabs { display: flex; border-bottom: 1px solid var(--ink); } .tabs button { flex: 1; padding: 12px; font: 12px var(--mono); letter-spacing: .06em; text-transform: uppercase; background: var(--paper); border: 0; border-right: 1px solid var(--rule); cursor: pointer; color: var(--graphite); }
  .tabs button[aria-selected="true"] { background: var(--white); color: var(--ink); box-shadow: inset 0 -3px 0 var(--accent); }
  .pgbody { display: grid; grid-template-columns: 290px minmax(0, 1fr); } .ctrls { padding: 16px; border-right: 1px solid var(--rule); display: grid; gap: 14px; align-content: start; background: var(--paper); }
  .ctrls label { display: grid; gap: 4px; font: 11px var(--mono); letter-spacing: .05em; text-transform: uppercase; color: var(--graphite); }
  .ctrls label b { color: var(--ink); font-weight: 400; float: right; } .ctrls input[type=range] { width: 100%; accent-color: var(--accent); }
  .ctrls select { font: 14px var(--sans); padding: 5px; } .ctrls .desc { font-size: 12px; color: var(--graphite); }
  .pgview { padding: 12px 16px; min-width: 0; } #pgsvg { width: 100%; height: 340px; display: block; } #pgsvg text { font: 11px var(--mono); fill: var(--graphite); }
  .reads { display: flex; flex-wrap: wrap; gap: 6px 28px; padding-top: 8px; border-top: 1px solid var(--rule); }
  .reads div { font: 11px var(--mono); color: var(--graphite); text-transform: uppercase; letter-spacing: .05em; } .reads b { display: block; font: 18px var(--mono); color: var(--ink); text-transform: none; }
  .reads b.bad { color: var(--fail); } .reads b.good { color: var(--pass); } .verdict { font-size: 13px; margin: 8px 0 0; min-height: 3em; }
  #tip { position: fixed; pointer-events: none; background: var(--ink); color: var(--paper); padding: 6px 9px; font: 12px/1.4 var(--mono); display: none; z-index: 10; }
  footer { font: 11px/1.7 var(--mono); color: var(--graphite); margin-top: calc(var(--u)*8); border-top: 1px solid var(--rule); padding-top: 12px; }

  /* ---- Small screens: rail becomes a scrolling top bar, inspector stacks under the chart ---- */
  @media (max-width: 960px) {
    .shell { grid-template-columns: minmax(0, 1fr); }
    nav.rail { position: sticky; z-index: 5; height: auto; flex-direction: row; align-items: center; gap: 16px; padding: 8px 16px;
               border-right: 0; border-bottom: 1px solid var(--rule); background: var(--paper); overflow-x: auto; }
    .brand small, .rail .prov { display: none; }
    nav.rail ol { display: flex; } nav.rail li a { border-left: 0; border-bottom: 2px solid transparent; white-space: nowrap; padding: 6px 10px; }
    nav.rail li a[aria-current="true"] { border-bottom-color: var(--accent); }
    nav.rail li a::before { display: none; }
    main { padding: 24px 16px 64px; }
    h1 { font-size: 30px; } .scope { grid-template-columns: 1fr; }
    .hero { grid-template-columns: 1fr; min-height: 0; }
    .pgbody { grid-template-columns: 1fr; } .ctrls { border-right: 0; border-bottom: 1px solid var(--rule); }
    .instrument { grid-template-columns: 1fr; } aside.inspector { border-left: 0; border-top: 1px solid var(--ink); }
    .plates { grid-template-columns: 1fr; }
    .count { margin-left: 0; }
  }
  /* ---- Phone layout (<= 640px): thumb-reachable bottom tab bar, 44px touch targets, tables as stacked cards ---- */
  @media (max-width: 640px) {
    body { font-size: 16px; padding-bottom: calc(64px + env(safe-area-inset-bottom)); }
    nav.rail { position: fixed; top: auto; bottom: 0; left: 0; right: 0; z-index: 40; padding: 0 0 env(safe-area-inset-bottom); gap: 0;
               border-bottom: 0; border-top: 1px solid var(--ink); background: var(--white); }
    nav.rail .brand { display: none; }
    nav.rail ol { width: 100%; } nav.rail li { flex: 1 0 auto; }
    nav.rail li a { display: flex; align-items: center; justify-content: center; min-height: 56px; padding: 0 14px; font: 11px var(--mono); letter-spacing: .05em; text-transform: uppercase; border-bottom: 0; border-top: 3px solid transparent; }
    nav.rail li a[aria-current="true"] { border-top-color: var(--accent); border-bottom-color: transparent; background: var(--paper); }
    main { padding: 20px 16px 24px; } section { margin-top: 40px; padding-top: 28px; } h2 { font-size: 24px; } .lede { font-size: 17px; }
    /* hero: the live simulation first, then the words */
    .hero { padding-bottom: 0; gap: 20px; } .hero > .stage { order: -1; aspect-ratio: 4 / 3; max-height: 42vh; } .hero h1 { font-size: 30px; }
    .hero .cta { flex-direction: column; } .btn { text-align: center; padding: 14px 20px; font-size: 14px; }
    .stage .cap { display: none; } .skip-btn { padding: 12px 0; }
    .ledger { grid-template-columns: repeat(2, 1fr); } .how > div, .how > div + div { padding: 16px 0; border-right: 0; border-bottom: 1px solid var(--rule); }
    /* controls: >=44px targets, 16px text stops iOS zooming into fields */
    .filters { display: grid; gap: 12px; } .filters input, .filters select, .ctrls select { font-size: 16px; min-height: 44px; width: 100%; }
    .seg span, .ser label { min-height: 44px; display: inline-flex; align-items: center; } .seg span { padding: 0 14px; }
    .ctrls input[type=range] { height: 32px; } .tabs button { padding: 14px 4px; font-size: 11px; letter-spacing: .02em; }
    #chart { height: 300px; } #pgsvg { height: 280px; } .plot { padding: 12px 10px 4px; } .pgview { padding: 10px; }
    .reads { gap: 8px 20px; } .tablewrap { max-height: 220px; }
    dialog { max-width: 100vw; width: 100vw; padding: 8px; } dialog button { min-height: 44px; padding: 0 20px; }
    /* tables become cards: each cell shows its column name */
    table.cards thead { display: none; } table.cards, table.cards tbody, table.cards tr, table.cards td { display: block; width: 100%; }
    table.cards tr { border: 1px solid var(--rule); background: var(--white); margin: 0 0 10px; padding: 8px 12px; }
    table.cards td { border: 0; padding: 3px 0; display: grid; grid-template-columns: 96px 1fr; gap: 8px; }
    table.cards td::before { content: attr(data-label); font: 11px var(--mono); letter-spacing: .05em; text-transform: uppercase; color: var(--graphite); padding-top: 2px; }
    table.cards tr[hidden] { display: none; } .scroll { max-height: none; overflow: visible; border-top: 0; }
    .marquee div { font-size: 11px; } code { overflow-wrap: anywhere; } table.cards td > .st { justify-self: start; }
  }
  @media (hover: none) { .btn:hover, .plate button:hover img { transform: none; } }
  @media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }
  @media print { nav.rail, .filters, .toolbar { display: none; } .shell { display: block; } body { background: #fff; } }
</style>
</head>
<body>
<div class="progress" id="prog"></div>
<a class="sr skip" href="#overview">Skip to content</a>
<div class="shell">
<nav class="rail" aria-label="Sections">
  <div class="brand">Physics Verification Lab<small>numerical results vs analytical truth</small></div>
  <ol id="nav">
    <li><a href="#top">Intro</a></li>
    <li><a href="#overview">Overview</a></li>
    <li><a href="#convergence">Convergence</a></li>
    <li><a href="#playground">Playground</a></li>
    <li><a href="#checks">Checks</a></li>
    <li><a href="#figures">Figures</a></li>
    <li><a href="#grading">AI grading</a></li>
  </ol>
</nav>

<main id="main">
  <section class="hero" id="top">
    <div>
      <div class="eyebrow rv">Computational physics · verified</div>
      <h1 class="rv" style="--i:1">Simulation built to <em>match the exact answer</em></h1>
      <p class="lede rv" style="--i:2">Four solvers, %%NPASS%% numerical checks and a set of AI-grading tasks, each measured against closed-form or manufactured solutions.</p>
      <ol class="steps rv" id="steps" style="--i:2">
        <li>Integrators advance the physics one small time step at a time.</li>
        <li>The numerical result is compared with the exact or manufactured solution.</li>
        <li>A check passes only if the error stays under a threshold fixed in advance.</li>
      </ol>
      <button class="skip-btn" id="skipseq" type="button">Skip intro</button>
      <div class="cta rv" style="--i:3"><a class="btn solid" href="#convergence">See the convergence study</a><a class="btn" href="#checks">Browse all checks</a></div>
    </div>
    <div class="stage rv" style="--i:2">
      <canvas id="orbit" aria-label="Animation: two simulated orbits from the same start. Euler spirals outward, velocity Verlet stays closed." role="img"></canvas>
      <div class="key"><span style="color:var(--s-p1)"><i></i>forward Euler</span><br><span style="color:var(--s-fd)"><i></i>velocity Verlet</span></div>
      <div class="cap">Live in-browser demo (G·M = 1, same start, same step). Illustration of the integrators in src/integrators.py, not the repo's measured results.</div>
    </div>
  </section>
  <div class="marquee" aria-hidden="true"><div id="marq"></div></div>

  <section id="how">
    <div class="eyebrow rv">Method</div>
    <h2 class="rv">How a result earns a PASS</h2>
    <div class="how">
      <div class="rv"><div class="tag">[ Reference ]</div><h3>An exact answer exists first</h3><p>Kepler's third law, closed-form oscillator and heat solutions, and a manufactured Poisson solution give a target that does not depend on the code under test.</p></div>
      <div class="rv" style="--i:1"><div class="tag">[ Measurement ]</div><h3>Error is measured, not asserted</h3><p>Energy drift, period error and convergence order are computed by the repo's scripts and written to JSON. This page only displays those files.</p></div>
      <div class="rv" style="--i:2"><div class="tag">[ Threshold ]</div><h3>Tolerances are fixed in advance</h3><p>Each check states its threshold. A failure or error stops the page from building; skipped checks are shown as not verified.</p></div>
    </div>
  </section>

  <section id="overview">
    <div class="eyebrow rv">Verification record · %%TIME%%</div>
    <h2 class="rv">Do the simulations reproduce the exact answers?</h2>
    <p class="lede rv">Orbit, oscillator, heat and Poisson solvers are run against closed-form or manufactured solutions. Each check below compares a measured error to a threshold fixed in advance.</p>
    <dl class="ledger">
      <div><dt>Overall</dt><dd><span class="st st-%%OVERALL_CLASS%%">%%OVERALL%%</span></dd></div>
      <div class="rv"><dt>Passed</dt><dd data-count="%%NPASS%%">%%NPASS%%</dd></div>
      <div class="rv"><dt>Failed</dt><dd data-count="%%NFAIL%%">%%NFAIL%%</dd></div>
      <div class="rv"><dt>Errors</dt><dd data-count="%%NERR%%">%%NERR%%</dd></div>
      <div class="rv"><dt>Skipped</dt><dd data-count="%%NSKIP%%">%%NSKIP%%</dd></div>
      <div><dt>Graders as expected</dt><dd>%%AIOK%%/%%AITOTAL%%</dd></div>
    </dl>
    <p class="note">%%FEMNOTE%%. Every value on this page is read from files the repo's scripts wrote; nothing is typed in by hand, and the page will not build if verification fails.</p>
    <div class="scope rv">
      <div><b>What this shows</b>Each solver matches a known exact solution, within the stated tolerance, for the specific parameters, grids and step sizes listed in the checks.</div>
      <div><b>What it does not show</b>Correctness for other parameters, geometries or equations. A PASS is evidence for the tested cases, not a proof. Skipped checks are not verified.</div>
    </div>
  </section>

  <section id="convergence">
    <div class="eyebrow">02 · Poisson benchmark</div>
    <h2 class="rv">Error falls at the rate theory predicts</h2>
    <p class="note">u = sin(πx)·sin(πy) on the unit square, −Δu = 2π²u, u = 0 on the boundary. h is 1/n for finite differences and the maximum cell diameter for FEM. The fitted order is the least-squares slope of log(error) against log(h). Select a point (click, or Tab then Enter) to pin it in the inspector.</p>
    <div class="instrument rv">
      <div class="plot">
        <div class="toolbar">
          <fieldset class="seg"><legend>Norm</legend>
            <label><input type="radio" name="norm" value="l2" checked><span>L²</span></label>
            <label><input type="radio" name="norm" value="energy"><span>Energy (H¹)</span></label>
            <label><input type="radio" name="norm" value="max"><span>Max nodal</span></label>
          </fieldset>
          <fieldset class="ser" id="series-toggles"><legend>Method</legend></fieldset>
        </div>
        <svg id="chart" role="group" aria-label="Log-log plot of error against mesh size. Points are listed in the table below."></svg>
        <div class="tablewrap"><table id="convtable"></table></div>
      </div>
      <aside class="inspector" aria-live="polite" aria-label="Point inspector">
        <h3>Inspector</h3><div id="insp"><p class="empty">No point selected. Hover or select a marker to read its exact values.</p></div>
      </aside>
    </div>
    <p class="note">Reading: a straight line on log-log axes means a power law error ∝ hᵖ. Fitted orders come from only a few mesh levels, so they are estimates, not exact exponents.</p>
  </section>

  <section id="playground">
    <div class="eyebrow rv">Playground</div>
    <h2 class="rv">Break the numerics yourself</h2>
    <p class="note rv">These are JavaScript ports of the repo's solvers, running live in your browser. They are for building intuition and are <b>not</b> the repo's measured results (those are in the sections above, produced by the Python code). Push a slider into the unstable region and watch the error leave the exact answer behind.</p>
    <div class="pg rv">
      <div class="tabs" role="tablist" aria-label="Simulation"></div>
      <div class="pgbody"><div class="ctrls" id="ctrls"></div>
        <div class="pgview"><svg id="pgsvg" role="img" aria-label="Simulation output plot"></svg><div class="reads" id="reads" aria-live="polite"></div><p class="verdict" id="verdict"></p></div></div>
    </div>
  </section>

  <section id="checks">
    <div class="eyebrow">03 · Physics verification</div>
    <h2 class="rv">Every check, with its measured value and threshold</h2>
    <div class="filters" role="search">
      <label>Search<input id="q" type="search" placeholder="e.g. Verlet, energy"></label>
      <label>Status<select id="fs"><option value="">All</option></select></label>
      <label>Category<select id="fc"><option value="">All</option></select></label>
      <span class="count" id="count" role="status"></span>
    </div>
    <div class="scroll"><table id="checktable">
      <thead><tr><th>Status</th><th>Category</th><th>Check</th><th>Measured</th><th>Threshold</th><th>Detail</th></tr></thead>
      <tbody>%%STATUSROWS%%</tbody></table></div>
  </section>

  <section id="figures">
    <div class="eyebrow">04 · Plates</div>
    <h2 class="rv">Figures</h2>
    <div class="plates">%%FIGS%%</div>
  </section>

  <section id="grading">
    <div class="eyebrow">05 · AI-training tasks</div>
    <h2 class="rv">Graders tested on correct and deliberately flawed answers</h2>
    <p class="note">Each task's grader is run on its reference solution (should score full marks) and on flawed answers with planted errors (should fail specific criteria). "Matches critique" means the grader's result agrees with the written critique. It tests the graders, not any AI model.</p>
    <div class="scroll"><table>
      <thead><tr><th>Task</th><th>Candidate</th><th>Kind</th><th>Score</th><th>Criteria</th><th>Matches critique</th></tr></thead>
      <tbody>%%AIROWS%%</tbody></table></div>
  </section>

  <footer>Python %%PY%% · %%PLATFORM%%<br>%%PKGS%%</footer>
</main>
</div>
<dialog id="dlg"><img id="dlgimg" alt=""><form method="dialog"><button>Close</button></form></dialog>
<div id="tip"></div>

<script>
const SERIES = %%SERIES%%;
const NORMS = { l2: "L² error", energy: "Energy (H¹) error", max: "Max nodal error" };
const STYLE = [  // colour AND marker AND dash, so series never rely on colour alone
  { c: "var(--s-fd)", dash: "", m: "circle" },
  { c: "var(--s-p1)", dash: "7 4", m: "square" },
  { c: "var(--s-p2)", dash: "2 3", m: "triangle" } ];
const NS = "http://www.w3.org/2000/svg";
const svg = document.getElementById("chart"), tip = document.getElementById("tip"), insp = document.getElementById("insp");
const fmt = v => v.toExponential(2);
let norm = "l2", pinned = null, intro = false;
const visible = new Set(SERIES.map((_, i) => i));

function el(tag, attrs, parent) { const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
function marker(kind, x, y, s, parent, attrs) {
  if (kind === "circle") return el("circle", { cx: x, cy: y, r: s, ...attrs }, parent);
  if (kind === "square") return el("rect", { x: x - s, y: y - s, width: 2 * s, height: 2 * s, ...attrs }, parent);
  return el("path", { d: `M${x},${y - s * 1.2}L${x + s * 1.2},${y + s}L${x - s * 1.2},${y + s}Z`, ...attrs }, parent); }

function show(si, ri) {   // fill the inspector from one measured row
  const s = SERIES[si], r = s.rows[ri];
  const prev = ri < s.rows.length - 1 ? s.rows[ri + 1] : null;  // rows are coarse -> fine
  const local = prev ? Math.log(prev[norm] / r[norm]) / Math.log(prev.h / r.h) : null;
  insp.innerHTML = `<div class="title">${s.name}</div><dl>
    <dt>mesh</dt><dd>${r.size}</dd><dt>h</dt><dd>${r.h.toFixed(5)}</dd>
    <dt>${NORMS[norm]}</dt><dd>${fmt(r[norm])}</dd>
    <dt>local order vs. next finer mesh</dt><dd>${local === null ? "— (finest mesh)" : local.toFixed(2)}</dd>
    <dt>fitted order, all levels</dt><dd>${s.orders[norm].toFixed(2)}</dd></dl>` +
    (pinned ? `<button id="unpin">Clear selection</button>` : "");
  const u = document.getElementById("unpin"); if (u) u.onclick = () => { pinned = null; draw(); clearInsp(); };
  document.querySelectorAll("#convtable tr").forEach(t => t.setAttribute("aria-selected", t.dataset.k === `${si}-${ri}`));
}
function clearInsp() { insp.innerHTML = '<p class="empty">No point selected. Hover or select a marker to read its exact values.</p>'; }

function draw() {
  svg.innerHTML = "";
  const W = svg.clientWidth, H = svg.clientHeight, m = { l: 58, r: 20, t: 12, b: 40 };
  const act = SERIES.map((s, i) => [s, i]).filter(([, i]) => visible.has(i));
  const pts = SERIES.flatMap(s => s.rows.map(r => [r.h, r[norm]]));   // axes fixed across toggles: no jumping
  const lx = pts.map(p => Math.log10(p[0])), ly = pts.map(p => Math.log10(p[1]));
  const x0 = Math.floor(Math.min(...lx) * 2) / 2, x1 = Math.ceil(Math.max(...lx) * 2) / 2;
  const y0 = Math.floor(Math.min(...ly)), y1 = Math.ceil(Math.max(...ly));
  const X = h => m.l + (Math.log10(h) - x0) / (x1 - x0) * (W - m.l - m.r);
  const Y = e => H - m.b - (Math.log10(e) - y0) / (y1 - y0) * (H - m.t - m.b);
  const g = el("g", { class: "grid" }, svg);
  for (let d = y0; d <= y1; d++) { el("line", { x1: m.l, x2: W - m.r, y1: Y(10 ** d), y2: Y(10 ** d) }, g);
    el("text", { x: m.l - 8, y: Y(10 ** d) + 4, "text-anchor": "end" }, svg).textContent = "1e" + d; }
  for (let d = Math.ceil(x0); d <= Math.floor(x1); d++) { el("line", { x1: X(10 ** d), x2: X(10 ** d), y1: m.t, y2: H - m.b }, g);
    el("text", { x: X(10 ** d), y: H - m.b + 16, "text-anchor": "middle" }, svg).textContent = "1e" + d; }
  el("text", { x: (m.l + W - m.r) / 2, y: H - 6, "text-anchor": "middle" }, svg).textContent = "mesh size h  (log)";
  el("text", { x: 14, y: (H - m.b) / 2, "text-anchor": "middle", transform: `rotate(-90 14 ${(H - m.b) / 2})` }, svg).textContent = NORMS[norm] + "  (log)";
  act.forEach(([s, i]) => {
    const st = STYLE[i];
    const pathEl = el("path", { d: s.rows.map((r, k) => (k ? "L" : "M") + X(r.h) + "," + Y(r[norm])).join(""), fill: "none", stroke: st.c, "stroke-width": 1.8, "stroke-dasharray": st.dash }, svg);
    if (intro && !st.dash) { pathEl.setAttribute("class", "line"); pathEl.style.setProperty("--len", pathEl.getTotalLength()); }  // draw-in on first view only
    s.rows.forEach((r, k) => {
      const key = `${i}-${k}`, x = X(r.h), y = Y(r[norm]);
      const gm = el("g", { class: "mark" + (pinned === key ? " pinned" : ""), tabindex: 0, role: "button",
        "aria-label": `${s.name}, h ${r.h.toFixed(4)}, ${NORMS[norm]} ${fmt(r[norm])}` }, svg);
      if (intro) { gm.classList.add("pop"); gm.style.setProperty("--k", k); }
      el("circle", { class: "halo", cx: x, cy: y, r: 11 }, gm);
      marker(st.m, x, y, 4.5, gm, { fill: st.c, stroke: "var(--white)", "stroke-width": 1.5 });
      const pin = () => { pinned = key; draw(); show(i, k); document.querySelector(`#chart .mark.pinned`)?.focus(); };
      gm.addEventListener("mousemove", ev => { tip.style.display = "block"; tip.style.left = ev.clientX + 14 + "px"; tip.style.top = ev.clientY + 14 + "px";
        tip.textContent = `${s.name} · h=${r.h.toFixed(4)} · ${fmt(r[norm])}`; if (!pinned) show(i, k); });
      gm.addEventListener("mouseleave", () => { tip.style.display = "none"; if (!pinned) clearInsp(); });
      gm.addEventListener("focus", () => { if (!pinned) show(i, k); });
      gm.addEventListener("click", pin);
      gm.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pin(); } });
    });
    // Direct label at the finest mesh (last row) beside the line end
    const last = s.rows[s.rows.length - 1];
    el("text", { x: X(last.h) + 10, y: Y(last[norm]) - 8, class: "dl" }, svg).textContent = `${s.name}  p≈${s.orders[norm].toFixed(2)}`;
  });
  const t = document.getElementById("convtable");
  t.innerHTML = "<thead><tr><th>Method</th><th>h</th><th>Mesh</th><th>" + NORMS[norm] + "</th></tr></thead><tbody>" +
    act.flatMap(([s, i]) => s.rows.map((r, k) => `<tr data-k="${i}-${k}"><td>${s.name}</td><td class="num">${r.h.toFixed(5)}</td><td>${r.size}</td><td class="num">${fmt(r[norm])}</td></tr>`)).join("") + "</tbody>";
}

// Controls
document.querySelectorAll('input[name="norm"]').forEach(i => i.addEventListener("change", () => { norm = i.value; pinned = null; draw(); clearInsp(); }));
const tg = document.getElementById("series-toggles");
SERIES.forEach((s, i) => { const st = STYLE[i], id = "ser" + i;
  tg.insertAdjacentHTML("beforeend", `<label for="${id}"><input type="checkbox" id="${id}" checked>
    <svg viewBox="0 0 26 12" aria-hidden="true"><line x1="0" y1="6" x2="26" y2="6" stroke="${st.c.replace(/var\((.*)\)/, 'var($1)')}" stroke-width="2" stroke-dasharray="${st.dash}"/></svg>${s.name}</label>`);
  document.getElementById(id).addEventListener("change", e => {
    e.target.checked ? visible.add(i) : visible.delete(i);
    if (!visible.size) { visible.add(i); e.target.checked = true; }   // never an empty chart
    pinned = null; draw(); clearInsp(); }); });
let rz; window.addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(draw, 80); });
// Draw once without animation (so size is right), re-draw with the intro when the chart scrolls into view
draw();
new IntersectionObserver((es, o) => { if (es[0].isIntersecting) { o.disconnect();
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) { intro = true; draw(); intro = false; } } }, { threshold: .35 }).observe(svg);

// Check table filters
const rows = [...document.querySelectorAll("#checktable tbody tr")];
const fill = (id, key) => { const sel = document.getElementById(id);
  [...new Set(rows.map(r => r.dataset[key]))].sort().forEach(v => sel.insertAdjacentHTML("beforeend", `<option>${v}</option>`)); return sel; };
const fs = fill("fs", "status"), fc = fill("fc", "cat"), q = document.getElementById("q");
function filter() { let n = 0; const term = q.value.trim().toLowerCase();
  rows.forEach(r => { const ok = (!fs.value || r.dataset.status === fs.value) && (!fc.value || r.dataset.cat === fc.value) && (!term || r.textContent.toLowerCase().includes(term));
    r.hidden = !ok; if (ok) n++; });
  document.getElementById("count").textContent = `showing ${n} of ${rows.length}`; }
[q, fs, fc].forEach(c => c.addEventListener("input", filter)); filter();

// Figure lightbox
const dlg = document.getElementById("dlg");
document.querySelectorAll(".plate button").forEach(b => b.addEventListener("click", () => {
  const im = b.querySelector("img"); document.getElementById("dlgimg").src = im.src; document.getElementById("dlgimg").alt = im.alt; dlg.showModal(); }));

// Mark the current section in the rail
const links = [...document.querySelectorAll("#nav a")];
const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting)
  links.forEach(a => a.setAttribute("aria-current", a.getAttribute("href") === "#" + e.target.id)); }), { rootMargin: "-20% 0px -70% 0px" });
document.querySelectorAll("main section").forEach(s => io.observe(s));

// ---- Playground: live JS ports of the repo's solvers ----
(function () {
  const NSV = "http://www.w3.org/2000/svg", sv = document.getElementById("pgsvg");
  const C = { exact: "#1c1b18", num: "#b4401c", alt: "#1f4e79" };
  // Minimal line plot. series: [{pts:[[x,y]], c, dash, w}], clipped to the y-range so divergence is visible as leaving the frame.
  function plot(series, xr, yr, xl, yl, extra) {
    sv.innerHTML = ""; const W = sv.clientWidth, H = 340, m = { l: 48, r: 14, t: 10, b: 36 };
    const X = x => m.l + (x - xr[0]) / (xr[1] - xr[0]) * (W - m.l - m.r), Y = y => H - m.b - (y - yr[0]) / (yr[1] - yr[0]) * (H - m.t - m.b);
    const add = (t, a, par = sv) => { const e = document.createElementNS(NSV, t); for (const k in a) e.setAttribute(k, a[k]); par.appendChild(e); return e; };
    sv.setAttribute("viewBox", `0 0 ${W} ${H}`);
    add("clipPath", { id: "cp" }).appendChild(Object.assign(document.createElementNS(NSV, "rect"), {})).setAttribute("x", m.l);
    const cp = sv.querySelector("#cp rect"); cp.setAttribute("y", m.t); cp.setAttribute("width", W - m.l - m.r); cp.setAttribute("height", H - m.t - m.b);
    const tick = (v, ax) => { if (ax === "y") { add("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), stroke: "#ece8dc" }); add("text", { x: m.l - 6, y: Y(v) + 4, "text-anchor": "end" }).textContent = +v.toPrecision(3); }
      else { add("line", { x1: X(v), x2: X(v), y1: m.t, y2: H - m.b, stroke: "#ece8dc" }); add("text", { x: X(v), y: H - m.b + 15, "text-anchor": "middle" }).textContent = +v.toPrecision(3); } };
    for (let i = 0; i <= 4; i++) { tick(yr[0] + (yr[1] - yr[0]) * i / 4, "y"); tick(xr[0] + (xr[1] - xr[0]) * i / 4, "x"); }
    add("text", { x: (m.l + W - m.r) / 2, y: H - 4, "text-anchor": "middle" }).textContent = xl;
    add("text", { x: 12, y: H / 2, transform: `rotate(-90 12 ${H / 2})`, "text-anchor": "middle" }).textContent = yl;
    const g = add("g", { "clip-path": "url(#cp)" });
    series.forEach(o => add("path", { d: o.pts.filter(p => isFinite(p[1])).map((p, i) => (i ? "L" : "M") + X(p[0]).toFixed(1) + "," + Y(Math.max(-1e9, Math.min(1e9, p[1]))).toFixed(1)).join(""),
      fill: "none", stroke: o.c, "stroke-width": o.w || 2, "stroke-dasharray": o.dash || "" }, g));
    if (extra) extra(add, X, Y, g);
    // direct labels so colour is not the only cue
    series.forEach((o, i) => { if (o.name) { add("line", { x1: m.l + 10, x2: m.l + 34, y1: m.t + 14 + i * 16, y2: m.t + 14 + i * 16, stroke: o.c, "stroke-width": 2, "stroke-dasharray": o.dash || "" });
      add("text", { x: m.l + 40, y: m.t + 18 + i * 16, style: "fill:#1c1b18" }).textContent = o.name; } });
  }

  // ---------- 1. Damped oscillator: x'' + 2ζω x' + ω² x = 0, x(0)=1, v(0)=0 ----------
  function exactOsc(z, w, t) {
    if (z < 1) { const wd = w * Math.sqrt(1 - z * z); return Math.exp(-z * w * t) * (Math.cos(wd * t) + z * w / wd * Math.sin(wd * t)); }
    if (z === 1) return Math.exp(-w * t) * (1 + w * t);
    const q = w * Math.sqrt(z * z - 1), r1 = -z * w + q, r2 = -z * w - q;
    return (r2 * Math.exp(r1 * t) - r1 * Math.exp(r2 * t)) / (r2 - r1);
  }
  function simOsc(v) {
    const { z, w, dt, method } = v, T = 10, n = Math.min(100000, Math.ceil(T / dt)), h = T / n;
    const f = (x, u) => [u, -2 * z * w * u - w * w * x]; let x = 1, u = 0; const num = [[0, 1]], ex = [], N = 400;
    let maxErr = 0, E0 = 0.5 * w * w;
    for (let i = 1; i <= n; i++) {
      if (method === "euler") { const [a, b] = f(x, u); x += h * a; u += h * b; }
      else { const k1 = f(x, u), k2 = f(x + h / 2 * k1[0], u + h / 2 * k1[1]), k3 = f(x + h / 2 * k2[0], u + h / 2 * k2[1]), k4 = f(x + h * k3[0], u + h * k3[1]);
        x += h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]); u += h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]); }
      const err = Math.abs(x - exactOsc(z, w, i * h)); maxErr = Math.max(maxErr, isFinite(err) ? err : Infinity);
      if (i % Math.ceil(n / N) === 0 || i === n) num.push([i * h, x]);
    }
    for (let i = 0; i <= N; i++) ex.push([T * i / N, exactOsc(z, w, T * i / N)]);
    const En = 0.5 * u * u + 0.5 * w * w * x * x;
    plot([{ pts: ex, c: C.exact, name: "exact", w: 2.2 }, { pts: num, c: C.num, dash: "6 4", name: (method === "rk4" ? "RK4" : "forward Euler") + ", dt=" + h.toPrecision(2) }], [0, T], [-1.5, 1.5], "time t", "x(t)");
    const regime = z < 1 ? "underdamped" : z === 1 ? "critically damped" : "overdamped";
    return { reads: [["regime", regime], ["steps", n], ["max |error|", maxErr.toExponential(2), maxErr > 0.05 ? "bad" : "good"], ["final energy / E0", isFinite(En) ? (En / E0).toExponential(2) : "diverged"]],
      verdict: !isFinite(maxErr) || maxErr > 1 ? "The numerical solution has left the exact one. Reduce dt, or switch from Euler to RK4." :
        method === "euler" && z < 1 ? "Forward Euler adds energy each step, so the numerical oscillation grows relative to the exact decay. Halve dt: the error halves (first order). RK4 error drops ×16 (fourth order)." :
        "Error is small. Halve dt and watch it shrink by the method's order (Euler ×2, RK4 ×16) until round-off." };
  }

  // ---------- 2. Heat equation, FTCS: u_t = u_xx on [0,1], u(0)=u(1)=0, u0 = sin(πx) ----------
  function simHeat(v) {
    const N = 20, dx = 1 / N, r = v.r, dt = r * dx * dx, steps = v.steps; let u = Array.from({ length: N + 1 }, (_, j) => Math.sin(Math.PI * j * dx));
    for (let k = 0; k < steps; k++) { const nu = u.slice(); for (let j = 1; j < N; j++) nu[j] = u[j] + r * (u[j + 1] - 2 * u[j] + u[j - 1]); u = nu; }
    const t = steps * dt, ex = u.map((_, j) => Math.exp(-Math.PI * Math.PI * t) * Math.sin(Math.PI * j * dx));
    const maxU = Math.max(...u.map(Math.abs)), err = Math.max(...u.map((q, j) => Math.abs(q - ex[j])));
    const lim = Math.max(1.2, Math.min(maxU * 1.1, 1e3));
    plot([{ pts: ex.map((q, j) => [j * dx, q]), c: C.exact, name: "exact", w: 2.2 }, { pts: u.map((q, j) => [j * dx, q]), c: C.num, dash: "6 4", name: `FTCS, r=${r.toFixed(2)}` }], [0, 1], [-lim, lim], "x", `u(x, t=${t.toExponential(1)})`,
      (add, X, Y) => { add("line", { x1: X(0), x2: X(1), y1: Y(1), y2: Y(1), stroke: "#a3262a", "stroke-dasharray": "2 3" }); });
    return { reads: [["r", r.toFixed(2), r > 0.5 ? "bad" : "good"], ["steps", steps], ["max |u|", maxU.toExponential(2), maxU > 1.0001 ? "bad" : "good"], ["max |error|", err.toExponential(2)]],
      verdict: r > 0.5 ? (maxU > 1.0001 ? "r > 0.5: round-off in the highest-frequency mode is amplified every step. max|u| now exceeds the initial maximum of 1 (red dotted line), which heat diffusion can never do. This is the CFL-type instability." : "r > 0.5 is unstable, but with this few steps round-off has not grown visibly yet. Increase the number of steps.") :
        "r ≤ 0.5: stable. The profile decays like the exact solution, with a small error from the coarse grid (dx = 1/20)." };
  }

  // ---------- 3. Orbit, G·M = 1, semi-major axis 1, starting at perihelion ----------
  function simOrbit(v) {
    const { e, dt, method } = v, orbits = 5, T = 2 * Math.PI, n = Math.min(300000, Math.ceil(orbits * T / dt)), h = orbits * T / n;
    const acc = (x, y) => { const r3 = Math.hypot(x, y) ** 3; return [-x / r3, -y / r3]; };
    let x = 1 - e, y = 0, vx = 0, vy = Math.sqrt((1 + e) / (1 - e));
    const En = () => 0.5 * (vx * vx + vy * vy) - 1 / Math.hypot(x, y), E0 = En(), L0 = x * vy - y * vx; let dE = 0; const tr = [[x, y]]; const stride = Math.ceil(n / 1500);
    for (let i = 1; i <= n; i++) {
      if (method === "euler") { const [a, b] = acc(x, y); x += h * vx; y += h * vy; vx += h * a; vy += h * b; }
      else if (method === "verlet") { let [a, b] = acc(x, y); vx += h / 2 * a; vy += h / 2 * b; x += h * vx; y += h * vy; [a, b] = acc(x, y); vx += h / 2 * a; vy += h / 2 * b; }
      else { const d = s => { const [a, b] = acc(s[0], s[1]); return [s[2], s[3], a, b]; }, add = (s, k, f) => s.map((q, j) => q + f * k[j]);
        const s0 = [x, y, vx, vy], k1 = d(s0), k2 = d(add(s0, k1, h / 2)), k3 = d(add(s0, k2, h / 2)), k4 = d(add(s0, k3, h));
        [x, y, vx, vy] = s0.map((q, j) => q + h / 6 * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j])); }
      const rel = Math.abs((En() - E0) / E0); if (rel > dE || !isFinite(rel)) dE = rel; if (i % stride === 0) tr.push([x, y]);
      if (!isFinite(rel) || Math.hypot(x, y) > 1e4) break;
    }
    const lim = 2.2; plot([{ pts: tr, c: method === "euler" ? C.num : C.alt, w: 1.6, name: { euler: "forward Euler", rk4: "RK4", verlet: "velocity Verlet" }[method] }], [-lim * 1.4, lim * 0.6], [-lim * 0.7, lim * 0.7], "x", "y",
      (add, X, Y) => { add("circle", { cx: X(0), cy: Y(0), r: 5, fill: "#1c1b18" }); });
    const dL = Math.abs((x * vy - y * vx - L0) / L0);
    return { reads: [["max rel. energy drift", isFinite(dE) ? dE.toExponential(2) : "diverged", dE > 1e-2 ? "bad" : "good"], ["angular momentum drift", isFinite(dL) ? dL.toExponential(2) : "—"], ["steps", n], ["orbits", orbits]],
      verdict: method === "euler" ? "Forward Euler gains energy every step: the orbit spirals outward. Shrinking dt slows the drift only linearly." :
        method === "verlet" ? "Velocity Verlet is symplectic: energy error stays bounded and oscillates instead of growing, so the ellipse closes. Angular momentum is conserved to round-off." :
        "RK4 is very accurate for a short run, but its energy error still drifts slowly. Try a large dt, or many orbits." };
  }

  // ---------- UI ----------
  const SIMS = [
    { id: "osc", name: "Damped oscillator", run: simOsc, desc: "x″ + 2ζω x′ + ω² x = 0 on t ∈ [0, 10], with x(0)=1, x′(0)=0. Compared with the closed-form solution.",
      ctl: [["z", "Damping ζ", 0, 2, .05, 0.2, v => v.toFixed(2)], ["w", "Frequency ω", 0.5, 5, .1, 2, v => v.toFixed(1)], ["dt", "Time step dt", -3, -0.3, .05, -1.5, v => (10 ** v).toPrecision(2), v => 10 ** v]],
      sel: ["method", "Method", [["euler", "Forward Euler"], ["rk4", "RK4"]], "euler"] },
    { id: "heat", name: "Heat equation", run: simHeat, desc: "u_t = u_xx on [0,1], u=0 at both ends, u(x,0)=sin(πx). FTCS scheme, dx = 1/20. Stable only if r ≤ 0.5.",
      ctl: [["r", "Mesh ratio r (stable if ≤ 0.5)", 0.1, 0.8, .01, 0.4, v => v.toFixed(2)], ["steps", "Time steps", 10, 400, 10, 150, v => v]] },
    { id: "orb", name: "Orbit", run: simOrbit, desc: "Two-body problem, G·M = 1, semi-major axis 1, starting at the closest point. Energy should stay constant.",
      ctl: [["e", "Eccentricity", 0, 0.8, .05, 0.5, v => v.toFixed(2)], ["dt", "Time step dt", -3, -0.8, .05, -1.8, v => (10 ** v).toPrecision(2), v => 10 ** v]],
      sel: ["method", "Integrator", [["euler", "Forward Euler"], ["rk4", "RK4"], ["verlet", "Velocity Verlet"]], "verlet"] } ];
  const tabs = document.querySelector(".tabs"), ctrls = document.getElementById("ctrls"); let cur = 0; const vals = {};
  function build(i) {
    cur = i; const S = SIMS[i]; vals[S.id] = vals[S.id] || {};
    ctrls.innerHTML = `<div class="desc">${S.desc}</div>` + S.ctl.map(([k, l, a, b, st, d, fm, tf], j) => `<label>${l}<b id="o${j}"></b><input type="range" min="${a}" max="${b}" step="${st}" value="${d}" data-k="${k}" data-j="${j}"></label>`).join("") +
      (S.sel ? `<label>${S.sel[1]}<select data-k="${S.sel[0]}">${S.sel[2].map(([v, t]) => `<option value="${v}"${v === S.sel[3] ? " selected" : ""}>${t}</option>`).join("")}</select></label>` : "") + `<button class="btn" type="button" id="pgreset">Reset</button>`;
    ctrls.querySelectorAll("input,select").forEach(c => c.addEventListener("input", go)); document.getElementById("pgreset").onclick = () => build(cur);
    tabs.querySelectorAll("button").forEach((b, j) => b.setAttribute("aria-selected", j === i)); go();
  }
  function go() {
    const S = SIMS[cur], v = {};
    ctrls.querySelectorAll("input").forEach(c => { const [, , , , , , fm, tf] = S.ctl[c.dataset.j]; const raw = +c.value; v[c.dataset.k] = tf ? tf(raw) : raw; document.getElementById("o" + c.dataset.j).textContent = fm(raw); });
    ctrls.querySelectorAll("select").forEach(c => v[c.dataset.k] = c.value);
    const out = S.run(v);
    document.getElementById("reads").innerHTML = out.reads.map(([k, val, cls]) => `<div>${k}<b class="${cls || ""}">${val}</b></div>`).join("");
    document.getElementById("verdict").textContent = out.verdict;
  }
  SIMS.forEach((S, i) => { const b = document.createElement("button"); b.type = "button"; b.setAttribute("role", "tab"); b.textContent = S.name; b.onclick = () => build(i); tabs.appendChild(b); });
  build(0); let rz2; addEventListener("resize", () => { clearTimeout(rz2); rz2 = setTimeout(go, 100); });
})();

// ---- Landing page motion ----
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
// Scroll reveal
const rio = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add("in"); rio.unobserve(e.target); } }), { threshold: .12 });
document.querySelectorAll(".rv").forEach((n, k) => { if (!n.style.getPropertyValue("--i")) n.style.setProperty("--i", k % 6 > 3 ? 0 : (k % 4)); rio.observe(n); });
// Count-up of the summary numbers (final value is already in the HTML)
document.querySelectorAll("[data-count]").forEach(n => { const end = +n.dataset.count; if (calm || !end) return; n.textContent = "0";
  new IntersectionObserver((es, o) => { if (!es[0].isIntersecting) return; o.disconnect(); const t0 = performance.now();
    (function f(t) { const p = Math.min(1, (t - t0) / 1100); n.textContent = Math.round(end * (1 - (1 - p) ** 3)); if (p < 1) requestAnimationFrame(f); })(t0); }).observe(n); });
// Hero intro: reveal the three statements one by one; Skip (or reduced motion) shows all at once
(function () {
  const li = [...document.querySelectorAll("#steps li")], skip = document.getElementById("skipseq"); let i = 0, t;
  const all = () => { clearInterval(t); li.forEach(x => x.classList.add("on")); skip.hidden = true; };
  skip.addEventListener("click", all);
  if (calm) return all();
  t = setInterval(() => { if (i < li.length) li[i++].classList.add("on"); else all(); }, 1500);
})();
// Phone cards: copy each column header onto its cells so the stacked-card layout can label them
document.querySelectorAll("table").forEach(t => { const th = [...t.querySelectorAll("thead th")].map(h => h.textContent);
  if (t.id === "convtable" || !th.length) return; t.classList.add("cards");
  t.querySelectorAll("tbody tr").forEach(r => [...r.children].forEach((c, i) => c.dataset.label = th[i])); });
// Scroll progress bar
const prog = document.getElementById("prog");
addEventListener("scroll", () => { prog.style.transform = `scaleX(${scrollY / (document.documentElement.scrollHeight - innerHeight)})`; }, { passive: true });
// Ticker of the real check names (duplicated once so the loop is seamless)
const mq = document.getElementById("marq");
const items = rows.map(r => `<span><b>✓</b>${r.children[2].textContent}</span>`).join("");
mq.innerHTML = items + items;
// Hero: two-body orbit, G·M = 1. Same start and step for both, so the only difference is the integrator.
(function () {
  const cv = document.getElementById("orbit"), ctx = cv.getContext("2d");
  const a = 1, e = 0.6, dt = 0.03;
  const start = () => ({ x: a * (1 - e), y: 0, vx: 0, vy: Math.sqrt((1 + e) / (a * (1 - e))) });  // perihelion start
  const acc = (x, y) => { const r3 = Math.hypot(x, y) ** 3; return [-x / r3, -y / r3]; };
  const euler = s => { const [ax, ay] = acc(s.x, s.y); return { x: s.x + dt * s.vx, y: s.y + dt * s.vy, vx: s.vx + dt * ax, vy: s.vy + dt * ay }; };
  const verlet = s => { const [ax, ay] = acc(s.x, s.y); const vx = s.vx + .5 * dt * ax, vy = s.vy + .5 * dt * ay;
    const x = s.x + dt * vx, y = s.y + dt * vy; const [bx, by] = acc(x, y); return { x, y, vx: vx + .5 * dt * bx, vy: vy + .5 * dt * by }; };
  const sims = [{ s: start(), f: euler, c: "#b4401c", trail: [] }, { s: start(), f: verlet, c: "#1f4e79", trail: [] }];
  function size() { const r = cv.getBoundingClientRect(), d = devicePixelRatio || 1; cv.width = r.width * d; cv.height = r.height * d; ctx.setTransform(d, 0, 0, d, 0, 0); }
  function frame() {
    const W = cv.clientWidth, H = cv.clientHeight, sc = W / 7.5, cx = W * .42, cy = H / 2;   // fixed view; Euler may leave it, which is the point
    ctx.clearRect(0, 0, W, H);
    if (Math.hypot(sims[0].s.x, sims[0].s.y) > 5) sims.forEach(o => { o.s = start(); o.trail = []; });   // Euler has left the view: replay
    ctx.strokeStyle = "#ece8dc"; ctx.lineWidth = 1;
    for (let g = -4; g <= 4; g++) { ctx.beginPath(); ctx.moveTo(cx + g * sc, 0); ctx.lineTo(cx + g * sc, H); ctx.moveTo(0, cy + g * sc); ctx.lineTo(W, cy + g * sc); ctx.stroke(); }
    ctx.fillStyle = "#1c1b18"; ctx.beginPath(); ctx.arc(cx, cy, 5, 0, 7); ctx.fill();   // central mass
    sims.forEach(o => {
      if (!calm) for (let i = 0; i < 2; i++) { o.s = o.f(o.s); o.trail.push([o.s.x, o.s.y]); }
      if (o.trail.length > 900) o.trail.splice(0, o.trail.length - 900);
      o.trail.forEach((p, i, arr) => { ctx.fillStyle = o.c; ctx.globalAlpha = .08 + .6 * i / arr.length; ctx.fillRect(cx + p[0] * sc - 1, cy - p[1] * sc - 1, 2, 2); });
      ctx.globalAlpha = 1; ctx.beginPath(); ctx.arc(cx + o.s.x * sc, cy - o.s.y * sc, 5, 0, 7); ctx.fill();
    });
    if (!calm && frame.run) requestAnimationFrame(frame);   // stops when scrolled offscreen
  }
  size(); if (calm) { for (let i = 0; i < 400; i++) sims.forEach(o => { o.s = o.f(o.s); o.trail.push([o.s.x, o.s.y]); }); }
  frame.run = 1; frame(); addEventListener("resize", () => { size(); if (calm) frame(); });
  // Pause when scrolled away: no wasted CPU
  new IntersectionObserver(es => { if (!calm && es[0].isIntersecting && !frame.run) { frame.run = 1; requestAnimationFrame(frame); } else if (!es[0].isIntersecting) frame.run = 0; }).observe(cv);
})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    sys.exit(main())
