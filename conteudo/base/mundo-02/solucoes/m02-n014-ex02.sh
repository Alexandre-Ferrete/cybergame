curl -i http://10.14.2.80/livros
curl -i -X POST -H 'Content-Type: application/json' -d '{"titulo": "Os Nabos", "ano": 1987}' http://10.14.2.80/livros
