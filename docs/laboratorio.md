# O laboratório

Um exercício `lab` dá ao jogador uma máquina Linux avariada e uma lista de objetivos. O jogo não olha para os comandos: só para o estado em que a máquina fica. Há sempre mais do que uma maneira de lá chegar.

```toml
[[exercises]]
type = "lab"
prompt = "O script abrir.sh não arranca. Corrige-o."     # até 60 palavras
setup = '''chmod 640 /home/ops/abrir.sh'''               # bash, como root, antes de o jogador entrar
hints = ["..."]
example = '''...'''   # opcional: um caso parecido, resolvido, depois da última pista (22 linhas de 76)
explanation = "..."
teach = "..."
[[exercises.goals]]
name = "O dono pode executar abrir.sh"                   # o jogador vê isto; até 16 palavras
test = '[ -x /home/ops/abrir.sh ]'                       # bash, como root; código 0 = cumprido
```

Só existe em níveis `format = "case"`. A solução de referência fica em `mundo-NN/solucoes/<nível>-exNN.sh` e corre como `ops`.

## Com mais máquinas

```toml
network = "10.12.2.0/24"                                 # dentro de 10.0.0.0/8, e diferente de todas as outras
address = "10.12.2.20"                                   # a máquina do jogador; o primeiro endereço é do Docker
[[exercises.hosts]]                                      # de 1 a 4
name = "balcao"
address = "10.12.2.40"
router = false                                           # true: reencaminha pacotes
setup = '''...'''
[[exercises.goals]]
name = "O balcão abre o catálogo"
test = "curl -s -m2 http://10.12.2.20:8080 | grep -q Catalogo"
host = "balcao"                                          # onde corre o teste; sem isto, na do jogador
```

- As outras máquinas arrancam e são montadas ao mesmo tempo. A do jogador é montada no fim, já com todas de pé.
- Nenhuma tem gateway nem DNS: é o `setup` que os define.
- Para várias redes num exercício, usa um `/16` e dá a cada máquina, no `setup`, um endereço `/24`. O cabo é o mesmo; são os endereços e as rotas que as separam. O motor bloqueia os avisos ICMP com que um router ensinaria o atalho.
- A máquina do jogador reencaminha sempre pacotes, para poder ser ela o router.
- `/etc/hosts` e `/etc/resolv.conf` são montados pelo Docker: dá para escrever neles, mas `sed -i` falha.
- Uma chave ou um certificado de exercício é criado no `setup`. Não se guarda nenhum no repositório.

## Com Kubernetes

`cluster = true` dá à máquina 1 GB de memória, e não se junta a `network`. O `setup` escreve as imagens em `/etc/cyberjogo/imagens.json` e corre `aglomerado`, que em cerca de 6 segundos deixa um Kubernetes com dois nós.

A API, o scheduler e os controladores são os do k3s. Os nós são `lab_image/no.py`: cada pod é um processo da máquina, com o seu IP, e os serviços são regras de iptables. Não há contentores por baixo, nem `exec`, `port-forward`, volumes ou contentores de arranque.

Cada imagem é uma entrada: `{"registo.test/catalogo:1.0": {"port": 5000, "text": "Catálogo {versao}"}}`. Pode ter `needs` (variáveis sem as quais termina), `calls` (a variável com o endereço que chama), `memory` (MiB de que precisa), `start` (segundos até responder), `health` (caminho da sonda, `/saude` se não disseres), `crash` (termina com esta mensagem) e `once` (faz o trabalho em N segundos e acaba bem).

## Com uma API

O `setup` escreve `~/api/app.py` (Flask) e acaba com `liga-api`, que entrega a pasta ao jogador e a serve em `http://127.0.0.1:5000`. Guardar o ficheiro chega: o servidor volta a lê-lo. Um erro aparece na resposta e em `~/servidor.log`.

Um objetivo prova a API numa cópia, para os dados do jogador não mudarem:

```bash
prova <<'FIM'
r = c.get("/espetaculos"); assert r.status_code == 200 and J(r) == m.ESPETACULOS
FIM
```

`m` é o `app.py` acabado de importar, `c` um cliente e `J` o JSON de uma resposta. Corre como `ops`.

Sem `app.py` na pasta, `m` e `c` são `None`, e importa-se o ficheiro do exercício. `endereco, pedidos = serve(lambda caminho, corpo: (200, '{"livres": 7}'))` finge um serviço de fora e guarda o que lhe pedem: verbo, caminho, corpo e cabeçalhos.

## Com uma base de dados

O `setup` chama `liga-base`, que arranca o PostgreSQL, cria a base `palco` e corre nela o SQL da entrada, como `ops`. Num exercício com API, `liga-base` vem antes de `liga-api`, e o `db.py` abre a base que a variável `BASE` disser, ou `palco`.

Um objetivo experimenta numa cópia, que se apaga no fim:

```bash
copia-base <<'FIM'
q "INSERT INTO pecas VALUES (7, 'Antígona', 3)"
[ "$(ficheiro /home/ops/x.sql)" = "$(q "SELECT titulo FROM pecas ORDER BY titulo")" ]
FIM
```

`q` responde a uma pergunta, uma linha por registo e `|` entre colunas; `ficheiro` corre um ficheiro. Um `prova` lá dentro usa a mesma cópia. Compara sempre com dados a mais: uma resposta escrita à mão tem de falhar. O script corre com `bash -e`, e aí um `! comando` só conta na última linha.

## Com Redis

`liga-redis` arranca o Redis na porta 6379 e corre os comandos da entrada. Os argumentos, se houver, são linhas para `/etc/redis/redis.conf`: `liga-redis "maxmemory 8mb"`.

Um objetivo experimenta numa cópia, com `copia-redis <<'FIM'`, ou em servidores novos e vazios, com `copia-redis 3 <<'FIM'`. `r` é o `redis-cli` do primeiro, e `REDIS` traz as portas, com vírgulas: o `db.py` do exercício tem de a usar. Cabe dentro de um `copia-base`, e um `prova` lá dentro fala com as cópias.

`atrasa.py ENTRA SAI SEGUNDOS`, em `/usr/local/lib`, atrasa as respostas de uma porta: serve para uma réplica que anda atrás.

## Com um desenho

`simula` experimenta o `~/desenho.toml` do jogador contra o `/srv/pedido.toml` do exercício: `leituras`, `escritas`, `pico`, `orcamento`, `cenarios` e, se houver, `parados`. Nos objetivos, `simula --prova NOME` sai com 0 se o desenho aguentar esse cenário, ou se couber no orçamento (`custo`). Os números das peças são inventados e estão no próprio `simula`: ao mudá-los, confirma que cada exercício ainda tem solução.

## Com uma página

`liga-site`, na última linha da preparação, entrega `~/site` ao jogador e serve-o em `127.0.0.1:8000`, dentro da máquina. É essa linha que troca o terminal pelo VS Code, com a página ao vivo ao lado, e que dá à máquina 1 GB de memória e 2 CPUs.

O VS Code é o `openvscode-server` (código aberto, licença MIT), afinado por `lab_image/vscode.py`: só as extensões precisas, sem loja, sem assistentes de IA e sem nada que procure a internet. Corre dentro da máquina, abre `~/site` e o primeiro ficheiro de que o enunciado fala (escreve o nome sem `~/site/`), e grava sozinho. Os comandos correm no terminal dele. `cyberjogo/web/editor.py` leva-lhe os bytes a partir de uma porta de `127.0.0.1` (8790, ou outra se estiver ocupada): só responde a quem traz o token dessa máquina, e a porta recusa pedidos de outras páginas e fecha com a máquina. A página do jogador e o VS Code usam nomes diferentes (`localhost` e `127.0.0.1`), para ela não lhe ler o token.

O editor não fecha etiquetas, aspas nem parênteses sozinho: fica exatamente o que se escreve.

Nos objetivos, `pagina [CAMINHO] [--largura N]` abre a página num Chrome verdadeiro, sem janela, e corre o JavaScript que receber. Sai com 0 se ele chegar ao fim. Ajudas: `$`, `$$`, `ve(condição, "porquê")`, `texto`, `estilo`, `caixa`, `visivel`, `papel` (o que um leitor de ecrã diz), `largura`, `escuro`, `tecla`, `escreve`, `clica`, `passa`, `contraste` e `pausa`. Mede o que se vê, e não como foi escrito: `estilo` e `caixa` em vez de procurar no ficheiro. Com menos de 600 de largura, comporta-se como um telemóvel.

Em JavaScript, `pagina_js` faz o mesmo e traz `await noutra(antes, muda)`: abre a página outra vez, com `antes` a correr primeiro (para trocar o `fetch`, por exemplo) e com `app.js` passado por `muda`, e devolve a janela dela. Serve para experimentar com outros dados, sem rede, ou depois de recarregar. `js_sem_erros [SELETOR]` falha se `app.js` der erro ao abrir ou ao carregar em cada um dos SELETOR, e diz a linha. `falta_codigo FICHEIRO TEXTO` dá a nota do que ainda lá não está. Estão em `cyberjogo/lab_checks.sh`, e não na imagem.

Em TypeScript, `liga-ts` vai na linha antes de `liga-site`. O jogador escreve `app.ts`, e a cada gravação nasce `app.js`, com as linhas no mesmo sítio. Os erros de tipos aparecem na consola da página, explicados em português (`TS_ERRORS`, em `lab.js`). `tipos_certos [exclamacao] [as]` falha se houver erros de tipos ou atalhos que os calem (`any`, `@ts-ignore` e, se pedidos, `!` e `as`). `tipos_com <<'TS'` junta esse código ao do jogador, numa cópia: com `// @ts-expect-error` por cima, confirma que o tipo recusa o que deve. Usa o TypeScript e o Node que já vêm com o VS Code da imagem (`cyberjogo/lab_tipos.js`).

Por baixo da página há uma consola: mostra os erros, explicados em português (`JS_ERRORS`, em `static/js/lab.js`), e o que se escrever com `console.log`. A página é que os conta, com um script que `cyberjogo/web/preview.py` lhe junta só quando é mostrada no painel.

O jogador tem `valida [ficheiro]`, que mostra as etiquetas mal fechadas, e `contraste COR COR`. `museu PASTA nome...` põe lá os desenhos.

A página do jogador é código dele a correr no browser dele. Por isso vem de outra porta (`cyberjogo/web/preview.py`), também só em `127.0.0.1`: para o browser é outro sítio, sem acesso ao jogo nem ao seu token, a CSP não a deixa pedir nada a mais ninguém, e não há service workers. É uma defesa contra enganos, não contra ataques: é o jogador que escreve a página, e o WebRTC, por exemplo, não passa pela CSP em todos os browsers. A porta fecha com a máquina.

Ao gravar, o painel volta à última página que lá esteve aberta. Em Telemóvel, uma página sem `viewport` aparece encolhida, como num telemóvel verdadeiro.

## Regras para escrever um

- Tem de vir avariado: pelo menos um objetivo falha à partida.
- O jogador experimenta antes de verificar. Se um objetivo conta registos, limpa primeiro, na cópia, o que ele possa ter criado.
- Os testes veem efeitos, não métodos. "A Ana consegue criar um ficheiro" em vez de "a pasta tem o modo 770".
- Inclui sempre um objetivo que proteja o que não devia mudar.
- O enunciado diz tudo o que é verificado. Nenhum objetivo é surpresa.
- Os testes não alteram a máquina: podem correr muitas vezes.

`tests/test_lab_real.py` confirma as regras 1 e 5, e que a solução cumpre tudo, em máquinas verdadeiras. Salta se não houver Docker ou a imagem.

## A máquina

`cyberjogo/lab.py` é o único módulo que fala com o Docker. Cada máquina é um contentor de `cyberjogo/lab_image/Dockerfile` (Ubuntu 24.04), sem rede, sem pastas do computador, com 384 MB de memória, 1 CPU, 200 processos e só as permissões precisas para `sudo` e `chown`. O jogador é `ops`, com `sudo` lá dentro.

Nos exercícios de rede, as máquinas ficam numa rede do Docker só delas (`--internal`, e sem endereço do lado do computador). Falam entre si e com mais ninguém: nem internet, nem computador do jogador. Têm também `NET_ADMIN`, `NET_RAW` e `SYS_CHROOT`, para rotas, firewall, capturas e SSH, que só valem dentro dessa rede.

Há no máximo um exercício aberto por área. A máquina é apagada, com a rede, ao resolver, adiar, sair do ticket ou fechar o jogo; se o jogo for morto à força, apaga-se sozinha ao fim de 4 horas, ou quando o jogo voltar a abrir uma. Mudar o Dockerfile muda a etiqueta da imagem, e o jogo volta a pedir para a preparar.

O terminal é o xterm.js (em `static/vendor/`, licença MIT). O browser lê com um pedido que espera por texto novo e escreve com POST, pelas mesmas defesas do resto do jogo.

Um contentor não é uma máquina virtual: partilha o kernel. Chega para o próprio jogador treinar, não para correr código em que não confies.

Para guardar o PID de um script na preparação, usa `pgrep -fxo`: enquanto o script arranca outro programa, existem por instantes dois processos com o mesmo nome, e o mais antigo é o certo.

## Dizer o que falta

Quando um objetivo falha, o teste pode explicar-se ao jogador: a primeira linha que escrever a começar por `nota: ` (ou por `linha N: `, como faz o `valida`) aparece ao lado de «Falta um objetivo». A nota diz o que está mal, sem dar a resposta. Sem essa linha, nada muda. Uma nota errada é pior do que nenhuma.

Nas páginas, `html_bem_escrito index.html` falha se houver etiquetas mal escritas e já traz a nota. Está em `cyberjogo/lab_checks.sh`, que vai com cada teste.

Nos exercícios com página, o VS Code abre o primeiro ficheiro citado no pedido que exista. O pedido começa pelo ficheiro que se muda.
