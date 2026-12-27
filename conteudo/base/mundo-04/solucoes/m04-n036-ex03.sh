cd ~/loja
kubectl describe pods | tail -5
sed -i 's/:20/:2.0/' catalogo.yaml
kubectl apply -f catalogo.yaml
kubectl rollout status deployment/catalogo --timeout=20s
