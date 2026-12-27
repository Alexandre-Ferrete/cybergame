cd ~/loja
kubectl get endpoints catalogo
kubectl get pods --show-labels
sed -i 's/app: catalogo$/app: catalogo-livros/' servico.yaml
kubectl apply -f servico.yaml
sleep 1
