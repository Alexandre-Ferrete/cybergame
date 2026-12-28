jq -c '.Records[] | select(.eventName == "CreateAccessKey") | .requestParameters' ~/cloudtrail.json
V=$(aws configure get aws_access_key_id --profile site); C=$(aws configure get aws_access_key_id --profile copias)
read ID SEGREDO <<< $(aws iam create-access-key --user-name site --query 'AccessKey.[AccessKeyId,SecretAccessKey]' --output text)
aws configure set aws_access_key_id $ID --profile site; aws configure set aws_secret_access_key $SEGREDO --profile site
aws iam update-access-key --user-name site --access-key-id $V --status Inactive
for u in suporte-aws copias; do for k in $(aws iam list-access-keys --user-name $u --query 'AccessKeyMetadata[].AccessKeyId' --output text); do [ $k = $C ] || aws iam update-access-key --user-name $u --access-key-id $k --status Inactive; done; done
