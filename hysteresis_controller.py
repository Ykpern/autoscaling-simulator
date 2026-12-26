"""Autoscaling stabilization with separate scale-up/down intervals."""

import math

def analyze(data):
    current=data["initial"]; cooldown=data["cooldown"]; last_change=-cooldown
    timeline=[]; pending_down=0
    for tick,value in enumerate(data["utilizations"]):
        if value<0: raise ValueError("Negative utilization")
        requested=max(data["minimum"],min(data["maximum"],math.ceil(current*value/data["target"])))
        pending_down=pending_down+1 if requested<current else 0
        if tick-last_change>=cooldown and (requested>current or pending_down>=2):
            current=requested; last_change=tick; pending_down=0
        timeline.append({"tick":tick,"utilization":value,"requested":requested,"replicas":current})
    return {"timeline":timeline,"final_replicas":current,"replica_ticks":sum(r["replicas"] for r in timeline)}
