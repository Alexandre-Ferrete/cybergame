# O plano dos capítulos

Meta: cerca de 90% do que se consegue ensinar de cada roadmap dentro do jogo. O que exige uma conta paga, uma licença ou um produto fechado fica em `roadmap.toml` como "ainda não está no jogo", a não ser que a ideia principal se ensine sem ele.

Um capítulo que mais do que uma área peça vai para `conteudo/base/` (a biblioteca de capítulos). Os que são só de uma área ficam na pasta dela, com as personagens dela.

| Mundo | Capítulo | Áreas | Estado |
| --- | --- | --- | --- |
| 1 | Linux e terminal | cyber, devops, backend | feito |
| 2 | Redes | cyber, devops, backend, frontend | feito |
| 3 | Servidores web e correio | devops, backend | feito |
| 4 | Infraestrutura como código e Kubernetes | devops | feito |
| 5 | Observar e recuperar | cyber, devops, backend | feito |
| 6 | Cloud e virtualização | cyber, devops, backend | feito |
| 7 | Defesa e resposta | cyber | feito |
| 8 | Normas, equipas e rumo | cyber | feito |
| 9 | Plataformas e entrega | devops | feito |
| 10 | Do zero | todas | feito |
| backend 2 | Python | backend | feito |
| backend 1 | APIs | backend | feito |
| backend 3 | Bases de dados | backend | feito |
| backend 4 | Redis e outras bases | backend | feito |
| — | Arquitetura e carga | backend | por fazer |
| — | Contentores e entrega contínua | devops | os contentores, o CI e o CD estão no capítulo próprio de DevOps; para backend ainda não há |
| — | Criptografia e autenticação; ataques | cyber | por decidir: o assistente que escreve o jogo não os escreveu |

## Como se fecha um capítulo

1. As soluções de referência resolvem todas as máquinas, e há respostas alternativas certas e erradas experimentadas.
2. A suite completa passa.
3. Um avaliador independente joga sem ver as soluções e dá um veredicto. O que ele apontar é corrigido, ou fica escrito aqui porque não foi.
4. Só depois se junta ao `main`.
