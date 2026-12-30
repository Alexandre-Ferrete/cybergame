cd ~/loja; sed -i 's/replicas: 1/replicas: 3/' catalogo.yaml; kubectl apply -f catalogo.yaml
