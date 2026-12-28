aws ec2 describe-volumes --query 'Volumes[].[VolumeId,State,Tags]' --output json
for v in $(aws ec2 describe-volumes --filters Name=status,Values=available --query "Volumes[?!(Tags[?Key=='manter' && Value=='sim'])].VolumeId" --output text); do aws ec2 delete-volume --volume-id $v; done
for a in $(aws ec2 describe-addresses --query 'Addresses[?!AssociationId].AllocationId' --output text); do aws ec2 release-address --allocation-id $a; done
