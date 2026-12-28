sed -i '/^    salas = carrega()/d; s/^def handler/salas = carrega()\n\n\ndef handler/' ~/funcao/funcao.py
invoca ~/p1.json ~/p2.json ~/p3.json
