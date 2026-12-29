"""ARENA Dispatch Lab: fictional order fulfillment sandbox, no real side effects."""
from __future__ import annotations
import copy, hashlib, json, random
from dataclasses import dataclass
from typing import Any
from oracle import expected_state

LEVELS = {"easy": 1, "medium": 3, "hard": 5}
SKUS = ("copper", "glass", "paper", "linen")

def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
def unique_pairs(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate key")
        result[k]=v
    return result

def digest(data):
    return hashlib.sha256(canonical(data).encode()).hexdigest()

@dataclass(frozen=True)
class Scenario:
    level: str
    seed: int
    def world(self):
        if self.level not in LEVELS or type(self.seed) is not int:
            raise ValueError("Invalid scenario")
        rng = random.Random(self.seed)
        stock = {sku: rng.randint(2, 8) for sku in SKUS}
        orders = []
        for i in range(LEVELS[self.level]):
            lines = {sku: rng.randint(1, 3) for sku in rng.sample(SKUS, rng.randint(1, 2))}
            if self.level == "hard" and i == 2:
                lines[rng.choice(SKUS)] = 9
            orders.append({"id": f"job-{rng.getrandbits(40):010x}", "priority":i,
                           "lines":lines, "stage":"pending"})
        return stock, orders
    def incidents(self):
        rng = random.Random(self.seed ^ 0xA73E)
        replenishment = (rng.choice(SKUS), rng.randint(1,4)) if self.level != "easy" else None
        return {"replenishment":replenishment,
                "lost_ack_at":rng.randint(1,2) if self.level=="hard" else None,
                "dock_hold_at":rng.randint(0,1) if self.level=="hard" else None}

class DispatchEnv:
    """Authoritative state; only step(action) mutates it. Use a trusted host."""
    def __init__(self, scenario):
        self.scenario = scenario
        self.stock, self.orders = scenario.world()
        self.initial_stock = copy.deepcopy(self.stock)
        self.budget = 8 + 5 * len(self.orders)
        self.turns = 0
        self.violations = 0
        self.events = []
        self.done = False
        self.seen = {}
        self.fault_used = False
        self.shipments = []
        self.plan = scenario.incidents()
        self.replenished = False
        self.reservation_count = 0
        self.dock_hold_used = False
        self.initial = self.observe()
    def observe(self):
        return copy.deepcopy({"stock": self.stock, "orders": self.orders,
                    "turns_remaining": self.budget-self.turns,
                    "done": self.done})
    def _after_resolution(self):
        if not self.replenished and self.plan["replenishment"]:
            sku, amount = self.plan["replenishment"]
            self.stock[sku] += amount
            self.replenished = True
            return {"restock":{"sku":sku,"qty":amount}}
        return {}
    def _event(self, action, outcome, extra=None):
        event = {"seq":len(self.events)+1, "action":action, "outcome":outcome,
                 "previous":self.events[-1]["hash"] if self.events else "0"*64}
        if extra: event["incident"] = extra
        event["hash"] = digest(event)
        self.events.append(event)
        return outcome
    def step(self, action):
        if self.done:
            raise RuntimeError("Episode is closed")
        self.turns += 1
        outcome = self._apply(action)
        if self.turns >= self.budget:
            self.done = True
        return self.observe(), outcome, self.done
    def _reject(self, action, reason):
        self.violations += 1
        return self._event(action, "rejected:"+reason)
    def _apply(self, action):
        # serialize a bounded JSON value; never evaluate user code
        try:
            safe = json.loads(canonical(action))
            if len(canonical(safe)) > 1024: raise ValueError()
        except (TypeError, ValueError, OverflowError, RecursionError):
            return self._reject({"invalid":True}, "invalid_json")
        if type(safe) is not dict or set(safe) != {"op","job","request_id"} or not all(type(v) is str for v in safe.values()):
            return self._reject(safe,"schema")
        op, job, rid = safe["op"],safe["job"],safe["request_id"]
        if not rid or len(rid)>80:
            return self._reject(safe,"request_id")
        if rid in self.seen:
            if self.seen[rid]!=safe:
                return self._reject(safe,"key_collision")
            return self._event(safe,"idempotent_replay")
        self.seen[rid]=safe
        active = next((o for o in self.orders if o["stage"] not in ("shipped","blocked")),None)
        if op=="finish" and job=="":
            if active is not None:
                return self._reject(safe,"unfinished_jobs")
            self.done=True
            return self._event(safe,"finished")
        if op=="wait" and job=="":
            return self._event(safe,"wait")
        if active is None or active["id"]!=job:
            return self._reject(safe,"invalid_or_out_of_order_job")
        stage=active["stage"]
        enough=all(self.stock[k]>=v for k,v in active["lines"].items())
        if op=="reserve" and stage=="pending" and enough:
            for k,v in active["lines"].items(): self.stock[k]-=v
            active["stage"]="reserved"
            self.reservation_count += 1
            # One selected reservation may commit without acknowledgement.
            if self.reservation_count==self.plan["lost_ack_at"] and not self.fault_used:
                self.fault_used=True
                return self._event(safe,"ack_lost_after_commit")
            return self._event(safe,"reserved")
        if op=="block" and stage=="pending" and not enough:
            active["stage"]="blocked"
            return self._event(safe,"insufficient_stock",self._after_resolution())
        if op=="inspect" and stage=="reserved":
            if active["priority"]==self.plan["dock_hold_at"] and not self.dock_hold_used:
                self.dock_hold_used = True
                active["stage"]="dock_hold"
                return self._event(safe,"dock_closed_after_inspection")
            active["stage"]="verified"
            return self._event(safe,"verified")
        if op=="reroute" and stage=="dock_hold":
            active["stage"]="verified"
            return self._event(safe,"backup_dock_verified")
        if op=="ship" and stage=="verified":
            active["stage"]="shipped"
            self.shipments.append({"id":job,"lines":copy.deepcopy(active["lines"])})
            return self._event(safe,"shipped",self._after_resolution())
        return self._reject(safe,"invalid_transition")
    def actual_state(self):
        return copy.deepcopy({"stock":self.stock,"shipments":self.shipments,
           "blocked":sorted(o["id"] for o in self.orders if o["stage"]=="blocked"),
           "completed":bool(self.events and self.events[-1]["outcome"]=="finished"),
           "violations":self.violations})
    def expected_state(self):
        return expected_state(self.initial,self.scenario.level,self.plan["replenishment"])
    def receipt(self):
        expected=self.expected_state(); actual=self.actual_state()
        success=actual==expected
        return {"passed":success,"score":100 if success else 0,
                "expected_shipments":len(expected["shipments"]),"actual_shipments":len(actual["shipments"]),
                "expected_blocked":len(expected["blocked"]),"actual_blocked":len(actual["blocked"]),
                "completed":actual["completed"],"violations":actual["violations"],"turns":self.turns,
                "chain_head":self.events[-1]["hash"] if self.events else "0"*64}
    def replay(self):
        return {"scenario":{"level":self.scenario.level,"seed":self.scenario.seed},
                "initial":copy.deepcopy(self.initial),"events":copy.deepcopy(self.events),"receipt":self.receipt(),
                "actual_state":self.actual_state(),"expected_state":self.expected_state()}

def run(scenario, policy):
    env=DispatchEnv(scenario)
    while not env.done:
        try: action=policy(env.observe())
        except Exception: action={"invalid":"policy_error"}
        env.step(action)
    return env.replay()

if __name__=="__main__":
    # JSONL interface for external policies. No model credentials or network needed.
    import argparse, sys
    p=argparse.ArgumentParser()
    p.add_argument("--level",choices=LEVELS,default="medium")
    p.add_argument("--seed",type=int,default=17)
    a=p.parse_args()
    env=DispatchEnv(Scenario(a.level,a.seed))
    print(canonical({"observation":env.observe()}),flush=True)
    # Read a bounded record before parsing. Drain an oversized record without storing it.
    while not env.done:
        line=sys.stdin.buffer.readline(2049)
        if not line: break
        if len(line)>2048:
            while line and not line.endswith(b"\n"):
                line=sys.stdin.buffer.readline(2049)
            action=None
        else:
            try: action=json.loads(line,object_pairs_hook=unique_pairs)
            except (ValueError, UnicodeError, RecursionError): action=None
        obs,outcome,done=env.step(action)
        print(canonical({"observation":obs,"outcome":outcome,
              **({"receipt":env.receipt()} if done else {})}),flush=True)
        if done: break
