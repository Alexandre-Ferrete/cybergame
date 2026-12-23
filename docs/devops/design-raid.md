# Simulacro "Sexta-feira, 17h"

Revela a estrutura do simulacro. Joga primeiro.

## Ideia

- O jogador não responde a perguntas: age sobre um sistema e vive com as consequências.
- São 6 turnos com 2 pontos de ação. Uma vista de olhos custa 1; investigar a fundo ou corrigir custa 2.
- Antes de começar escolhe 2 de 6 ferramentas. Elas abrem investigações e correções.
- No fim de cada turno a falha avança um passo, se nada a travar. Não há sorte.
- Há 4 causas em 2 famílias. Dentro de uma família, os sintomas e os alertas são iguais.
- Os desfechos são "resolvido", "resolvido com perdas" e "serviço em baixo".

## Regras verificadas por `--validar`

As regras EQ1 a EQ8 vêm do motor e perguntam se existem planos que ganham. As EQ9 a EQ13 (`cyberjogo/raid_balance.py`) perguntam o que o jogador consegue saber:

| Regra | Exige |
| --- | --- |
| EQ9 | Nenhuma sequência fixa evita "serviço em baixo" contra todas as causas, nem contra as da mesma família |
| EQ10 | Nenhuma correção resulta sem uma investigação que mostre a causa |
| EQ11 | Quem lê as evidências resolve cada família com pelo menos 2 drafts, mas não com todos |
| EQ12 | Cada ferramenta muda o melhor desfecho de alguma causa |
| EQ13 | Nenhuma evidência tem uma hora posterior ao início, 17:00 |

## Resultado da pesquisa exaustiva

Foram percorridos os 15 drafts e todas as sequências de ações possíveis:

- EQ1 a EQ13: sem problemas.
- Sequências fixas que evitam "serviço em baixo" contra 2 ou mais causas: 0, em todos os drafts.
- Quem lê as evidências resolve "O site cada vez mais lento" em 4 dos 15 drafts e "Erros que vão e vêm" noutros 4. Nenhum draft cobre as 4 causas.
- Conhecendo a causa, 9 dos 15 drafts chegam a "resolvido" e os outros 6 a "resolvido com perdas".
- Uma vitória limpa exige pelo menos 4 turnos.

A pesquisa trata cada evidência como distinguível pelo texto. Não mede se uma pessoa a interpreta bem.

`tests/test_raid_world.py` repete estas verificações e confirma que as regras apanham cenários estragados de propósito.

## Cuidados ao editar

- Um passo com `device` marca o componente como suspeito no alerta. Se só uma causa o fizer, denuncia-a.
- Nas causas da mesma família, os alertas têm de ser iguais.
- Evidências vistas depois de uma correção têm de continuar coerentes com as anteriores.
