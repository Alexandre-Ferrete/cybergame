# Revisão espaçada

O que se aprende hoje esquece-se em semanas, se não voltar a ser pedido. Cada lição passada volta em perguntas curtas, cada vez mais espaçadas. É a única via para a terceira estrela.

## Datas

- A unidade é a lição. Os bosses e os capítulos saltados não entram.
- A primeira revisão vence 3 dias depois de passar a lição. Acertar leva ao passo seguinte: 3, 10 e 30 dias; daí em diante, de 30 em 30.
- Errar volta aos 3 dias. Errar com "tenho a certeza" traz a pergunta no dia seguinte; depois de acertar, recomeça nos 3 dias.
- O intervalo conta a partir do dia em que se responde, mesmo com atraso. Uma resposta antes da data não conta.

## Sessão

- Até 5 lições vencidas, com uma pergunta de cada uma. Primeiro as erradas com certeza e as que já podem dar a terceira estrela (não as que só esperam pela máquina); depois uma de cada capítulo, à vez. Em cada parte, as mais atrasadas primeiro.
- As perguntas vêm dos exercícios da lição (menos código, missões e máquinas), dos relatórios da [revisão de turno](revisao-turno.md), das perguntas `[[review]]` e, nos capítulos comuns, do palpite de abertura. Uma pergunta só se repete quando já saíram todas as da lição.
- O jogador responde, diz se tem a certeza, e só então vê a resposta, o porquê e o manual.
- Cada resposta é gravada logo. Sair a meio não castiga: o que falta continua vencido.
- Uma sessão concluída conta uma vez por semana para o objetivo semanal. Se tiver uma lição comum, conta em todas as áreas que a têm.
- Um capítulo comum tem um só progresso: revisto numa área, está revisto nas outras.

## Terceira estrela

- Ganha-se ao acertar numa revisão com 10 dias ou mais de intervalo. Dá 10 XP, uma só vez.
- Numa lição com máquinas falta ainda arranjar uma delas, escolhida à sorte, nova e sem pistas. É oferecida no fim da sessão e fica no hub até ser feita. Sem Docker, espera.
- Nada do que se ganhou é retirado. Quem tem uma estrela e ganha a da revisão fica com duas, e a segunda continua por ganhar na lição.

## No progresso

Duas chaves opcionais, sem nova versão do formato. Um estado antigo continua válido, e um valor estragado conta como uma lição nunca revista. Uma data impossível, por o relógio ter recuado, vence no próprio dia.

```json
"reviews": {"m01-n001": {"interval": 10, "due": "2026-05-17", "seen": ["ex3", "guess"], "machine": true}}
"levels": {"m01-n001": {"review_star": true}}
```

`machine` diz que a pergunta já foi acertada e falta a máquina.

## Escrever conteúdo

`best`, na tabela `[guess]`, é a posição da melhor opção, a contar de 0. Só com ela o palpite serve de pergunta. É obrigatória nas lições que só têm máquinas, código ou missões; `--validar` confirma. A opção tem de ser claramente a melhor, e a pergunta tem de se perceber sem o resto da lição.

`[[review]]` (`prompt`, `options` com 3 ou mais, `answer` a contar de 0 e `explanation`) junta perguntas que só saem na revisão: não contam para o nível nem para a ficha. Uma lição deve ter pelo menos 3 perguntas ao todo, ou repetem-se depressa.

As regras estão em `cyberjogo/spaced.py`, a sessão em `cyberjogo/web/spaced_desk.py` e as falas em `[espacada.*]`, no `narrativa.toml` de cada área.
