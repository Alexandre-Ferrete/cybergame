sudo sed -i 's|^ssl = no|ssl = required\nssl_cert = </etc/correio/mail.crt\nssl_key = </etc/correio/mail.key|; s/^disable_plaintext_auth = no/disable_plaintext_auth = yes/' /etc/dovecot/dovecot.conf
sudo doveadm reload; sleep 0.7
