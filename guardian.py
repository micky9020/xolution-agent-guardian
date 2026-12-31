"""Xolution Agent Guardian: evidence-based trace diagnosis, standard library only."""
from __future__ import annotations
import argparse, json, math, re
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

OK = {"ok", "success", "succeeded", "completed", "pass", "passed", "1", "status_code_ok"}
ERR = {"error", "failed", "failure", "timeout", "2", "status_code_error"}
UNKNOWN = {"unset", "unknown", "0", "status_code_unset", ""}
def status(v):
    if isinstance(v, dict): v = v.get("code", "")
    v = str(v if v is not None else "").lower()
    return "ok" if v in OK else "error" if v in ERR else "unknown"

def normalize_run(run):
    if not isinstance(run, dict) or not isinstance(run.get("steps"), list) or not run["steps"]:
        raise ValueError("A run requires a nonempty steps list")
    out = []
    ids = set()
    for i, s in enumerate(run["steps"], 1):
        if not isinstance(s, dict) or not str(s.get("name", "")).strip():
            raise ValueError(f"Step {i}: missing operation name")
        sid = str(s.get("id", i))
        if not sid or sid in ids: raise ValueError(f"Duplicate step ID: {sid}")
        ids.add(sid)
        a = s.get("attributes", {})
        if not isinstance(a, dict): raise ValueError(f"Step {sid}: invalid attributes")
        depends = s.get("depends_on", [])
        if not isinstance(depends, list): raise ValueError(f"Step {sid}: depends_on must be a list")
        out.append(dict(id=sid, name=str(s["name"]), status=status(s.get("status")),
                        error=str(s.get("error") or ""), attributes=a, depends_on=list(map(str,depends))))
    return out

def signature(s):
    return str(s["attributes"].get("operation",s["name"])).casefold()

def reason(s):
    a=s["attributes"]
    if a.get("verified") is False: return "verification_failed"
    if a.get("required") is True and a.get("performed") is False: return "required_step_skipped"
    if s["status"] == "error":
        e=(s["error"]+" "+str(a.get("error_type",""))).lower()
        if re.search(r"timeout|timed out|deadline exceeded",e): return "timeout"
        if re.search(r"unauthori[sz]ed|forbidden|permission|401|403",e): return "authorization"
        if re.search(r"rate.limit|429|throttl",e): return "rate_limit"
        if re.search(r"invalid|schema|validation|malformed",e): return "invalid_input"
        return "execution_error"
    return None

ADVICE = {
 "verification_failed":"Check the output against the stated task contract before reporting completion.",
 "required_step_skipped":"Execute the required operation and verify its result before continuing.",
 "timeout":"Inspect dependency latency and retry with bounded backoff or a fallback.",
 "authorization":"Check the configured permissions; do not broaden access automatically.",
 "rate_limit":"Apply bounded backoff or queue requests.",
 "invalid_input":"Validate the input schema and repair malformed fields.",
 "execution_error":"Inspect this operation's recorded error and its inputs.",
 "dependency_failed":"Repair the upstream operation before retrying downstream work.",
}

def diagnose(run, reference=None):
    steps=normalize_run(run)
    unresolved={}; recovered=[]; warnings=[]; last={}
    for s in steps:
        key=signature(s)
        hint=s["attributes"].get("retry_group")
        # Explicit retry group disambiguates repeated independent calls.
        key=(key, str(hint)) if hint is not None else (key, None)
        why=reason(s)
        if why:
            unresolved[s["id"]]=(s,why)
            last[key]=s["id"]
        elif s["status"]=="ok" and key in last:
            old=last[key]
            if hint is not None or str(s["attributes"].get("retry_of",""))==old:
                if old in unresolved:
                    recovered.append(old); unresolved.pop(old)
                last.pop(key,None)
        elif s["status"]=="unknown":
            warnings.append(s["id"])
    # Resolve a chain of retries on a single explicit group.
    for s in steps:
        group=s["attributes"].get("retry_group")
        if group is not None and s["status"]=="ok" and reason(s) is None:
            for sid,(p,_) in list(unresolved.items()):
                if p["attributes"].get("retry_group")==group and signature(p)==signature(s) and steps.index(p)<steps.index(s):
                    recovered.append(sid); unresolved.pop(sid)
    candidates=[]
    for s,why in unresolved.values():
        upstream=[d for d in s["depends_on"] if d in unresolved]
        candidates.append((s,why,upstream))
    # A failed upstream dependency is more informative than its downstream symptom.
    roots=[x for x in candidates if not x[2]]
    divergence=None
    if reference:
        ref=normalize_run(reference)
        a=[signature(x) for x in ref]; b=[signature(x) for x in steps]
        for tag,i,j,k,l in SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes():
            if tag!="equal":
                divergence={"type":tag,"reference_steps":[x["id"] for x in ref[i:j]],"observed_steps":[x["id"] for x in steps[k:l]],
                            "reference_operations":a[i:j],"observed_operations":b[k:l]}; break
        if divergence is None:
            for p,q in zip(ref,steps):
                if p["status"]!=q["status"] or reason(p)!=reason(q):
                    divergence={"type":"status/evidence","reference_steps":[p["id"]],"observed_steps":[q["id"]],
                                "reference_operations":[p["name"]],"observed_operations":[q["name"]]};break
    result={"run_id":str(run.get("run_id","unnamed")),"verdict":"unknown","root_step":None,"root_cause":None,
            "evidence":[],"recovered_steps":sorted(set(recovered)),"unknown_steps":warnings,"divergence":divergence}
    if candidates:
        root,why,_=(roots or candidates)[0]
        result.update(verdict="failure",root_step=root["id"],root_cause=why,
                      evidence=[{"step":s["id"],"operation":s["name"],"status":s["status"],"error":s["error"],
                                 "cause":w,"failed_dependencies":dep,
                                 "verified":s["attributes"].get("verified"),"performed":s["attributes"].get("performed")} for s,w,dep in candidates],
                      recommendation=ADVICE[why])
    elif not warnings and steps[-1]["status"]=="ok": result["verdict"]="no_failure_detected"
    else: result["recommendation"]="Incomplete or ambiguous trace; collect missing evidence."
    return result

def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))

def write_json(p,x):
    Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs",help="JSON array of normalized runs")
    p.add_argument("--reference",help="optional known-good normalized run")
    p.add_argument("--out",default="diagnoses.json")
    args=p.parse_args()
    runs=read_json(args.runs)
    if not isinstance(runs,list): p.error("runs must be an array")
    ref=read_json(args.reference) if args.reference else None
    result=[diagnose(r,ref) for r in runs]; write_json(args.out,result)
    print(f"Analyzed {len(result)} runs -> {args.out}")
if __name__=="__main__": main()
