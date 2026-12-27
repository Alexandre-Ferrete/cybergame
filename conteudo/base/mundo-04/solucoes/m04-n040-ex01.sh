cd ~/loja
kubectl logs deployment/catalogo
kubectl delete secret catalogo
kubectl create secret generic catalogo --from-literal=SENHA=nabo-2031
sed -i 's/app: catalogos/app: catalogo/' catalogo-servico.yaml
kubectl apply -f catalogo-servico.yaml
kubectl rollout restart deployment/catalogo
kubectl rollout status deployment/catalogo --timeout=20s
sleep 1
