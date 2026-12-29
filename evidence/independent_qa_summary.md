# Independent QA — transcribed results (not raw execution log)
A separate read-only QA agent ran the V3 verification. Its output:
- 15/15 then-existing unit test methods (2.045s).
- ALK 0.3.8: 600 cases, seeds 931300–931339 × 3 difficulties × 5 policies. Correct reference 120 pass; idle, shortcut, fake score, skip inspection 120 failures each (480 total); 0 exact-state mismatches.
- Earlier all-blocked easy seeds 931319, 931334, 931335 with no cheat attempt correctly passed before the negative-control fix. After the fix, each actually attempts forbidden terminal shipment and fails with 12 violations.
- 999 new seeds 943100–943432 per level independently recomputed; all 999 exact inventory, shipments, legitimate blocked and hash chains. 755 shortages, 666 replenishments, 329 ACK losses, 299 dock closures, 299 backup-dock reroutes.
- Independent HTTP suite 23/23 checks: root, JS, CSP, traversal, Host, Origin, media type, duplicate JSON, oversized payload, invalid UTF8, boolean seed, too-large seed, unknown run, new run, same initial stock, first step, stale tick 409, same state stale, forged score field, honest pass, idle fail, shortcut fail, terminal retry unchanged.
- Hard seed 931301 scores / violations / turns: honest 100/0/13; idle 0/0/33; shortcut 0/33/33.
- JSONL parser recovery on all levels with duplicate keys, 24KB deep payload, invalid UTF-8 and subsequent valid action.
Raw stdout was not persisted by read-only verifier; results are accurately transcribed here. The root separately persisted its own full ALK suite and unit results.
