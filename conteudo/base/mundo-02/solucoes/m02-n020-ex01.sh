sudo iptables -S FORWARD
sudo iptables -D FORWARD -s 10.201.60.0/24 -j DROP
sudo iptables -A FORWARD -s 10.201.60.0/24 -d 10.201.1.40 -j DROP
sudo iptables -t nat -A POSTROUTING -s 10.201.60.0/24 -j MASQUERADE
