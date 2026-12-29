# O mapa do roadmap

`conteudo/<área>/roadmap.toml` lista os tópicos do roadmap.sh dessa área e os temas do jogo (os `topics` das etiquetas, ver [ficha.md](ficha.md)) que os ensinam.

```toml
[[seccoes]]
nome = "Sistemas operativos"
[seccoes.topicos]
"Permissões" = ["base:permissões", "base:sudo"]   # temas da área Base
"DNS" = ["DNS"]                                    # tema da própria área
"Windows" = []                                     # ainda não está no jogo
```

| Estado | Quando |
| --- | --- |
| praticado | aprendido, e pelo menos um dos exercícios certos foi feito a sério: máquina, código ou comando escrito |
| aprendido | acertaste à primeira em todos os temas do tópico, em dois exercícios ou mais |
| falado | o mesmo, mas numa só pergunta: já ouviste falar, e não conta para a percentagem |
| por ver | o jogo ensina, mas falta-te algum tema |
| ainda não está no jogo | a lista está vazia |

As missões ("fiz, confirmo") não contam: o jogo não as consegue ver.

## O que o mapa não diz

- "Aprendido" quer dizer que o jogo cobriu a ideia principal do tópico e tu acertaste. Não é o mesmo que dominar o tópico, nem que ler tudo o que o roadmap.sh recomenda.
- Os tópicos vieram do repositório público do roadmap.sh (4 de dezembro de 2026) e foram ligados aos temas à mão. De fora ficaram certificações, plataformas de treino e repetidos. Em DevOps, ferramentas alternativas (por exemplo Terraform ou Pulumi) contam como um tópico.
- A secção "System design" de Back end vem de outro mapa do roadmap.sh, e só traz as ideias principais dele: não os padrões todos.
- Acrescentar um tema a um tópico só porque o nome é parecido estraga o mapa: o exercício tem de ensinar o essencial desse tópico.

`--validar` recusa temas que não existem e diz quantos tópicos o jogo já ensina.
