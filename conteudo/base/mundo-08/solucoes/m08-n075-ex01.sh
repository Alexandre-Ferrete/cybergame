tcpdump -Anr ~/captura.pcap 'tcp port 80' 2>/dev/null | grep -aE 'Host: cat|application/pdf' | sort | uniq -c
echo 10.0.3.24 > ~/maquina.txt
echo catalogos.casa-da-cera.test > ~/dominio.txt
