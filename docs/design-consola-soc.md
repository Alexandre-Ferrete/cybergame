# Direção de design: consola de SOC (experiência)

Estado: experiência aprovada pelo jogador em 3 níveis (1, 2 e boss 5). O nível 3 fica no formato antigo para comparação. Nada disto se aplica aos outros níveis até o jogador decidir.

## Porquê
Primeira sessão real do jogador: "não sinto que o jogo me prenda; é apenas texto corrido; precisa de imagem e de arte; podia associar-se a um estilo de jogo".
Medições (dois estudos independentes sobre o Mundo 1):
- cerca de 330 palavras (quase 2 minutos) de leitura passiva antes da primeira decisão em cada lição; no nível 1, 61% dos ecrãs são "Enter para continuar";
- 1 a 2 decisões por minuto; 69% dos exercícios são escolha múltipla ou verdadeiro/falso;
- nenhum diagrama; cartões em texto simples, sem realce;
- feedback inerte: sem barra de progresso nem pontuação visível durante a lição;
- o boss de zona é uma lição mais longa, sem estado visível;
- sem ficção: títulos de programa de estudos.

## Decisões
1. Ficar no terminal (Textual). Género: simulação de hacking na linha de Uplink/Hacknet, do lado de quem defende. O ecrã do jogo é a consola de um analista de SOC.
2. Ficção fina, na segunda pessoa: és o estagiário novo de uma pequena empresa de segurança; cada mundo é a rede de um cliente; cada lição é um pedido (ticket) com um gancho de 20 a 30 palavras; cada boss de zona é um incidente/auditoria. Uma ou duas frases por passo, sem cenas, sem diálogos. Reverte a decisão "sem narrativa por agora".
3. Caso primeiro: o nível abre com a situação e um palpite que não conta para a nota. A teoria chega em pedaços de 45 palavras ou menos, logo a seguir à decisão que explicam. Nunca mais de 45 palavras sem uma ação. Primeira decisão em menos de 15 segundos. Os cartões antigos passam a referência, acessível por uma tecla.
4. Feedback imediato: teclas 1 a 4 respondem com um toque; a opção escolhida fica no ecrã e acende (certo/errado), a correta é realçada; barra de progresso da lição; XP e sequência de acertos à primeira visíveis; animações de 300 ms ou menos, proporcionais e que nunca atrasam a explicação.
5. Arte: paleta fixa de 4 ou 5 cores com significado (seguro/feito, atual, ameaça, moldura); painéis com moldura e título; diagramas esquemáticos gerados por código a partir de uma descrição no TOML (nunca desenhados à mão: na maquete as molduras à mão desalinharam); evidência em monoespaçado (registos, saídas de comandos); um emblema em blocos por boss. Arte decorativa só na casca (mapa, cabeçalho do boss, transições); dentro de um passo de teoria, cada imagem tem de explicar o conceito.
6. Mapa: caminho de nós por zona, nó de boss distinto, painel do pedido atual com gancho e duração estimada.
7. Boss como confronto, com as mesmas regras (70% à primeira, sem temporizador): barra de achados que enche, intruso que avança a cada erro (o limite de erros é visível), exercício de código como golpe final com as verificações a correr à vista, flag revelada no fim.
8. Mais fazer: tipo de exercício novo "shell" (terminal simulado com comandos e saídas guionados, validado por padrões) e uma missão curta no terminal real logo no nível 1. Objetivo a prazo: escolha + verdadeiro/falso em 40% ou menos.
9. Gancho de saída: resultado em poucas linhas, uma linha a anunciar o pedido seguinte, Enter abre o nível seguinte.
10. Sem recompensas aleatórias, vidas, sequências diárias com perda, temporizadores, notificações ou classificações (mantém-se REC-04).

## A experiência
- Refazer os níveis 1 e 2 e o boss do nível 5 no formato novo, com o mesmo conteúdo factual. O nível 3 e os restantes continuam a funcionar no formato antigo.
- Ecrã de teste de caracteres (blocos, meios-blocos, molduras, cores) acessível pela linha de comandos, para o jogador confirmar o que o Windows Terminal dele mostra.
- Registo de eventos só de acrescentar, local: instante de cada ecrã e de cada decisão, para medir segundos até à primeira decisão, decisões por minuto e se o jogador continua para o nível seguinte.
- Três perguntas de uma tecla (1 a 5) no fim de cada nível: "queria continuar?", "esforço?", "aprendi algo?".
- Critério: se o jogador preferir claramente os níveis novos, o Mundo 2 é escrito neste formato; se não, plano B é uma interface web local.

## Exemplo: nível 1 passo a passo
1. Gancho sem nota: "PEDIDO #001. A polícia apreendeu o portátil de um suspeito. Está ligado e desbloqueado. O agente pergunta: desligo-o para o levar?" Consequência numa linha, depois 35 palavras sobre RAM (volátil) e disco (persistente), com um diagrama de duas caixas.
2. Escolha com nota: que componente perde o conteúdo.
3. Escolha: portátil roubado desligado; o que protege os ficheiros (cifra do disco).
4. Ordenar, a frio: passos do arranque; o feedback desenha a cadeia; 30 palavras sobre o firmware.
5. Verdadeiro/falso sobre firmware.
6. Missão no terminal real: `ip link` (ou `ipconfig /all`), colar uma linha com um endereço MAC; 40 palavras sobre spoofing.
7. Escolha: MAC desconhecido no registo do router, é ataque?
8. Reviravolta: a pen USB no parque de estacionamento.
9. Resultado em quatro linhas e anúncio do pedido seguinte.

## Não verificado
Como os caracteres e as cores aparecem no Windows Terminal do jogador; animação do Textual sob WSL2; todos os tempos são estimativas a partir de contagens de palavras.
