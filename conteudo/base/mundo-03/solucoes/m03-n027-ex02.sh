sudo postconf -e 'mynetworks = 127.0.0.0/8 10.249.1.0/24'
sudo postfix reload; sleep 0.5
