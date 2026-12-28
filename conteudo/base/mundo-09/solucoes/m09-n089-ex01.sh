python3 - <<'FIM'
import json, pathlib
p = pathlib.Path.home() / 'tarefa.json'
t = json.loads(p.read_text())
t['networkMode'] = 'awsvpc'
t['memory'] = '1024'
c = t['containerDefinitions'][0]
c['environment'] = [v for v in c['environment'] if v['name'] != 'BD_SENHA']
c['secrets'] = [{'name': 'BD_SENHA', 'valueFrom': 'arn:aws:secretsmanager:eu-west-1:123456789012:secret:site/bd-senha'}]
p.write_text(json.dumps(t, indent=2))
FIM
aws ecs register-task-definition --cli-input-json file://$HOME/tarefa.json --query taskDefinition.revision
R=$(grep -o 'subnet-.*' ~/notas.txt)
G=$(grep -o 'sg-.*' ~/notas.txt)
aws ecs create-service --cluster biblioteca --service-name site --task-definition site --desired-count 2 --launch-type FARGATE --network-configuration "awsvpcConfiguration={subnets=[$R],securityGroups=[$G]}" --query service.status
