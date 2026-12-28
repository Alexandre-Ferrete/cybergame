# Personagens

## Várias pessoas no mesmo computador

- "Personagens", no menu, mostra quem joga neste computador. Dá para criar (até 8), trocar, mudar o nome e remover.
- Cada personagem tem o seu progresso, o seu objetivo semanal, o seu código e o seu aspeto. Não se partilha nada.
- O jogo reabre com a última personagem que jogou.
- **Não há palavras-passe.** Serve para não misturar o progresso, não para o esconder.
- A primeira personagem fica com o progresso que já existia, nas pastas de sempre, e não se remove.
- Remover não apaga: a pasta passa para `jogadores/removidos/`.

Joga uma pessoa de cada vez. Ao trocar, os separadores que estavam abertos com a outra personagem deixam de ser aceites e pedem para recarregar: assim nunca escrevem no progresso errado (em `web/table.py`, cada pessoa tem uma aplicação com o seu token).

## Onde fica guardado

`~/.cyberjogo-base/jogadores/` (ou `jogadores/` dentro da pasta de `--estados`):

```text
jogadores.json                      # nomes e quem jogou por último
jogador-2/<área>/progresso.json     # e o resto dos ficheiros dessa área
removidos/
```

Se a lista se estragar, fica de lado com `.corrompido-<data>` e as personagens voltam a aparecer pelas pastas, com nomes "Jogador N". Não abras dois jogos ao mesmo tempo sobre a mesma pasta: ganha o último a gravar. `--resumo-registo` mostra a primeira; para outra, indica o ficheiro com `--estado`.

## Personalizar

- 13 partes: sexo, tamanho, tom de pele, expressão, olhos, barba, óculos, penteado, cor do cabelo, o que leva na cabeça, roupa, cor da roupa e calças. Qualquer combinação serve, seja qual for o sexo.
- O sexo muda o desenho e o nome do cargo ("Estagiária"). "Prefiro não dizer" é a opção de origem.
- "Ao calhas" sorteia tudo menos o sexo e o tom de pele.
- É só visual e guarda-se logo, em `personagem`, no progresso dos capítulos comuns.

As opções estão em `web/look.py`, os nomes em `menu.js` (`PARTS`), o desenho em `menu.html` (`data-only` e `data-not`) e as cores em `menu.css`.
