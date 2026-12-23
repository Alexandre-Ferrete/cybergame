# Intros dos níveis

Ficheiros em `conteudo/<área>/intros/*.toml`; `--validar` confirma o formato.

Só aparecem no browser. Cada `[[intros]]` tem `level` e 2 a 4 `[[intros.scenes]]`, com `kind`, `title` (8 palavras), `text` (30 palavras) e `items`.

| `kind` | Mostra | Elementos |
| --- | --- | --- |
| `terminal` | comandos (`label`) e o que respondem (`output`, até 7 linhas) | 1 a 3 |
| `file` | linhas de um ficheiro, com notas ao lado | 2 a 9 |
| `flow` | passos por ordem | 2 a 5 |
| `parts` | um texto partido em pedaços | 2 a 6 |
| `compare` | casos lado a lado | 2 a 4 |

Cada elemento tem `label` e `note` (14 palavras), e pode ter `tone` (`good` ou `bad`). Uma ideia por cena, com exemplos diferentes dos tickets: a intro ensina, não responde.
