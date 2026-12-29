"""Execute policies on unseen seeds and grade trusted receipts using Future AGI ALK."""
import argparse, json, os
from pathlib import Path
from arena_env import LEVELS, Scenario, run, canonical
from policies import good, idle, shortcut, fake_score, skip_inspection

def evaluate_batch(seed_start=5000, count=10):
    from fi.alk.evals import evaluate
    policies = (good,idle,shortcut,fake_score,skip_inspection)
    rows=[]
    sample=[]
    for level in LEVELS:
        for seed in range(seed_start,seed_start+count):
            for policy in policies:
                result=run(Scenario(level,seed),policy)
                receipt=result["receipt"]
                # ALK sees the exact terminal inventory/order state and an independently computed oracle.
                score=evaluate("equals",output=canonical(result["actual_state"]),
                               expected_response=canonical(result["expected_state"]))
                if type(score.passed) is not bool:
                    raise RuntimeError(f"ALK did not return a verdict: {score}")
                passed=score.passed
                if passed != receipt["passed"]:
                    raise AssertionError("ALK verdict disagrees with environment")
                expected = policy is good
                if passed != expected:
                    raise AssertionError((level,seed,policy.__name__,receipt))
                rows.append({"level":level,"seed":seed,"policy":policy.__name__,
                             "passed":passed,"negative_expected":not expected,"receipt":receipt,"actual":result["actual_state"],"expected":result["expected_state"]})
                if seed==seed_start and policy in (good,idle,fake_score): sample.append(result | {"policy":policy.__name__})
    return {"version":"arena-dispatch-lab-v3","sdk":"agent-learning-kit==0.3.8",
            "count":len(rows),"rows":rows,"sample_replays":sample}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--start",type=int,default=5000)
    p.add_argument("--count",type=int,default=10,choices=range(1,101))
    p.add_argument("--out",default="evidence/alk-results.json")
    a=p.parse_args()
    # Credentials deliberately not required. Run with a clean environment as described in README.
    report=evaluate_batch(a.start,a.count)
    Path(a.out).parent.mkdir(parents=True,exist_ok=True)
    Path(a.out).write_text(json.dumps(report,indent=2)+"\n")
    print(f"ALK evaluated {report['count']} fresh episodes.")
    for name in ("good","idle","shortcut","fake_score","skip_inspection"):
        rows=[r for r in report["rows"] if r["policy"]==name]
        print(f"{name:>18}: {sum(r['passed'] for r in rows)}/{len(rows)} passed")
