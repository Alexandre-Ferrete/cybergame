curl -i http://127.0.0.1
nmap 10.15.3.80
sed -i 's/8080/8088/' ~/entrada.conf
~/entrada.sh parar
~/entrada.sh arrancar
