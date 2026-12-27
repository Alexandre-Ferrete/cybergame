kubectl describe pods | tail -3
kubectl create secret generic base-de-dados --from-literal=senha=$(cat ~/senha.txt)
kubectl rollout status deployment/catalogo --timeout=20s
