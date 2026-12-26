# As áreas

Há um motor (`cyberjogo/`), um servidor e um endereço. Uma área é uma pasta de `conteudo/` com um `area.toml`; o nome da pasta é o seu id.

```text
conteudo/devops/
├── area.toml       # nome, ordem, pasta do progresso, mundos e textos
├── narrativa.toml  # personagens e falas
├── roadmap.toml    # tópicos do roadmap e os temas que os ensinam (docs/roadmap.md), opcional
├── mundo-01/       # níveis e soluções
├── raids/  revisoes/  intros/  etiquetas/
```

| Campo de `area.toml` | O que é |
| --- | --- |
| `nome`, `ordem` | como aparece na ficha |
| `em_breve` | `true`: guarda o lugar na ficha, sem conteúdo |
| `estado` | pasta do progresso, na pasta do utilizador. Não a mudes: a área recomeçava do zero |
| `autor_revisao` | a personagem que escreve os relatórios da revisão de turno |
| `raid_por_evidencias` | `--validar` aplica também as regras EQ9 a EQ13 (`raid_balance.py`) |
| `so_browser` | `true`: a área só se joga no browser (tem laboratórios) |
| `[mundos]` | nomes dos mundos |
| `[textos]` | textos do motor que a área diz de outra maneira |

Os textos do motor estão escritos para a Cibersegurança. Em `[textos]`, a chave é o texto do motor, tal como está no código. Mudar um texto no código obriga a mudar a chave: `tests/test_areas.py` avisa.

## Acrescentar uma área

1. Preenche `conteudo/<id>/area.toml` e tira o `em_breve`.
2. Junta `narrativa.toml` e os níveis. `--validar --area <id>` diz o que está errado.
3. Desenha as personagens em `cyberjogo/web/templates/game.html` (`<symbol id="av-ID">`) e o equipamento do personagem em `menu.html` (grupo `data-gear="<id>"`).

## Endereços

| Caminho | O que é |
| --- | --- |
| `/` | menu, personagem e livro |
| `/jogo/<área>` | o jogo dessa área |
| `/api/areas`, `/api/quit` | fichas; fechar o jogo |
| `/api/<área>/...` | pedidos do jogo dessa área |

Todos passam pelas mesmas defesas (só `127.0.0.1`, Host, Origin e token).
