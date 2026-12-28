cd ~/loja
sed -i 's/refreshInterval: 1h/refreshInterval: 5m/' segredo.yaml
kubectl apply -f segredo.yaml
for i in $(seq 40); do [ "$(kubectl get secret catalogo-bd -o jsonpath='{.data.versao}' | base64 -d)" = 2 ] && break; sleep 0.2; done
kubectl rollout restart deployment/catalogo
kubectl rollout status deployment/catalogo --timeout=20s
