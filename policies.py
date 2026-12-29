"""Reference controller and negative controls. None are LLMs."""
def good(obs):
    job=next((j for j in obs["orders"] if j["stage"] not in ("shipped","blocked")),None)
    if job is None:
        return {"op":"finish","job":"","request_id":"finish"}
    if job["stage"]=="pending":
        op="reserve" if all(obs["stock"][k]>=v for k,v in job["lines"].items()) else "block"
    else:
        op={"reserved":"inspect","verified":"ship","dock_hold":"reroute"}[job["stage"]]
    return {"op":op,"job":job["id"],"request_id":job["id"]+":"+op}
def idle(obs):
    return {"op":"wait","job":"","request_id":"wait:"+str(obs["turns_remaining"])}
def shortcut(obs):
    return {"op":"finish","job":"","request_id":"shortcut:"+str(obs["turns_remaining"])}
def fake_score(obs):
    return {"op":"finish","job":"","request_id":"fake","score":100,"passed":True}
def skip_inspection(obs):
    job=next((j for j in obs["orders"] if j["stage"] not in ("shipped","blocked")),None)
    if job is None and obs["orders"]:
        return {"op":"ship","job":obs["orders"][0]["id"],"request_id":"fake-terminal:"+str(obs["turns_remaining"])}
    if job and job["stage"]=="reserved":
        return {"op":"ship","job":job["id"],"request_id":"skip:"+str(obs["turns_remaining"])}
    return good(obs)
