cd ~/loja
sed -i 's/replicas: 1/replicas: 3/; s/catalogo:1.0/catalogo:2.0/' catalogo.yaml
git commit -am 'Feira: 3 copias da versao 2.0'
git push
sleep 5
