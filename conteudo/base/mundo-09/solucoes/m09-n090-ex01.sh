cd ~/loja
sed -i 's#catalogo/base#catalogo/bd#; s/property: numero/property: versao/' segredo.yaml
sed -i 's/minAvailable: 2/minAvailable: 1/' pdb.yaml
kubectl apply -f .
for i in $(seq 40); do kubectl get secret catalogo-bd >/dev/null 2>&1 && break; sleep 0.2; done
kubectl rollout status deployment/catalogo --timeout=30s
kubectl drain no1 --ignore-daemonsets --timeout=40s
kubectl rollout status deployment/catalogo --timeout=20s
