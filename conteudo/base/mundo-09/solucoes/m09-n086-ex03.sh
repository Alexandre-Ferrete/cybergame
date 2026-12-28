A=$(jq -r 'select(.type=="response" and .request.operation=="read" and .request.path=="secret/data/multas/banco" and .error==null and .auth.display_name!="token-multas") | .auth.accessor' /var/log/cofre.log | sort -u)
echo $A
vault token revoke -accessor $A
