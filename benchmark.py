"""Reproducible synthetic fixture generation and independent scenario-label scoring."""
import random, json, argparse
from pathlib import Path
from guardian import diagnose, write_json

def fixtures(seed, n):
    rng=random.Random(seed)
    cases=[]; labels={}
    kinds=["success","retry_success","timeout","denied","invalid","verify","skip","unknown","dependent"]
    for k in range(n):
        scenario=kinds[k%len(kinds)]
        rid=f"demo-{rng.getrandbits(64):016x}"
        ops=rng.sample(["fetch_order","check_inventory","validate_address","read_invoice","quote_shipping","retrieve_policy","check_supplier"],3)
        steps=[dict(id=f"s{i}",name=name,status="ok") for i,name in enumerate(ops)]
        idx=rng.randrange(3); t=steps[idx]; root=None; verdict="no_failure_detected"; cause=None
        if scenario=="retry_success":
            t.update(status="error",error="HTTP 429",attributes={"retry_group":"attempt-a"})
            steps.insert(idx+1,dict(id="retry",name=t["name"],status="ok",attributes={"retry_group":"attempt-a"}))
        elif scenario in {"timeout","denied","invalid","dependent"}:
            msg,cause={"timeout":("deadline exceeded","timeout"),"denied":("HTTP 403 forbidden","authorization"),
                       "invalid":("invalid payload schema","invalid_input"),"dependent":("request timed out","timeout")}[scenario]
            t.update(status="error",error=msg); root=t["id"]; verdict="failure"
            if scenario=="dependent": steps.append(dict(id="downstream",name="write_result",status="error",error="dependency unavailable",depends_on=[root]))
        elif scenario=="verify":
            t["attributes"]={"verified":False}; root=t["id"]; verdict="failure"; cause="verification_failed"
        elif scenario=="skip":
            t["attributes"]={"required":True,"performed":False}; root=t["id"]; verdict="failure"; cause="required_step_skipped"
        elif scenario=="unknown":
            t["status"]="unset"; verdict="unknown"
        steps.append(dict(id="final",name="report_result",status="ok"))
        cases.append(dict(run_id=rid,steps=steps))
        labels[rid]={"verdict":verdict,"root_step":root,"root_cause":cause}
    rng.shuffle(cases)
    return cases,labels

def score(runs,labels):
    results=[diagnose(x) for x in runs]
    tp=fp=tn=fn=abstain=roots=correct=causes=0
    for r in results:
        y=labels[r["run_id"]]; predicted=r["verdict"]; actual=y["verdict"]
        correct+=predicted==actual
        if predicted=="unknown": abstain+=1
        if actual=="failure":
            if predicted=="failure":
                tp+=1; roots+=r["root_step"]==y["root_step"]; causes+=r["root_cause"]==y["root_cause"]
            else: fn+=1
        elif actual=="no_failure_detected":
            if predicted=="failure": fp+=1
            elif predicted=="no_failure_detected": tn+=1
    metrics=dict(total=len(results),tp=tp,fp=fp,tn=tn,fn=fn,abstentions=abstain,
                verdict_accuracy=correct/len(results),precision=tp/(tp+fp) if tp+fp else None,
                recall=tp/(tp+fn) if tp+fn else None,root_accuracy=roots/(tp+fn) if tp+fn else None,
                cause_accuracy=causes/(tp+fn) if tp+fn else None,known_good_false_alarm_rate=fp/(fp+tn) if fp+tn else None)
    return metrics,results

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--seed",type=int,default=20270107);p.add_argument("--n",type=int,default=180);p.add_argument("--out",default="evidence");a=p.parse_args()
    if a.n<9: p.error("n must be at least 9")
    d=Path(a.out);d.mkdir(exist_ok=True)
    runs,labels=fixtures(a.seed,a.n);m,r=score(runs,labels)
    write_json(d/"synthetic_runs.json",runs);write_json(d/"synthetic_labels.json",labels);write_json(d/"diagnoses.json",r)
    write_json(d/"metrics.json",{"dataset":"synthetic_only","seed":a.seed,"metrics":m})
    print(json.dumps(m,indent=2))
