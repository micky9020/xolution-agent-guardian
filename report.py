"""Generate a standalone, local interactive benchmark report."""
import json
from pathlib import Path
from html import escape

def main():
    d=Path("evidence")
    raw=json.loads((d/"metrics.json").read_text())
    m=raw["metrics"]
    rows=json.loads((d/"diagnoses.json").read_text())
    runs={x["run_id"]:x for x in json.loads((d/"synthetic_runs.json").read_text())}
    cards=[("Runs",m["total"]),("Known failures",m["tp"]+m["fn"]),("False alerts",m["fp"]),("Indeterminate",m["abstentions"])]
    panels="".join(f'<div class="stat"><span>{escape(k)}</span><strong>{v}</strong></div>' for k,v in cards)
    table="".join(f'<tr data-verdict="{escape(x["verdict"])}"><td><button data-run="{escape(x["run_id"])}">{escape(x["run_id"])}</button></td><td><span class="label {escape(x["verdict"])}">{escape(x["verdict"].replace("_"," "))}</span></td><td>{escape(str(x["root_step"] or "—"))}</td><td>{escape(str(x["root_cause"] or "—").replace("_"," "))}</td></tr>' for x in rows)
    data=json.dumps({r["run_id"]:{"result":r,"run":runs[r["run_id"]]} for r in rows},ensure_ascii=False).replace("<","\\u003c")
    template='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Xolution Agent Guardian | Local validation</title>
<style>
:root{color-scheme:dark;--bg:#101820;--panel:#17242e;--line:#30434e;--accent:#66e5d4;--muted:#a5b5be;--ink:#edf5f8}*{box-sizing:border-box}body{margin:0;background:var(--bg);font:15px/1.5 system-ui,sans-serif;color:var(--ink)}main{max-width:1180px;margin:auto;padding:36px 24px}header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--line);padding-bottom:20px}.brand{font-weight:800;letter-spacing:.08em;color:var(--accent)}h1{font-size:34px;letter-spacing:-.04em;margin:7px 0}h2{font-size:19px;margin:0 0 14px}.muted{color:var(--muted)}.notice{padding:15px 18px;border:1px solid #a98648;background:#2c261c;color:#ffe1a1;border-radius:10px;margin:22px 0}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:22px}.stat,.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:18px}.stat span{color:var(--muted);display:block}.stat strong{font-size:31px;color:var(--accent)}.layout{display:grid;grid-template-columns:1.2fr 1fr;gap:15px}.scroll{max-height:570px;overflow:auto}table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:9px 6px;border-bottom:1px solid var(--line)}th{color:var(--muted);position:sticky;top:0;background:var(--panel)}button,select{font:inherit;color:var(--ink);background:#243744;border:1px solid #4c6574;border-radius:5px;padding:5px 9px;cursor:pointer}button:hover,button:focus{color:var(--accent);outline:1px solid var(--accent)}.label{display:inline-block;padding:2px 6px;border-radius:4px}.failure{color:#ffb3a9;background:#442c31}.no_failure_detected{color:#79ead2;background:#21413d}.unknown{color:#ffe0a0;background:#463b28}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.5 ui-monospace,monospace;color:#c4dce4}footer{margin-top:22px;color:var(--muted);font-size:13px}@media(max-width:800px){.layout{grid-template-columns:1fr}.stats{grid-template-columns:repeat(2,1fr)}header{display:block}}
</style></head><body><main><header><div><div class="brand">APPXOLUTION</div><h1>Agent Guardian</h1><div class="muted">Trace diagnostics · Prototype v0.1</div></div><div class="muted">Local validation</div></header>
<div class="notice"><strong>Synthetic data only.</strong> These fixtures were authored for development; results do not validate TrajectDB, official contest data or real-world accuracy.</div>
<section class="stats">__CARDS__</section>
<div class="layout"><section class="panel"><h2>Run diagnostics</h2><label>Filter verdict <select id="filter"><option value="">All runs</option><option value="failure">Failure</option><option value="no_failure_detected">No failure detected</option><option value="unknown">Unknown</option></select></label><div class="scroll"><table><thead><tr><th>Run</th><th>Verdict</th><th>Root</th><th>Cause</th></tr></thead><tbody>__ROWS__</tbody></table></div></section>
<section class="panel"><h2>Evidence and trace</h2><div id="selected" aria-live="polite">Select a run to inspect the underlying steps and diagnostic evidence.</div><pre id="detail"></pre></section></div><footer>Generated from the included Python benchmark. No external services or network requests.</footer></main>
<script type="application/json" id="data">__DATA__</script>
<script>const data=JSON.parse(document.getElementById('data').textContent);const filter=document.getElementById('filter');filter.addEventListener('change',()=>{document.querySelectorAll('tbody tr').forEach(r=>r.hidden=!!filter.value&&r.dataset.verdict!==filter.value)});document.querySelector('tbody').addEventListener('click',e=>{const b=e.target.closest('button[data-run]');if(!b)return;document.getElementById('selected').textContent=b.dataset.run;document.getElementById('detail').textContent=JSON.stringify(data[b.dataset.run],null,2)});</script></body></html>'''
    Path("Xolution_Agent_Guardian_Report.html").write_text(template.replace("__CARDS__",panels).replace("__ROWS__",table).replace("__DATA__",data),encoding="utf-8")
if __name__=="__main__":main()
