ps -eo pid,ppid,args | grep '[t]oner'
sudo pkill -f guarda.sh; sudo pkill -x toner
sudo rm /etc/cron.d/sistema; sudo rm -r /usr/local/lib/.t
sed -i '/suporte@toner/d' ~/.ssh/authorized_keys
