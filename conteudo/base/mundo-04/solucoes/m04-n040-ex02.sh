cd ~/loja
kubectl describe pods | tail -5
sed -i 's/cpu: 2500m/cpu: 200m/' catalogo.yaml
kubectl apply -f catalogo.yaml
sleep 2
kubectl logs deployment/catalogo
sed -i 's#path: /saude#path: /pronto#' catalogo.yaml
kubectl apply -f catalogo.yaml
kubectl rollout status deployment/catalogo --timeout=25s
