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

## Regras para escrever um

- Tem de vir avariado: pelo menos um objetivo falha à partida.
- Os testes veem efeitos, não métodos. "A Ana consegue criar um ficheiro" em vez de "a pasta tem o modo 770".
- Inclui sempre um objetivo que proteja o que não devia mudar.
- O enunciado diz tudo o que é verificado. Nenhum objetivo é surpresa.
- Os testes não alteram a máquina: podem correr muitas vezes.

`tests/test_lab_real.py` confirma as regras 1 e 5, e que a solução cumpre tudo, em máquinas verdadeiras. Salta se não houver Docker ou a imagem.

## A máquina

`cyberjogo/lab.py` é o único módulo que fala com o Docker. Cada máquina é um contentor de `cyberjogo/lab_image/Dockerfile` (Ubuntu 24.04), sem rede, sem pastas do computador, com 256 MB de memória, 1 CPU, 200 processos e só as permissões precisas para `sudo` e `chown`. O jogador é `ops`, com `sudo` lá dentro.

Há no máximo uma máquina por área. É apagada ao resolver, adiar, sair do ticket ou fechar o jogo; se o jogo for morto à força, apaga-se sozinha ao fim de 4 horas. Mudar o Dockerfile muda a etiqueta da imagem, e o jogo volta a pedir para a preparar.

O terminal é o xterm.js (em `static/vendor/`, licença MIT). O browser lê com um pedido que espera por texto novo e escreve com POST, pelas mesmas defesas do resto do jogo.

Um contentor não é uma máquina virtual: partilha o kernel. Chega para o próprio jogador treinar, não para correr código em que não confies.
