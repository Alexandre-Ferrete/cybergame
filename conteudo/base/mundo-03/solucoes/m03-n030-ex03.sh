echo '10.20.6.77 REJECT' | sudo tee /etc/postfix/bloqueados >/dev/null
sudo postconf -e 'smtpd_recipient_restrictions = check_client_access cidr:/etc/postfix/bloqueados, permit_mynetworks, reject_unauth_destination'
sudo postfix reload; sleep 0.7
mailq | awk '/gratis.test/{print $1}' | tr -d '*!' | sudo postsuper -d -
