sudo timeout 6 tcpdump -n -i eth0 'tcp[tcpflags] & tcp-syn != 0 and not port 80' | head -n 6
echo '10.202.60.32 10.202.1.99 4444' > ~/infetado.txt
sudo iptables -A FORWARD -d 10.202.1.99 -j DROP
