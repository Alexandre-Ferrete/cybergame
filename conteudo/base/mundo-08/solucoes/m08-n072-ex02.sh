cat > ~/minhas.rules <<'FIM'
alert dns any any -> any any (msg:"nome do toner"; dns.query; dotprefix; content:".toner.test"; endswith; sid:1000001;)
FIM
vigia-rede ~/minhas.rules ~/captura.pcap
