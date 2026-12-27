# O laboratório

Um exercício `lab` dá ao jogador uma máquina Linux avariada e uma lista de objetivos. O jogo não olha para os comandos: só para o estado em que a máquina fica. Há sempre mais do que uma maneira de lá chegar.

```toml
[[exercises]]
type = "lab"
prompt = "O script abrir.sh não arranca. Corrige-o."     # até 60 palavras
setup = '''chmod 640 /home/ops/abrir.sh'''               # bash, como root, antes de o jogador entrar
hints = ["..."]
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

## Regras para escrever um

- Tem de vir avariado: pelo menos um objetivo falha à partida.
- Os testes veem efeitos, não métodos. "A Ana consegue criar um ficheiro" em vez de "a pasta tem o modo 770".
- Inclui sempre um objetivo que proteja o que não devia mudar.
- O enunciado diz tudo o que é verificado. Nenhum objetivo é surpresa.
- Os testes não alteram a máquina: podem correr muitas vezes.

`tests/test_lab_real.py` confirma as regras 1 e 5, e que a solução cumpre tudo, em máquinas verdadeiras. Salta se não houver Docker ou a imagem.

## A máquina

`cyberjogo/lab.py` é o único módulo que fala com o Docker. Cada máquina é um contentor de `cyberjogo/lab_image/Dockerfile` (Ubuntu 24.04), sem rede, sem pastas do computador, com 256 MB de memória, 1 CPU, 200 processos e só as permissões precisas para `sudo` e `chown`. O jogador é `ops`, com `sudo` lá dentro.

Nos exercícios de rede, as máquinas ficam numa rede do Docker só delas (`--internal`, e sem endereço do lado do computador). Falam entre si e com mais ninguém: nem internet, nem computador do jogador. Têm também `NET_ADMIN`, `NET_RAW` e `SYS_CHROOT`, para rotas, firewall, capturas e SSH, que só valem dentro dessa rede.

Há no máximo um exercício aberto por área. A máquina é apagada, com a rede, ao resolver, adiar, sair do ticket ou fechar o jogo; se o jogo for morto à força, apaga-se sozinha ao fim de 4 horas, ou quando o jogo voltar a abrir uma. Mudar o Dockerfile muda a etiqueta da imagem, e o jogo volta a pedir para a preparar.

O terminal é o xterm.js (em `static/vendor/`, licença MIT). O browser lê com um pedido que espera por texto novo e escreve com POST, pelas mesmas defesas do resto do jogo.

Um contentor não é uma máquina virtual: partilha o kernel. Chega para o próprio jogador treinar, não para correr código em que não confies.

Para guardar o PID de um script na preparação, usa `pgrep -fxo`: enquanto o script arranca outro programa, existem por instantes dois processos com o mesmo nome, e o mais antigo é o certo.
