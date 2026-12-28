tcpdump -nr ~/captura.pcap port 53 and host 10.0.3.26 2>/dev/null | grep -o 'A? .*' | sort | uniq -c
tcpdump -A -nr ~/captura.pcap host 203.0.113.50 2>/dev/null | grep -aE 'GET|Host|bash'
echo faturas-toner.test > ~/site.txt; echo /docs/fatura-2207.pdf > ~/ficheiro.txt; echo script > ~/verdade.txt
