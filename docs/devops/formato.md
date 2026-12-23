# Formato do conteúdo

Um nível é um ficheiro `conteudo/devops/mundo-01/nivel-NNN.toml`. O modelo mais fácil é copiar um existente. `--validar` diz o que está fora das regras.

## Nível

- `kind`: `lesson`, `zone_boss` (níveis 5 e 10 de cada mundo) ou `world_boss` (15).
- `format = "case"` nas lições e nos bosses de zona. O boss de mundo não o usa.
- `hook` é a situação, `teaser` aparece no mapa, `reference` é o manual e `cards` a teoria.
- `[guess]` é o palpite inicial: não conta para nada.
- `[boss]` dá a flag, a ferramenta e o emblema de um boss de zona, ou o enunciado e os critérios do boss de mundo.

## Exercícios

| Tipo | O jogador | Campos próprios |
| --- | --- | --- |
| `choice` | escolhe | `options`, `answer` (posição a partir de 0) |
| `truefalse` | decide | `answer` |
| `short` | escreve | `answers` |
| `shell` | escreve um comando, ou lê um output e responde | `host`, `expect`, `commands`, `answers`, `patterns`, `result` |
| `order` | ordena | `items`, já na ordem certa |
| `code` | escreve uma função | `function`, `starter`, `checks`, `hints` |
| `mission` | trabalha no seu computador | `target`, `patterns`, `hints` |

As soluções ficam em `conteudo/devops/mundo-01/solucoes/<id>-exNN.py` ou `.txt`.

## Limites do formato `case`

- `hook`: 20 a 30 palavras.
- `evidence`: 12 linhas de 72 colunas. `result`: 8 linhas de 72 colunas.
- `explanation` e `teach` juntos: 45 palavras.
- No simulacro: evidências de 6 linhas de 56 colunas e `intel` de 45 palavras.

## Intros (`conteudo/devops/intros/*.toml`)

Só aparecem no browser. Cada `[[intros]]` tem `level` e 2 a 4 `[[intros.scenes]]`, com `kind`, `title` (8 palavras), `text` (30 palavras) e `items`.

| `kind` | Mostra | Elementos |
| --- | --- | --- |
| `terminal` | comandos (`label`) e o que respondem (`output`, até 7 linhas) | 1 a 3 |
| `file` | linhas de um ficheiro, com notas ao lado | 2 a 9 |
| `flow` | passos por ordem | 2 a 5 |
| `parts` | um texto partido em pedaços | 2 a 6 |
| `compare` | casos lado a lado | 2 a 4 |

Cada elemento tem `label` e `note` (14 palavras), e pode ter `tone` (`good` ou `bad`). Uma ideia por cena, com exemplos diferentes dos tickets: a intro ensina, não responde.

## Regras de escrita

- Só se avalia o que já foi ensinado nesse nível ou antes.
- Os outputs mostrados são de comandos corridos de facto. O que não puder ser corrido vai para `pendentes.md`.
- O humor fica nas falas (`conteudo/devops/narrativa.toml`), nunca nos comandos, logs ou explicações.
- As missões só escrevem dentro de `~/devops-lab`.
- A correção ignora a pontuação no fim. Se ela mudar o comando, pede aspas (`"$?"`).
- Num `shell`, aceita as variantes corretas e testa também as que têm de falhar (`tests/test_world1.py`).
