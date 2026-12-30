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
| `capitulos` | ordem do percurso: `"1"` é o mundo 1 desta área, `"base:2"` é o mundo 2 da pasta `base`. Os mundos próprios que faltarem vêm no fim |
| `[substituidos]` | níveis próprios que um capítulo comum já ensina (`m01-n013 = "base:m02-n011"`): saem do percurso e do roadmap, mas o XP que deram fica, e os relatórios deles na revisão de turno abrem com o nível comum |
| `comum` | `true`: a pasta guarda capítulos para as outras áreas e não aparece como área |
| `passagens` | mundo de passagem = os capítulos que ele prepara |
| `introducao` | numa pasta `comum`: o mundo para quem começa do zero |
| `[mundos]` | nomes dos mundos, que são os capítulos |
| `[textos]` | textos do motor que a área diz de outra maneira |

Os textos do motor estão escritos para a Cibersegurança. Em `[textos]`, a chave é o texto do motor, tal como está no código. Mudar um texto no código obriga a mudar a chave: `tests/test_areas.py` avisa.

## Capítulos

Um tema, um capítulo. Se mais do que uma área precisar dele, vai para `conteudo/base/` e cada área pede-o em `capitulos`. Há um só jogo e um só progresso por trás dele, por isso faz-se uma vez.

- O XP, o cargo, o percurso, a semana, o livro e o inventário de uma área contam os capítulos comuns que ela pede. O XP comum não é gravado na área: soma-se ao mostrar (`cyberjogo/web/career.py`).
- O primeiro nível de cada capítulo está sempre aberto; dentro do capítulo, um nível abre quando o anterior estiver concluído, ou quando o jogador escolhe seguir em frente e o deixa por concluir. O projeto final de um mundo exige todos os outros níveis dele concluídos.
- Qualquer capítulo pode ser saltado, e retomado. Saltar vale em todas as áreas, não apaga nada e não conta como aprendido no roadmap.
- Um capítulo de `passagens` prepara outro, desta ou de outra área (`11 = ["base:1"]`). Quem já fez níveis desse outro, ou o saltou, encontra-o saltado, uma só vez.
- O capítulo de `introducao` ("Do zero") só tem perguntas e um terminal a fingir: não pede o Docker nem conhecimentos. Quem já tinha níveis feitos noutros capítulos encontra-o saltado, uma só vez; se voltar a ele, fica aberto.
- Num exercício `shell`, `files` (nome e texto) liga o terminal a fingir de `cyberjogo/practice.py`: responde a `ls`, `cat`, `cd` e `pwd`, mostra os erros do Linux com uma dica, e um engano não conta. Ao quarto, a dica diz o comando.
- Uma área `em_breve` também pode ter `capitulos`: a ficha mostra o que já conta para ela.
- Nos pedidos, um nível comum leva o nome da pasta: `base:m02-n011`.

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
