V=$(aws iam list-access-keys --user-name envio --query 'AccessKeyMetadata[0].AccessKeyId' --output text)
read ID SEGREDO <<< $(aws iam create-access-key --user-name envio --query 'AccessKey.[AccessKeyId,SecretAccessKey]' --output text)
aws configure set aws_access_key_id $ID --profile envio
aws configure set aws_secret_access_key $SEGREDO --profile envio
~/envia.sh
aws iam update-access-key --user-name envio --access-key-id $V --status Inactive
