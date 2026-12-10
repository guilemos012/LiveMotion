# LiveMotion · prova de conceito

## Objetivo

Ajudar a equipe de transmissão a decidir o que vale mostrar depois de uma finalização. Para cada lance selecionado, gerar um card com a jogada observada, uma posição alternativa de chute e a variação estimada na qualidade da chance.

A entrega para a LiveMode é um PDF de até 12 slides. O motor roda localmente em Python e gera imagens estáticas e dados auditáveis. Frontend, backend web, deploy, vídeo e reconstrução 3D ficam fora do escopo.

## Dados verificados

A final Argentina × França da Copa do Mundo de 2022 (`match_id=3869685`) tem 38 eventos de finalização. O filtro `type.name=Shot`, `shot.type.name=Open Play` e `period <= 4` retorna 27 lances, todos com `shot.freeze_frame`. Os três gols desse recorte são de Di María (35′), Mbappé (80′) e Messi (107′), conforme o campo `minute`. O JSON contém origem do chute, desfecho, xG oficial e posições registradas no instante do chute. O freeze frame é um recorte posicional. A PoC prescinde de dados 360 e de trajetórias.

- [JSON da final na revisão fixada](https://raw.githubusercontent.com/hudl/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events/3869685.json). SHA-256 `a0b0036d50c10a4c8879d1ee9f24a7502ec2cfb264a61951c8d500dfc897ec35`.
- [Especificação de eventos e freeze frames](https://raw.githubusercontent.com/statsbomb/open-data/master/doc/StatsBomb%20Open%20Data%20Specification%20v1.1.pdf#page=30).
- [StatsBomb Open Data e instruções de atribuição](https://github.com/hudl/open-data#terms--conditions). Creditar StatsBomb e incluir o logo do Media Pack no PDF.

## Escolha do modelo

| Opção | Uso na PoC |
| --- | --- |
| Coeficientes publicados pelo Soccermatics | Modelo escolhido para pontuar a posição observada e as alternativas. Reuso direto, sem treinamento. O ajuste usa finalizações Wyscout da Premier League 2017/18. A calibração para esta final está fora do escopo. [Modelo publicado](https://soccermatics.readthedocs.io/en/latest/gallery/lesson2/plot_xGModelFit.html) |
| `shot.statsbomb_xg` | Referência do lance real. O dado aberto fornece a estimativa do evento observado. [Especificação StatsBomb](https://raw.githubusercontent.com/statsbomb/open-data/master/doc/StatsBomb%20Open%20Data%20Specification%20v1.1.pdf#page=30) |
| Modelo contextual do Soccermatics | Alternativa futura para avaliar hipóteses sobre goleiro e defensores. O tutorial exige mais atributos, pré-processamento e treino de uma rede neural. [Modelo com posições](https://soccermatics.readthedocs.io/en/latest/gallery/lesson7/plot_xG_tracking.html) |

Converta o campo StatsBomb 120 × 80 para 105 × 68 m. Para origem métrica `(x, y)`, use `X = 105 - x`, `C = abs(y - 34)`, distância `D = hypot(X, C)` e ângulo em radianos `A = atan2(7.32*X, X² + C² - 3.66²)`. Aplique a sigmoide ao logit publicado com coeficientes arredondados `0.5103 + 0.6338*A - 0.2798*D + 0.1243*X - 0.0300*C + 0.0014*X² + 0.0041*C² - 0.1251*A*X`. Use a mesma transformação e função no observado e nas hipóteses.

## Comportamento

1. Para cada chute elegível, gerar até três posições alternativas em metros, uma por vez. Avançar 3 m em direção à linha de gol ou deslocar 3 m para cada lado. Descartar posições fora do campo ou sobre a linha de gol. Manter o freeze frame como contexto visual do instante observado.
2. Calcular `delta_pp = 100 * (xG_alternativo - xG_observado)` com o modelo geométrico. Preservar o sinal. Uma posição mais favorável indica uma chance maior segundo o modelo, sob hipótese de chute daquela posição. A disponibilidade da bola, o movimento dos jogadores e a viabilidade da execução ficam indeterminados.
3. Para cada lance com alternativas válidas, escolher a maior variação absoluta em xG. Desempatar pela ordem avanço, lateral esquerda, lateral direita, na perspectiva do ataque. Selecionar até dois lances pelo mesmo critério, com desempate pelo índice do evento. Identificar a regra como uma heurística editorial e exibir a natureza e o sinal da mudança.
4. Gerar um mapa dos chutes e até dois cards em PNG com Matplotlib e mplsoccer. Incluir jogador, minuto, desfecho, posição real e alternativa, delta estimado e uma frase curta gerada por regra. Identificar xG oficial e xG geométrico quando aparecerem juntos. Exportar todos os cenários válidos e a seleção para auditoria.

## Critérios de aceite

- Um comando local lê a revisão fixada ou o JSON local com hash conferido. Entrada inválida termina com erro legível.
- A auditoria registra 27 chutes observados, rejeições de cenário, probabilidades finitas entre 0 e 1 e até dois cards de eventos distintos. Um deslocamento zero reproduz o xG original do modelo.
- Duas execuções a partir dos mesmos insumos geram o mesmo CSV, ranking e frases. O manifesto identifica partida, revisão, hash, modelo e parâmetros usados.
- O PDF contém os gráficos gerados, explica o valor editorial e as limitações em até 12 slides, com fonte dos dados, logo e crédito do modelo.
