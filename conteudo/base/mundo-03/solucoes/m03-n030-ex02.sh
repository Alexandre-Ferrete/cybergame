sudo sed -i '/v=spf1/d' /etc/dnsmasq.d/nabos.conf
echo 'txt-record=nabos.test,"v=spf1 ip4:10.20.5.20 ip4:10.20.5.40 -all"' | sudo tee -a /etc/dnsmasq.d/nabos.conf >/dev/null
sudo publicar; sleep 0.3
