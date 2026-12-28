cat > ~/loja/pdb.yaml <<'FIM'
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: catalogo
spec:
  minAvailable: 3
  selector:
    matchLabels:
      app: catalogo
FIM
kubectl apply -f ~/loja/pdb.yaml
sleep 1
kubectl drain no2 --ignore-daemonsets --timeout=40s
kubectl rollout status deployment/catalogo --timeout=20s
