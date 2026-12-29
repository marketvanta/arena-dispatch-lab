import json,subprocess,sys,unittest
from arena_env import DispatchEnv,Scenario,LEVELS,run,canonical
from policies import good
class Premium(unittest.TestCase):
    def test_fresh(self):
        incidents=set()
        for level in LEVELS:
            for seed in range(928100,928350):
                r=run(Scenario(level,seed),good)
                self.assertEqual(r["actual_state"],r["expected_state"])
                self.assertTrue(r["receipt"]["passed"])
                incidents.update(x["outcome"] for x in r["events"])
        self.assertTrue({"ack_lost_after_commit","dock_closed_after_inspection","backup_dock_verified","insufficient_stock"}<=incidents)
    def test_forgery(self):
        for op in ("finish","block","ship","inspect","reroute"):
            e=DispatchEnv(Scenario("hard",23));job=e.orders[0]["id"]
            if op=="block" and not all(e.stock[k]>=v for k,v in e.orders[0]["lines"].items()):continue
            e.step({"op":op,"job":"" if op=="finish" else job,"request_id":"forged"})
            self.assertGreater(e.violations,0)
        e=DispatchEnv(Scenario("hard",42));e.step({"op":"finish","job":"","request_id":"fake","score":100});self.assertEqual(e.violations,1)
    def test_priority_and_isolation(self):
        e=DispatchEnv(Scenario("hard",42));before=e.observe()
        e.step({"op":"reserve","job":e.orders[1]["id"],"request_id":"skip"})
        self.assertEqual(e.stock,before["stock"]);self.assertEqual(e.orders,before["orders"])
    def test_dock_hold(self):
        for seed in range(1000,1100):
            e=DispatchEnv(Scenario("hard",seed))
            while not e.done:
                a=good(e.observe());e.step(a)
                if e.orders and any(o["stage"]=="dock_hold" for o in e.orders):
                    o=next(o for o in e.orders if o["stage"]=="dock_hold")
                    e.step({"op":"ship","job":o["id"],"request_id":"skip-reroute"})
                    self.assertGreater(e.violations,0);return
        self.fail("no dock incident")
    def test_fault_retry(self):
        for seed in range(1000,1100):
            e=DispatchEnv(Scenario("hard",seed))
            while not e.done:
                a=good(e.observe());_,o,_=e.step(a)
                if o=="ack_lost_after_commit":
                    stock=dict(e.stock);stage=e.observe()["orders"]
                    _,outcome,_=e.step(a);self.assertEqual(outcome,"idempotent_replay")
                    self.assertEqual(e.stock,stock);self.assertEqual(e.orders,stage);return
        self.fail("no simulated ACK incidence")
    def test_bounded_jsonl(self):
        lines=[b'{"op":"finish","op":"wait","job":"","request_id":"duplicate"}',b'['*12000+b']'*12000,b'\xff',b'{"op":"wait","job":"","request_id":"valid"}']
        p=subprocess.run([sys.executable,"arena_env.py","--level","easy","--seed","19"],input=b"\n".join(lines)+b"\n",capture_output=True,check=True,timeout=10)
        rows=[json.loads(x) for x in p.stdout.splitlines()]
        self.assertEqual(len(rows),5)
        for row in rows[1:4]:self.assertTrue(row["outcome"].startswith('rejected:'))
        self.assertEqual(rows[4]["outcome"],"wait")
    def test_oracle_not_receipt_token(self):
        e=DispatchEnv(Scenario("medium",19))
        while not e.done:e.step(good(e.observe()))
        self.assertEqual(e.actual_state(),e.expected_state())
        e.stock["paper"]+=1
        self.assertNotEqual(e.actual_state(),e.expected_state());self.assertFalse(e.receipt()["passed"])
if __name__=="__main__":unittest.main(verbosity=2)
