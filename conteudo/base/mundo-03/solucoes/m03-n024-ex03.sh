sudo sed -i 's|^Allow .*|&\nAllow 10.243.1.0/24|; s|^# Filter|Filter|' /etc/tinyproxy/tinyproxy.conf
echo 'apostas.test' | sudo tee -a /etc/tinyproxy/filter >/dev/null
sudo pkill -x tinyproxy; sleep 0.5; sudo tinyproxy; sleep 0.3
