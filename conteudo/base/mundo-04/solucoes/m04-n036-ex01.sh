cd ~/loja
sed 's/catalogo/horario/g; s/replicas: 1/replicas: 2/' catalogo.yaml > horario.yaml
kubectl apply -f horario.yaml
kubectl rollout status deployment/horario --timeout=20s
