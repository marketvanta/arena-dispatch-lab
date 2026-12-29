"""Live console demo; choose a new seed each time."""
import argparse
from arena_env import LEVELS, Scenario, DispatchEnv
from policies import good, idle, fake_score
p=argparse.ArgumentParser()
p.add_argument("--level",choices=LEVELS,default="hard")
p.add_argument("--seed",type=int,required=True)
a=p.parse_args()
for policy in (good,idle,fake_score):
    env=DispatchEnv(Scenario(a.level,a.seed))
    print("\n"+policy.__name__.upper()+" — "+a.level+" / seed "+str(a.seed))
    while not env.done:
        action=policy(env.observe())
        obs,outcome,done=env.step(action)
        if policy is good or env.turns==1 or done:
            print(f"{env.turns:2d}: {action['op']:8} {action['job']:15} {outcome}")
    print("Receipt:",env.receipt())
