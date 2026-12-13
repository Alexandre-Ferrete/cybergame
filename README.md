# Cyberjogo

Jogo local, em Python, para aprender cibersegurança por níveis, seguindo o roadmap de Cyber Security do roadmap.sh. Um só jogador, sem ligação à internet.

Estado: fase 1 (motor mínimo). Há 2 níveis jogáveis do Mundo 1.

## Instalar

Precisa de Python 3.11 ou mais recente.

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

No Windows (PowerShell), o segundo comando é `.venv\Scripts\pip install -r requirements.txt`.

## Jogar

```bash
.venv/bin/python -m cyberjogo
```

- No mapa: setas para escolher o nível, Enter para entrar, `q` para sair.
- Na lição: Enter para avançar, Esc para sair sem guardar a tentativa.
- Um nível passa com 70% de respostas certas à primeira; com 90% ganhas a segunda estrela.
- Um exercício falhado volta a aparecer no fim da lição.

O progresso fica em `~/.cyberjogo/progresso.json`. Para usar outro ficheiro: `--estado caminho.json`.

## Testes

```bash
.venv/bin/python -m unittest
```

## Conteúdo

Cada nível é um ficheiro TOML em `conteudo/`. Acrescentar um nível não obriga a mexer no código. Para validar o conteúdo sem abrir o jogo:

```bash
.venv/bin/python -m cyberjogo --validar
```

Tipos de exercício: `choice` (escolha múltipla), `truefalse`, `short` (resposta escrita) e `order` (ordenar). Os ficheiros em `conteudo/mundo-01/` servem de exemplo.

## Estrutura

```text
cyberjogo/
├── cli.py        # argumentos e arranque
├── model.py      # nível, cartão, exercício
├── content.py    # carrega e valida os TOML
├── grading.py    # correção e estrelas (funções puras)
├── progress.py   # desbloqueio, XP, guardar e ler
└── ui/app.py     # interface em Textual
conteudo/         # um TOML por nível
tests/
```

## Por fazer

- Snippets de Python corrigidos por testes, missões e bosses (fase 2).
- Entrega de bosses de mundo ao tutor, revisão espaçada e estatísticas (fase 3).
- Patentes, loot e ritmo semanal (fase 4).
- Guardar o progresso a meio de uma lição.
