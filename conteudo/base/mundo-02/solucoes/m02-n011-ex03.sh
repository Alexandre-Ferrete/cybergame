nmap -sn 10.11.3.0/24
ip neigh | grep -i 4f:07 | cut -d' ' -f1 > ~/multas.txt
