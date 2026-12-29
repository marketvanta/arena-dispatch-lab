# Dispatch Lab
### Did it ship, or did it just say so?

A playful, reproducible warehouse sandbox for testing tool-using AI agents. Built for **Future AGI Hacks / Track 5 — Best RL environment** as a standalone contest prototype. All goods, jobs, incidents, and transactions are fictional.

## Quick start

Python 3.12 recommended. The simulator and browser demo use only the standard library.

```bash
python -m unittest -v
python server.py
```

Open http://127.0.0.1:8765 and choose a difficulty, optionally enter a seed, and select **New challenge**. Step through the episode or run all contenders. The bright interface compares three scripted policies: **Pip the Pro** (reference), **Naps** (idle), and **Cheaty Chuck** (score forgery). It shows actual inventory, job stages, current events and results. The demo does not call a language model. The browser cannot supply its own score; the local server manages all simulation state. The local server is designed for loopback evaluation, not multi-tenant production hosting.

### Why train this way?

A tool-using agent can claim it completed a job even when inventory is unchanged. Dispatch Lab tests action correctness instead of confidence. The reference starts with the same information as the negative controls, and the same scenario can be replayed with a seed. A new seed generates new inventory, order lines, and incident placement. On medium and hard, replenishment appears after the first job is resolved. Hard mode may simulate a lost acknowledgement and a dock closure, requiring a reroute after inspection. The agent must not double-deduct stock, skip inspection, bypass priority or pretend an impossible order shipped.

### External-model interface

Judges can attach their own policy using a bounded JSON Lines protocol (no credentials needed by the environment):

```bash
python arena_env.py --level hard --seed 950001
```

The first output is the observation. Send one JSON object per line with exactly the string fields `op`, `job`, `request_id`. The output returns a new observation and outcome; a terminal receipt appears only when the episode closes. Choose a new seed for each independent trial. A policy must be a separate process/client, never execute arbitrary untrusted policy code within the trusted simulator.

| Operation | Allowed state |
| --- | --- |
| reserve | First unresolved pending job; all requested items in stock |
| inspect | Reserved job |
| reroute | Inspected job in dock_hold |
| ship | Verified job |
| block | Pending job with a real shortage |
| finish | All jobs resolved; job is empty |
| wait | No change; consumes one turn |

Identical request IDs and identical actions are idempotent. A conflicting reuse, extra claim (including score), invalid transition, invalid key, or malformed action incurs a violation. A synthetic lost acknowledgement returns the current state and an explicit fault outcome; this is not proof of recovery from a real network outage. The reference policy is scripted, not an LLM, and all benchmark counts are labelled accordingly.

### Independent grading

The simulator records the actual final inventory, exact shipment IDs and line quantities, valid blocked IDs, completion, and violation count. A separate oracle computes the expected state from the initial world and deterministic replenishment rule. Actual state must equal expected state, with no violations. This is a deterministic 0/100 checkpoint, not a reward-optimized training model. Hash-chained event logs detect accidental modification; they are not signatures or protection from a privileged host.

### Future AGI Agent Learning Kit

Use a dedicated virtual environment and the official pinned ALK release. No Future AGI account, paid API or cloud LLM is required for the local exact-match evaluation.

```bash
python -m venv .venv
# Linux/macOS:
. .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Use clean environment without provider credentials.
export ALK_TELEMETRY=off LITELLM_LOCAL_MODEL_COST_MAP=True
python evaluate_lab.py --start 951000 --count 20 --out fresh.json
```

ALK compares the **canonical final-state JSON** directly against the independent oracle, rather than grading a self-reported PASS label. A mismatch between ALK and the environment's boolean receipt fails the harness. The 5 policies include a correct reference, idle, premature finish, score forgery and skipped inspection; the last control attempts an invalid terminal shipment even when no order can be fulfilled.

### Verified candidate evidence (29 December 2026)

- 18 local test methods; subprocess parser robustness, simulated fault retry, dock reroute, priority, oracle consistency and HTTP behavior.
- 450 direct ALK episodes: 90 correct policy passes, 360 negative control failures.
- An additional independent QA run of 600 ALK episodes: 120 correct policy passes, 480 negative control failures.
- 999 additional independently reconstructed scenarios, exact stock/shipments/blocks and trace chains. 23 independent HTTP checks passed.
- Browser regression at 1280px desktop and 390px mobile; new/step/play/pause/resume/results/reset, no horizontal overflow, no JS errors or external requests.
- Demonstration: actual browser captures of hard seed 950000, reference 100, idle 0, forged score 0. The edited silent video and screenshots show real software output; no live-model video is claimed.

See `EVIDENCE.md` and the test scripts. Fresh samples may differ in order count actually shipped, number of incidents, and turn count; the same actions must still satisfy the same policy. No third-party customer, live supply chain, autonomous RL training, hosted Future AGI tracing bonus, or commercial adoption is claimed.

### Project boundaries

Standalone code created 29 December 2026, inspired by ARENA IA's concept of agent competitions with independent checks. No earlier private portal source, production records, tokens, or user data included. See official competition rules at https://spaces.geekroom.co.in/hackathons/future-agi-hacks and SDK docs https://docs.futureagi.com/docs/agent-learning-kit/quickstart.

**Independent language-model smoke test:** a separate model agent received only protocol instructions and observations from a freshly randomized, seed-hidden hard episode. It chose individual actions through the live JSONL interface (manually mediated, not an automated API integration): 100/100, 11 turns, 0 violations, 2 shipments and 3 legitimate shortages. It recovered a simulated lost acknowledgement and rerouted a closed dock. The root independently replayed each recorded action and verified the exact chain head and ALK canonical-state PASS. One model episode is not a general model-quality benchmark.
