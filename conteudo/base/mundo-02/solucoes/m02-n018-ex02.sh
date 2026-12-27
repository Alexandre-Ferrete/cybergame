sudo iptables -L INPUT -n --line-numbers
sudo iptables -D INPUT 3
sudo iptables -A INPUT -p tcp --dport 80 -j DROP
