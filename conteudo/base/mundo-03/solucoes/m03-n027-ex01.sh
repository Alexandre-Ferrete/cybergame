sudo sed -i 's|~/Mail$|~/Maildir|' /etc/dovecot/dovecot.conf
sudo doveadm reload; sleep 0.5
