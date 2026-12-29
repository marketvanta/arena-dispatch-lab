"""Independent final state from initial inventory + public scenario policy.
Does not inspect agent claims or derive correctness from environment's PASS flag.
"""
def expected_state(initial, level, replenishment):
    stock=dict(initial["stock"]);shipped=[];blocked=[]
    for index,job in enumerate(initial["orders"]):
        lines=job["lines"]
        available=all(stock.get(sku,0)>=qty for sku,qty in lines.items())
        if available:
            shipped.append({"id":job["id"],"lines":dict(lines)})
            stock={sku:n-lines.get(sku,0) for sku,n in stock.items()}
        else:
            blocked.append(job["id"])
        if replenishment and index==0:
            sku,delta=replenishment
            stock[sku]+=delta
    return {"stock":stock,"shipments":shipped,"blocked":sorted(blocked),
            "completed":True,"violations":0}
