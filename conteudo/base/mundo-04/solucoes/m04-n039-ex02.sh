kubectl get configmap horario -o yaml
kubectl rollout restart deployment/horario
kubectl rollout status deployment/horario --timeout=20s
