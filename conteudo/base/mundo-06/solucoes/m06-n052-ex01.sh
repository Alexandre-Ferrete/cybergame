aws s3 mb s3://capas-nabos
aws s3 sync ~/capas s3://capas-nabos --exclude '*.tmp'
