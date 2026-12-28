aws ec2 describe-instances --query 'Reservations[].Instances[].[InstanceId,ImageId,InstanceType,SubnetId,Tags[0].Value]' --output text
SG=$(aws ec2 describe-security-groups --filters Name=group-name,Values=web --query 'SecurityGroups[0].GroupId' --output text)
SB=$(aws ec2 describe-subnets --filters Name=tag:Name,Values=publica-b --query 'Subnets[0].SubnetId' --output text)
V=$(aws ec2 describe-instances --filters Name=tag:Name,Values=site --query 'Reservations[0].Instances[0].InstanceId' --output text)
aws ec2 run-instances --image-id ami-12345678 --instance-type t3.small --subnet-id $SB --security-group-ids $SG --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=site}]' >/dev/null
aws ec2 terminate-instances --instance-ids $V
