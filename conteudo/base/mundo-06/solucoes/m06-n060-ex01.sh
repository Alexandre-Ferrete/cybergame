jq -r '.Records[] | [.userIdentity.userName, .userIdentity.accessKeyId, .sourceIPAddress] | @tsv' ~/cloudtrail.json | sort | uniq -c
jq -r '[.Records[] | select(.sourceIPAddress == "203.0.113.66")][0].userIdentity.accessKeyId' ~/cloudtrail.json > ~/chave.txt
echo 203.0.113.66 > ~/ip.txt
