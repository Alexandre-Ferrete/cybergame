W=$(aws ec2 describe-security-groups --filters Name=group-name,Values=web --query 'SecurityGroups[0].GroupId' --output text)
D=$(aws ec2 describe-security-groups --filters Name=group-name,Values=dados --query 'SecurityGroups[0].GroupId' --output text)
aws ec2 authorize-security-group-ingress --group-id $D --protocol tcp --port 5432 --source-group $W
aws ec2 authorize-security-group-egress --group-id $W --ip-permissions "IpProtocol=tcp,FromPort=5432,ToPort=5432,UserIdGroupPairs=[{GroupId=$D}]"
