# Revisão de turno

Modo da interface web que põe à prova o que já foi aprendido, com uma tarefa diferente: verificar o trabalho de outra pessoa.

## Regras

- Um relatório tem evidência, 3 ou 4 linhas e no máximo **uma** linha errada. Alguns estão certos.
- O jogador aprova ou aponta a linha errada, e diz se tem a certeza.
- Pontos: certo com certeza +2, certo na dúvida +1, errado na dúvida 0, errado com certeza −2. Dizer que se tem a certeza só compensa acima de 2/3 de probabilidade de acertar.
- Uma ronda tem 5 relatórios de níveis já passados: primeiro os que nunca saíram, depois os falhados, depois os acertados.
- O manual só abre depois da decisão, para obrigar a recordar.
- Não dá XP nem altera o progresso. O registo local guarda as decisões, sem texto.

## Escrever relatórios

Ficheiros em `conteudo/<área>/revisoes/*.toml`; `--validar` confirma o formato. O erro tem de ser:

- **plausível:** algo que alguém nesse nível podia mesmo pensar;
- **inequívoco:** só uma linha está errada, e as outras resistem a uma leitura picuinhas;
- **decidível** com a evidência mostrada e o que esse nível, ou um anterior, ensina.

As linhas erradas distribuem-se pelas posições, e cerca de um terço dos relatórios está certo, para nenhuma resposta fixa resultar.

## Por decidir, se o protótipo agradar

- Passar a ser a revisão espaçada dos requisitos (7 dias ou mais), que dá a terceira estrela. Exige guardar datas no progresso, ou seja, uma nova versão do formato.
- Até lá, o histórico dura só enquanto o servidor estiver ligado: ao reiniciar, os relatórios podem repetir-se.
- Escrever relatórios para os níveis 6 a 14.
