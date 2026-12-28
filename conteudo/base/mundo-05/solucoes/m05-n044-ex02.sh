echo '*.* @@10.51.1.30:514' | sudo tee /etc/rsyslog.d/arquivo.conf >/dev/null
sudo pkill -x rsyslogd; sleep 1; sudo rsyslogd; sleep 0.5
