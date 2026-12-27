ps aux --sort=-%cpu | head -n 5
kill $(pgrep -f /opt/biblioteca/indexador)
