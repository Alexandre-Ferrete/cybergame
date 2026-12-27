ss -ltnp
kill $(ss -ltnpH 'sport = :8080' | grep -o 'pid=[0-9]*' | cut -d= -f2)
sleep 0.3
~/catalogo.sh arrancar
