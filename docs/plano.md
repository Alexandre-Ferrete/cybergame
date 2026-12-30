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
| backend 5 | Git e entrega | backend | feito |
| backend 6 | Arquitetura e carga | backend | feito |
| backend 7 | Tempo real e IA no back end | backend | feito |
| backend 8 | System design | backend | feito |
| frontend 3 | Primeira página: a passagem do zero para o HTML | frontend | feito |
| frontend 4 | Primeira cor: a passagem do zero para o CSS | frontend | feito |
| frontend 5 | Primeiro clique: a passagem do zero para o JavaScript | frontend | feito |
| base 11 | Primeiro terminal: a passagem para o Linux | cyber, devops, backend | feito |
| base 12 | Primeira rede: a passagem para as Redes | cyber, devops, backend | feito |
| base 13 | Primeiro programa: a passagem para o Python | cyber, devops, backend | feito |
| base 14 | Ficheiros que mandam: configuração, YAML, JSON e jq | cyber, devops, backend | feito |
| base 15 | Do container ao pod: a passagem para o Kubernetes | devops | feito |
| base 16 | Mudar um programa que já existe: ler o erro, condições, ciclos, JSON, try e código de saída | cyber, devops | feito |
| frontend 1 | HTML | frontend | feito |
| frontend 2 | CSS | frontend | feito |
| frontend 6 | JavaScript: a linguagem, a página, formulários, fetch | frontend | feito |
| frontend 7 | TypeScript: tipos, objetos, uniões, valores que podem faltar | frontend | feito |
| — | ferramentas e testes; frameworks; desempenho e segurança da página | frontend | por fazer |
| — | Contentores e entrega contínua | devops | os contentores, o CI e o CD estão no capítulo próprio de DevOps; para backend, o CI e os contentores são explicados em «Git e entrega», sem Docker a correr |
| — | Criptografia e autenticação; ataques | cyber, backend | por decidir: o assistente que escreve o jogo não os escreveu |

## Como se fecha um capítulo

1. As soluções de referência resolvem todas as máquinas, e há respostas alternativas certas e erradas experimentadas.
2. A suite completa passa.
3. Um avaliador independente joga sem ver as soluções e dá um veredicto. O que ele apontar é corrigido, ou fica escrito aqui porque não foi.
4. Só depois se junta ao `main`.
