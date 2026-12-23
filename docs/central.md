# O menu central

`python -m central` abre o menu (Iniciar e Sair), o personagem com os atributos de cada área e o livro. Os jogos continuam a ser programas separados, cada um com o seu progresso: o menu pede a cada um a sua ficha (`--ficha`, ver [ficha.md](ficha.md)) e arranca-o quando o abres.

| Porta | Programa |
| --- | --- |
| 8764 | menu |
| 8765 | Cyberjogo |
| 8766 | Devopsjogo |

- **Sair** fecha o menu e os jogos abertos a partir dele. Um jogo que já estivesse aberto noutro terminal é aproveitado e fica aberto. O browser não deixa uma página fechar o próprio separador.
- **Pastas**: o Devopsjogo é procurado ao lado deste repositório e em `~/devopsjogo`. Noutro sítio: `--pasta devops=CAMINHO`.
- **Python**: os jogos correm com o mesmo Python do menu. As dependências são as mesmas.
- **Segurança**: as mesmas defesas do jogo (só `127.0.0.1`, Host, Origin e token). Abrir e fechar jogos são pedidos que só a página do menu consegue fazer.

## Acrescentar uma área

1. O jogo novo tem de aceitar `--ficha`, `--web PORTA` e `--central PORTA`, e a página dele tem de ter `<meta name="PACOTE-token">`.
2. Em `central/areas.toml`, dá à área `package`, `folders` e uma `port` livre. Sem `package`, aparece como "Em breve".
3. O equipamento do personagem é um grupo `data-gear="ID"` em `central/templates/index.html`. Sem ele, a área funciona na mesma.
