grep -o 'client=.*' /var/log/mail.log | sort | uniq -c | sort -n | tail -3
echo '10.255.1.66 REJECT' | sudo tee /etc/postfix/bloqueados >/dev/null
sudo postconf -e 'smtpd_recipient_restrictions = check_client_access cidr:/etc/postfix/bloqueados, permit_mynetworks, reject_unauth_destination'
sudo postfix reload; sleep 0.5
