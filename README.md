# Xolution Agent Guardian v0.1
APPXOLUTION · Future AGI Hacks 2027 candidate preparation
**Status:** local prototype, not a final submission. No cloud calls, paid API, or subscriptions.

## Contest direction
Proposed problem: Open innovation (06); track: Best use of TrajectDB (04). Official event: https://spaces.geekroom.co.in/hackathons/future-agi-hacks
Deadline: Jan 7, 2027, 23:59 IST (13:29 Lima). Track award USD 500; eligibility and winner decisions remain with the organizers.
The track calls for genuine TrajectDB usage and evaluation on unfamiliar traces. The source repository must be runnable and public when submitted. A video alone does not satisfy the requirements.

## What works
The diagnostic engine parses ordered operations, checks explicit error status, failed verification and required-but-skipped tasks, handles explicitly identified recovered retries, ranks upstream unresolved failures before downstream symptoms, and compares the sequence with an optional known-good run. It returns evidence and a recommended next step. It deliberately abstains on uncertain evidence instead of treating absence of error as proof of success. It does not autonomously execute trace instructions or remediation.

## Run without dependencies
Requires Python 3.10+.
```sh
python -m unittest -v
python benchmark.py
python guardian.py evidence/synthetic_runs.json --out diagnoses.json
python report.py
```
Open Xolution_Agent_Guardian_Report.html in any browser. It is a standalone filterable report; no internet needed.
The benchmark creates 180 synthetic runs and labels with a fixed seed, including explicit failures, successful retries, normal runs, incomplete traces and downstream symptoms. Labels are generated from scenario construction; they are not competition ground truth. Perfect scores on these small, deliberately designed cases must not be extrapolated to hidden tests.

## Input contract
An array of run objects, with ordered steps. Each step has a name, ID, status (ok/error/unknown or common status aliases), optional error text, optional depends_on list of previous IDs and optional attributes. The fields verified:false or required:true plus performed:false are explicit evidence supplied by a trusted upstream validator. retry_group or retry_of are necessary to distinguish a recovered retry from an independent operation of the same name. Never infer a verdict from a run identifier. Example:
```json
[{"run_id":"example","steps":[{"id":"a","name":"fetch","status":"error","error":"deadline exceeded"},{"id":"b","name":"report","status":"error","depends_on":["a"]}]}]
```
For a known-good reference, pass --reference good_run.json. Sequence differences are descriptive, not failure labels.

## Actual TrajectDB integration: pending
Official documentation: https://docs.futureagi.com/docs/omega/guides/trajectdb
The private official SDK/source is not installed in this environment. The optional trajectdb_bridge.py uses the documented embedded API (open/query) and intentionally does not fake a successful connection. It requires an existing authorized .tdb and official SDK. Do not install an unofficial package, send credentials to a third party, or accept a paid plan. Execute only when the competition account grants access and the correct SDK is available. The bridge has not been executed against real TrajectDB. Inspect actual schema and return type before mapping rows into canonical runs; verify parent/dependency semantics and ordering. Do not include private traces or access keys in a public repository.

## Next steps before submission
1. Confirm waitlist approval, official trace dataset and exact track submission instructions.
2. Verify supported TrajectDB access and adapt official trace format without inventing missing fields.
3. Run a real ingest/read round trip with authorized data and test labeled organizer runs; keep the answers separate.
4. Evaluate held-out cases, false alarms, correct root step and abstentions; document limitations.
5. Publish runnable source without secrets or restricted organizer data, record a short demo with real results, and complete official submission.
6. Disclose any pre-existing work (this implementation was started for this event; no earlier APPXOLUTION code was copied). Confirm final rules with organizers.

Limitations: rule-based, not a learned model; no semantic verification of arbitrary LLM responses; no inference of hidden failures in otherwise successful traces; assumes ordered steps, meaningful explicit status/evidence and dependencies; same workflow reference should be selected by caller; no actual TrajectDB or contest validation yet.
