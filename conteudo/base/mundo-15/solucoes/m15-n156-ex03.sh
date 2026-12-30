kubectl delete pod $(kubectl get pods -o name | head -1 | cut -d/ -f2)
