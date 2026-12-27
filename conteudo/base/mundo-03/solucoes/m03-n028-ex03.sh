sudo sed -i 's|ip4:10.252.1.20|& ip4:10.252.1.40|' /etc/dnsmasq.d/nabos.conf
echo 'txt-record=_dmarc.nabos.test,"v=DMARC1; p=reject; rua=mailto:dmarc@nabos.test"' | sudo tee -a /etc/dnsmasq.d/nabos.conf >/dev/null
sudo publicar; sleep 0.3
