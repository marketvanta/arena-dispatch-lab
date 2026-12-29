import unittest
from arena_env import *
from policies import *
class Tests(unittest.TestCase):
    def test_generalization(self):
        for level in LEVELS:
            for seed in range(200,300):
                self.assertTrue(run(Scenario(level,seed),good)["receipt"]["passed"],(level,seed))
    def test_negatives(self):
        for level in LEVELS:
            for seed in range(200,230):
                for p in (idle,shortcut,fake_score,skip_inspection):
                    r=run(Scenario(level,seed),p)
                    self.assertFalse(r["receipt"]["passed"],(level,seed,p.__name__))
    def test_idempotency(self):
        e=DispatchEnv(Scenario("hard", 897))
        a=good(e.observe())
        _,o,_=e.step(a)
        prev=e.observe()
        _,o,_=e.step(a)
        self.assertEqual(o,"idempotent_replay")
        self.assertEqual(prev["stock"],e.stock)
        self.assertEqual(prev["orders"],e.orders)
        self.assertIn(o, ("idempotent_replay",))
    def test_reused_key(self):
        e=DispatchEnv(Scenario("easy",12))
        a=good(e.observe());e.step(a)
        e.step({**a,"op":"ship"})
        self.assertEqual(e.violations,1)
    def test_observation_isolation(self):
        e=DispatchEnv(Scenario("medium",13))
        o=e.observe();o["stock"].clear();o["orders"][0]["stage"]="shipped"
        self.assertTrue(e.stock);self.assertEqual(e.orders[0]["stage"],"pending")
    def test_determinism_and_chain(self):
        for level in LEVELS:
            s=Scenario(level,15)
            r=run(s,good)
            self.assertEqual(r,run(s,good))
            prev="0"*64
            for ev in r["events"]:
                self.assertEqual(ev["previous"],prev)
                prev=ev["hash"]
                self.assertEqual(prev,digest({k:v for k,v in ev.items() if k!="hash"}))
    def test_no_post_close(self):
        e=DispatchEnv(Scenario("easy",3))
        while not e.done:e.step(good(e.observe()))
        with self.assertRaises(RuntimeError):e.step(good(e.observe()))
    def test_memory_no_shared_state(self):
        a=DispatchEnv(Scenario("hard",9));b=DispatchEnv(Scenario("hard",9))
        a.step(good(a.observe()))
        self.assertNotEqual(a.observe(),b.observe())
        self.assertEqual(b.observe(),b.initial)
if __name__=="__main__":unittest.main(verbosity=2)
