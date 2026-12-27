cd ~/loja
kubectl describe pods | grep -A3 'Last State'
sed -i 's/limits: {memory: 64Mi}/limits: {memory: 256Mi}/' indice.yaml
kubectl apply -f indice.yaml
kubectl rollout status deployment/indice --timeout=20s
sleep 1
