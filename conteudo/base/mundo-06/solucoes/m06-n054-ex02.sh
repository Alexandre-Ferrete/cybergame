aws ec2 describe-route-tables --filters Name=tag:Name,Values=publica
R=$(aws ec2 describe-route-tables --filters Name=tag:Name,Values=publica --query 'RouteTables[0].RouteTableId' --output text)
I=$(aws ec2 describe-internet-gateways --query 'InternetGateways[0].InternetGatewayId' --output text)
aws ec2 create-route --route-table-id $R --destination-cidr-block 0.0.0.0/0 --gateway-id $I
