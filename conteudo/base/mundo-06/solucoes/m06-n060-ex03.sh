jq -c '.Records[] | select(.sourceIPAddress == "203.0.113.66") | [.eventTime, .eventName, .awsRegion, .requestParameters]' ~/cloudtrail.json
aws --region us-east-1 ec2 terminate-instances --instance-ids $(aws --region us-east-1 ec2 describe-instances --query 'Reservations[].Instances[].InstanceId' --output text) >/dev/null
M=$(aws s3api list-object-versions --bucket fichas-nabos --query 'DeleteMarkers[0].VersionId' --output text)
aws s3api delete-object --bucket fichas-nabos --key leitores.csv --version-id $M
aws s3api delete-bucket-policy --bucket copias-nabos
K=$(aws iam list-access-keys --user-name suporte-aws --query 'AccessKeyMetadata[0].AccessKeyId' --output text)
aws iam delete-access-key --user-name suporte-aws --access-key-id $K
for p in $(aws iam list-user-policies --user-name suporte-aws --query 'PolicyNames[]' --output text); do aws iam delete-user-policy --user-name suporte-aws --policy-name $p; done
aws iam delete-user --user-name suporte-aws
