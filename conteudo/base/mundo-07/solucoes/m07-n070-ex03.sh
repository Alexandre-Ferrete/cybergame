diff -rq /srv/original /srv/balcao; crontab -l; grep -r toner /etc/cron.d
sudo rm /etc/cron.d/tinteiros
crontab -l | grep -v toner | crontab -
cp /srv/original/app.py /srv/balcao/app.py; cp /srv/original/paginas/regras.html /srv/balcao/paginas/regras.html
rm -rf /srv/balcao/.tinta
sudo pkill -x toner
reinicia-balcao
diff -rq /srv/original /srv/balcao
