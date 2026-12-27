echo 10.254.1.50 | sudo tee -a /etc/postgrey/whitelist_clients >/dev/null
sudo pkill -HUP -f postgrey; sleep 0.7
