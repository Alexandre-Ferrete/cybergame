aws ec2 describe-instances --query 'Reservations[].Instances[].[Tags[0].Value,PublicIpAddress,SecurityGroups[0].GroupName]' --output text
aws ec2 describe-security-groups --query 'SecurityGroups[].[GroupName,IpPermissions]'
printf 'feira\nensaio\n' > ~/expostas.txt
