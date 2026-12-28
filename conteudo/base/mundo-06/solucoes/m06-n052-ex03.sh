for b in $(aws s3api list-buckets --query 'Buckets[].Name' --output text); do echo $b $(aws s3api get-bucket-location --bucket $b --output text); done
echo fichas-nabos > ~/fora.txt
