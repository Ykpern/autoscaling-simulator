"""Simulate autoscaling with configurable cooldown, replica bounds and target utilization, then compare scaling decisions and suppressed transitions."""
from app import replicas

def run(data):
    current = data['initial']
    cooldown = data.get('cooldown', 1)
    last = -cooldown
    trace = []
    for t, value in enumerate(data['utilizations']):
        desired = replicas(current, value, data['target'], data['minimum'], data['maximum'])
        before = current
        if desired != current and t - last >= cooldown:
            current = desired
            last = t
        trace.append({'tick': t, 'utilization': value, 'before': before, 'desired': desired, 'after': current, 'suppressed': desired != current})
    return {'trace': trace, 'final': current, 'scale_events': sum((r['before'] != r['after'] for r in trace)), 'suppressed': sum((r['suppressed'] for r in trace)), 'peak': max((r['after'] for r in trace), default=current)}
