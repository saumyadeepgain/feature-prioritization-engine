"""Render a self-contained illustrative release review from the comparison report."""
from __future__ import annotations

import argparse
import html
import json
from decimal import Decimal
from pathlib import Path

ESC = html.escape
TITLES = {
    "unconstrained_likely": "1. Nominal baseline",
    "constrained_likely": "2. Dependency-aware nominal",
    "constrained_high_guard": "3. High-effort guard",
}


def label(value) -> str:
    return ESC(str(value))


def amount(value) -> str:
    return f"{Decimal(value):.1f}"


def render(report: dict) -> str:
    content = []
    panels = []
    for key, title in TITLES.items():
        plan = report["scenarios"][key]
        likely = plan["effort"].get("likely", "0")
        high = plan["high_effort_if_selected"] or "0"
        fit = plan["feasible"]
        guard = "high" in plan["plan_budgets"]
        # The displayed high estimate is compared with the same hypothetical 25w reference
        # (or changed guard budget), not automatically a hard constraint in the nominal plans.
        high_reference = report["scenarios"]["constrained_high_guard"]["plan_budgets"]["high"]
        high_status = "Within reference" if Decimal(high) <= Decimal(high_reference) else "Above reference"
        content.append(f'<a href="#{key}"><span>{label(title)}</span><strong>{label(plan["value"]) if fit else "—"}</strong><small>Value points · {len(plan["selected"])} selected</small></a>')
        metrics = []
        for name, value, cap in [("Likely effort", likely, plan["plan_budgets"]["likely"]),
                                 ("High effort", high, high_reference)]:
            ratio = Decimal(value) / Decimal(cap) if Decimal(cap) else Decimal(0)
            fill = max(0, min(100, float(ratio) * 100))
            metrics.append(f'<div class="budget"><div><b>{name}</b><span>{amount(value)} / {amount(cap)} w</span></div><div class="track"><i style="width:{fill:.2f}%" class="{"over" if ratio>1 else ""}"></i></div></div>')
        reasons = ''.join(f'<li><b>{label(k)}</b><span>{" · ".join(label(x) for x in v)}</span></li>' for k, v in plan["deferred"].items())
        chosen = ''.join(f'<span class="chip">{label(x)}</span>' for x in plan["selected"])
        diagnostics = ''.join(f'<li>{label(x)}</li>' for x in plan["diagnostics"])
        panels.append(f'''<section class="panel" id="{key}"><div class="section-title"><div><p class="eyebrow">{label("HARD HIGH-EFFORT CONSTRAINT" if guard else "LIKELY-EFFORT CONSTRAINT")}</p><h2>{label(title)}</h2></div><span class="badge {"warn" if high_status=="Above reference" else ""}">{label(high_status) if fit else "Infeasible"}</span></div>
        <div class="two"><div><h3>Capacity check</h3>{''.join(metrics)}<p class="muted">High effort is {"an enforced planning limit" if guard else "a stress indicator only"}, not a confidence interval.</p></div><div><h3>Selected feature IDs</h3><div class="chips">{chosen or "No release"}</div><p class="muted">Value objective = 10 × impact × confidence score.</p></div></div>
        {f'<h3>Blocking diagnostics</h3><ul>{diagnostics}</ul>' if not fit else f'<h3>Why deferred?</h3><ul class="deferrals">{reasons or "<li>All selected</li>"}</ul>'}</section>''')
    assumptions = ''.join(f'<li>{label(a)}</li>' for a in report["assumptions"])
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Release review · Feature prioritization</title><style>
:root{{--ink:#182d2d;--mut:#516b67;--line:#dde7e2;--surface:#f2f6f2;--green:#14694f;--warn:#9b3e2c}}*{{box-sizing:border-box}}html{{scroll-behavior:smooth}}body{{margin:0;background:var(--surface);color:var(--ink);font:15px/1.6 system-ui,sans-serif}}header{{background:#153e34;color:#fff;padding:24px 6vw}}header>div,main{{max-width:1100px;margin:auto}}header small{{display:block;color:#d0e4d3;letter-spacing:1.3px;font-weight:750}}main{{padding:36px min(4vw,30px) 50px}}h1,h2,h3,p{{margin:0}}h1{{font-size:clamp(30px,4.5vw,52px);line-height:1.05;letter-spacing:-.05em;margin:10px 0 13px}}h2{{font-size:23px;letter-spacing:-.025em}}h3{{font-size:15px;margin:16px 0 7px}}.eyebrow{{color:var(--green);letter-spacing:1.6px;font-size:11px;font-weight:750}}.muted{{color:var(--mut);font-size:13px}}.intro{{max-width:740px;color:var(--mut)}}.warning{{background:#e5efd8;padding:13px 16px;border-radius:10px;margin:20px 0;font-size:13px}}.cards{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px;margin:20px 0}}.cards a,.panel{{background:white;border:1px solid var(--line);border-radius:14px;padding:22px;text-decoration:none;color:var(--ink)}}.cards a strong{{display:block;font-size:38px;line-height:1.25;color:var(--green);margin:8px 0}}.cards a span,.cards a small{{display:block;font-size:13px}}.cards a:hover,.cards a:focus-visible{{outline:3px solid #77a88d;outline-offset:2px}}.panel{{margin:18px 0;scroll-margin-top:20px}}.section-title{{display:flex;gap:12px;align-items:center;justify-content:space-between}}.badge{{display:inline-block;background:#e0eedb;color:#1a5c3f;padding:5px 10px;border-radius:50px;font-weight:700;font-size:12px}}.badge.warn{{color:var(--warn);background:#f6e4da}}.two{{display:grid;grid-template-columns:1.2fr .8fr;gap:30px}}.budget{{margin:10px 0 14px}}.budget>div:first-child{{display:flex;align-items:center;justify-content:space-between;font-size:13px}}.track{{background:#e5ece6;height:10px;border-radius:8px;margin-top:6px;overflow:hidden}}.track i{{display:block;height:100%;background:#198562;border-radius:8px}}.track i.over{{background:#ba5b41}}.chips{{display:flex;gap:7px;flex-wrap:wrap;margin:12px 0}}.chip{{padding:6px 11px;border-radius:8px;background:#e7efe4;color:var(--green);font-weight:750}}.deferrals{{list-style:none;padding:0;margin-top:8px}}.deferrals li{{display:flex;gap:16px;border-top:1px solid var(--line);padding:12px 0;font-size:13px}}.deferrals li b{{min-width:42px}}.deferrals li span{{color:var(--mut)}}footer{{padding-top:10px;color:var(--mut);font-size:12px}}@media(max-width:670px){{.cards,.two{{grid-template-columns:1fr}}.cards a,.panel{{padding:16px}}.section-title{{align-items:flex-start;flex-direction:column}}.cards a strong{{font-size:30px}}.deferrals li{{gap:9px}}}}
</style></head><body><header><div><small>FEATURE PRIORITIZATION ENGINE / RELEASE DECISION LAB</small><b>Constraint-aware scenario review</b></div></header><main><p class="eyebrow">A PORTFOLIO PLANNING EXERCISE</p><h1>What fits the release if effort rises?</h1><p class="intro">Compare the original capacity plan with explicit prerequisites, mandatory gates and a high-effort limit. Each scenario is computed offline using a small exact subset solver.</p><div class="warning"><b>Illustrative backlog and hypothetical constraints only.</b> No verified user requirements, delivery forecasts or realised business value are implied.</div><div class="cards">{''.join(content)}</div>{''.join(panels)}<section class="panel"><h2>Assumptions to review before commitment</h2><ul>{assumptions}</ul><p class="muted">The objective treats value as additive and omits reach. Dependencies and conflict pairs are simplified planning assumptions. The high guard is a deterministic stress case, not a probability of delivery.</p></section><footer>Offline generated report · Additive companion to the existing application · Synthetic planning inputs</footer></main></body></html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=Path("results/release_constraints_demo.json"))
    parser.add_argument("--output", type=Path, default=Path("web/release-review.html"))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(json.loads(args.report.read_text(encoding="utf-8"))), encoding="utf-8")


if __name__ == "__main__":
    main()
