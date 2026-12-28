cat > ~/minhas.rules <<'FIM'
alert http any any -> any any (msg:"script disfarcado de PDF"; http.content_type; content:"application/pdf"; file.data; content:"#!"; startswith; sid:1000001;)
FIM
vigia-rede ~/minhas.rules ~/captura.pcap
