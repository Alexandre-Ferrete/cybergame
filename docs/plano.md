# O plano dos capítulos

Meta: cerca de 90% do que se consegue ensinar de cada roadmap dentro do jogo. O que exige uma conta paga, uma licença ou um produto fechado fica em `roadmap.toml` como "ainda não está no jogo", a não ser que a ideia principal se ensine sem ele.

Todos os capítulos novos vão para `conteudo/base/` (a biblioteca de capítulos), mesmo os que só uma área pede: as máquinas obrigam ao browser, e assim outra área pode vir a pedi-los.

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
| — | Contentores e entrega contínua | devops | os contentores, o CI e o CD estão no capítulo próprio de DevOps; para backend ainda não há |
| — | Criptografia e autenticação; ataques | cyber | por decidir: o assistente que escreve o jogo não os escreveu |

## Como se fecha um capítulo

1. As soluções de referência resolvem todas as máquinas, e há respostas alternativas certas e erradas experimentadas.
2. A suite completa passa.
3. Um avaliador independente joga sem ver as soluções e dá um veredicto. O que ele apontar é corrigido, ou fica escrito aqui porque não foi.
4. Só depois se junta ao `main`.
