ps -ef | grep biblioteca
kill $(pgrep -f /opt/biblioteca/vigia)
kill $(pgrep -f /opt/biblioteca/sincroniza)
sleep 0.7
rm /var/log/biblioteca/debug.log
