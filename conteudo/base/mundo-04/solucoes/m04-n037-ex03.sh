cd ~/loja
kubectl logs deployment/montra
sed -i 's/catalogos/catalogo/' montra.yaml
kubectl apply -f montra.yaml
kubectl logs deployment/catalogo
sed -i 's/8080/5000/' catalogo-servico.yaml
kubectl apply -f catalogo-servico.yaml
kubectl rollout status deployment/montra --timeout=20s
sleep 1
