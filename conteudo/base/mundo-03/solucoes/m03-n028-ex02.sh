K=$(grep -o '"[^"]*"' /etc/dkim/feira.txt | paste -sd,)
echo "txt-record=feira._domainkey.nabos.test,$K" | sudo tee -a /etc/dnsmasq.d/nabos.conf >/dev/null
sudo publicar; sleep 0.5
