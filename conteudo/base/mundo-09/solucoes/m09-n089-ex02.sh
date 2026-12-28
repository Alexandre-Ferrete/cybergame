aws ecs describe-services --cluster biblioteca --services site --query 'services[0].taskDefinition'
aws ecs describe-task-definition --task-definition site:2 --query taskDefinition > /tmp/t.json
python3 - <<'FIM'
import json, pathlib
t = json.load(open('/tmp/t.json'))
b = {k: t[k] for k in ('family', 'requiresCompatibilities', 'networkMode', 'cpu', 'memory', 'executionRoleArn', 'containerDefinitions')}
b['containerDefinitions'][0]['image'] = 'registo.test/site:2.0'
(pathlib.Path.home() / 'tarefa.json').write_text(json.dumps(b, indent=2))
FIM
N=$(aws ecs register-task-definition --cli-input-json file://$HOME/tarefa.json --query taskDefinition.revision)
aws ecs update-service --cluster biblioteca --service site --task-definition site:$N --query service.taskDefinition
