from scaling_policy import replicas
assert replicas(2, 90, 60) == 3
assert replicas(6, 1, 60) == 1
assert replicas(10, 200, 60, 1, 12) == 12
print('Autoscale tests passed')
