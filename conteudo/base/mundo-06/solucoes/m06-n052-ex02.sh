M=$(aws s3api list-object-versions --bucket fichas-nabos --prefix leitores.csv --query 'DeleteMarkers[0].VersionId' --output text)
aws s3api delete-object --bucket fichas-nabos --key leitores.csv --version-id $M
