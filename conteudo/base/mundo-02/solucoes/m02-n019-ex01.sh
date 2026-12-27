sudo timeout 6 tcpdump -n -A -i eth0 port 21 | grep -aE 'IP|USER' | head -n 30
echo '10.19.1.47 copias-2009' > ~/fuga.txt
