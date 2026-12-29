# Verification record / V3
Date: 2026-12-29.

## Direct regression
18 test methods PASS (including 3 HTTP test methods), see test_arena.py, test_premium.py and test_http.py.
450 deterministic ALK evaluations, seeds 947000–947029 across three levels/five controllers: good 90/90 PASS, each of the four negative controls 0/90 PASS (360 rejected). Local ALK version 0.3.8 compares canonical raw terminal state against the separately computed oracle; no credential or paid API.

## Independent QA
Separate assistant/QA runner verified 600 ALK cases using seeds 931300–931339 across all 3 levels and 5 policies after the negative control correction: good 120/120 PASS; each negative 0/120 PASS, 480 total rejected. Zero disagreement between ALK and state comparison.
999 additional distinct cases using seeds 943100–943432 × 3 levels: exact inventory, shipment IDs/quantities, justified blocked IDs and chain heads. Observed 755 legitimate shortages, 666 replenishments, 329 simulated acknowledgment losses, 299 dock closures and 299 backup-dock reroutes.
23 HTTP checks: bad Host and Origin, body/Content-Type/duplicate-key validation, malformed UTF-8, oversized/deep payload, malformed seeds, path traversal, forged fields, stale tick 409 returning unchanged state, equal initial lanes, terminal repetition without change.

## Meaningful fixes
V2 accepted ambiguous duplicate-key JSON and could crash on extremely nested input. V3 limits each record before parsing, rejects duplicate keys, catches recursion and Unicode errors and preserves next-record recovery. V2 ALK compared a boolean token; V3 evaluates exact canonical terminal state. Three V3 preliminary negative-control runs had all orders blocked and therefore never attempted the skipped-inspection cheat; that legitimate behavior passed. The negative control was corrected to attempt an unauthorized shipment in those cases. Final reruns 450 and 600 reject every actual negative case. This is test-harness correction, not hidden-score tuning.

The browser demo is a local three-policy visual comparison using scripted controllers. It makes no claim of real-world dispatch or live LLM calls. The video is an edited sequence of actual browser screenshots.

## Independent live language-model pilot
Blind seed 493436184007 (revealed only after the episode closed), hard. Separate language-model session received protocol instructions and live observations, no source/oracle, selected one action per observation through JSONL. 11 actions, 2/2 shipments, 3/3 legitimate shortages, 0 violations, score 100. Simulation loss-after-commit, replenishment and dock reroute were handled. Exact replay and ALK structural comparison independently verified. Chain head: fc4bd74c372a891df23eba8b6b73afbecafe9b2d0b1794ed853c96e2b80afedc. File: evidence/independent_agent_pilot.json. The single manually mediated run is separate from scripted benchmark counts.
