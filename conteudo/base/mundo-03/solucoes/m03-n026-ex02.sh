mailq
sudo postconf -e 'relayhost ='
sudo postfix reload; sleep 0.5
sudo postqueue -f
for i in $(seq 20); do mailq | grep -q 'is empty' && break; sleep 0.3; done
