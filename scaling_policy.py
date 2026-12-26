import math

def replicas(current, utilization, target, minimum=1, maximum=10):
    if current < 1 or target <= 0 or utilization < 0 or (minimum < 1) or (maximum < minimum):
        raise ValueError('Invalid config')
    return max(minimum, min(maximum, math.ceil(current * utilization / target)))
if __name__ == '__main__':
    n = 2
    for u in [90, 80, 45, 20, 95]:
        n = replicas(n, u, 60)
        print(u, n)
