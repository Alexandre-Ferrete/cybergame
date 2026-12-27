ss -ltn
sed -i 's/127.0.0.1/0.0.0.0/' ~/catalogo.conf
~/catalogo.sh parar
~/catalogo.sh arrancar
