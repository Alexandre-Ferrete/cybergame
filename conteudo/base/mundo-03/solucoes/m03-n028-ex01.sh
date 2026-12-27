echo 'txt-record=nabos.test,"v=spf1 ip4:10.250.1.20 -all"' | sudo tee -a /etc/dnsmasq.d/nabos.conf >/dev/null
sudo publicar; sleep 0.3
