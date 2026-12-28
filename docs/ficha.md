# A ficha do personagem

A página inicial (`--web`, Iniciar) mostra um cartão por área com quatro atributos.

## Atributos

| Atributo | Como se calcula |
| --- | --- |
| Percurso | níveis concluídos / níveis dos capítulos da área, comuns incluídos. Um capítulo saltado não conta por fazer |
| Conhecimento | temas em que acertaste à primeira / temas com pergunta. Fica consolidado quando voltas a acertar 7 ou mais dias depois |
| Ferramentas | ferramentas que já leste, escreveste ou usaste; fica o modo mais forte |
| Raciocínio | respostas certas à primeira / respondidas, por tipo: recordar, compreender, aplicar, analisar |

Regras:

- Não há um número único por área, nem comparação entre áreas: os exercícios não medem o mesmo.
- Com menos de 5 respostas, Conhecimento e Raciocínio não têm barra.
- Nada baixa com o tempo nem por repetires um nível.
- Uma missão aceita o resultado que colares: não conta para Conhecimento nem Raciocínio, e nas Ferramentas aparece como "dito por ti".
- Só conta a primeira resposta a um exercício em cada tentativa. Depois de um erro o jogo mostra a solução.
- O registo começa com esta versão: o que jogaste antes conta no Percurso, e os outros atributos enchem quando jogares ou repetires níveis.

## Personalizar

No cartão do personagem, "Personalizar" muda o cabelo, a cor, a cara e o tamanho. É só visual e guarda-se logo. As opções estão em `cyberjogo/web/look.py`, os nomes em `menu.js` e o desenho em `menu.html` (`data-only="parte:opção"`). Fica em `personagem`, no progresso dos capítulos comuns, porque o personagem é o mesmo em todas as áreas.

## Onde fica guardado

`exercicios.json`, ao lado do ficheiro de progresso. Por exercício: se acertaste à primeira, quantas pistas pediste e as datas. Não guarda respostas. O ficheiro de progresso não mudou.

## Etiquetas

`conteudo/<área>/etiquetas/*.toml` tem, por nível e pela ordem dos exercícios: `id`, `type`, `skill`, `topics` e `tools` (`nome:modo`, com modo `ler`, `escrever` ou `usar`). O `id` é o nome do resultado guardado: ao mudar um exercício de lugar, a etiqueta vai com ele; ao trocá-lo por outro, o novo leva um `id` novo. `topics` só fica vazio quando a pergunta é sobre o próprio jogo. `--validar` confirma que as etiquetas batem certo com os exercícios.

A classificação é um juízo, não uma medição. Foi feita uma vez, exercício a exercício, e pode ter erros em casos de fronteira.
