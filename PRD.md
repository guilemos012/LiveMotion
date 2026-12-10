# LiveMotion · prova de conceito

## Objetivo

Ajudar a equipe de transmissão a decidir o que vale mostrar depois de uma finalização. Para cada lance selecionado, gerar um card com a jogada observada, uma posição alternativa para um defensor ou para o goleiro e a variação estimada na qualidade da chance.

A entrega para a LiveMode é um PDF de até 12 slides. O motor roda localmente em Python e gera imagens estáticas e dados auditáveis. Frontend, backend web, deploy, vídeo e reconstrução 3D ficam fora do escopo.

## Dados verificados

A final Argentina × França da Copa do Mundo de 2022 (`match_id=3869685`) tem 38 eventos de finalização. O filtro `type.name=Shot`, `shot.type.name=Open Play` e `period <= 4` retorna 27 lances, todos com `shot.freeze_frame`, um goleiro adversário e pelo menos um defensor de linha. Os três gols desse recorte são de Di María (35′), Mbappé (80′) e Messi (107′), conforme o campo `minute`. O JSON contém origem do chute, desfecho, xG oficial e posições registradas no instante do chute. O freeze frame é um recorte posicional. A PoC prescinde de dados 360 e de trajetórias.

- [JSON da final na revisão fixada](https://raw.githubusercontent.com/hudl/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/events/3869685.json). SHA-256 `a0b0036d50c10a4c8879d1ee9f24a7502ec2cfb264a61951c8d500dfc897ec35`.
- [Especificação de eventos e freeze frames](https://raw.githubusercontent.com/statsbomb/open-data/master/doc/StatsBomb%20Open%20Data%20Specification%20v1.1.pdf#page=30).
- [StatsBomb Open Data e instruções de atribuição](https://github.com/hudl/open-data#terms--conditions). Creditar StatsBomb e incluir o logo do Media Pack no PDF.

## Decisão técnica

Usar uma **regressão logística contextual própria**, treinada em jogos históricos do StatsBomb, como modelo principal da PoC. Ela usa somente informações disponíveis até o contato com a bola e permite pontuar o mesmo chute com um defensor ou o goleiro em outra posição. Usar o xG oficial do StatsBomb como referência externa do evento real. Manter o Soccermatics geométrico como referência conceitual para a geometria do chute, pois seu escore é invariante a alterações defensivas.

### Auditoria dos candidatos

| Candidato | Licença e pesos | Dependências e entradas | Compatibilidade e decisão |
| --- | --- | --- | --- |
| Spatial xG Model | Sem licença explícita na revisão auditada. Publica `xg_spatial_model_male.pkl`. Inspeção estática com `pickletools` confirmou um `XGBClassifier`. SHA-256 `6152844638a0a19247d78bb4a3ba60273ffaf488c0addd9867300713ecc0b2ce`. | Python 3.10+ segundo o README, com pins de pandas, NumPy, scikit-learn, XGBoost, joblib e Shapely. Compatibilidade dos pins e do pickle com o ambiente local ficou sem teste. Inclui geometria, ocupação do cone, ângulo livre, distâncias do goleiro, pressão, metadados do chute e do passe anterior. | O extrator usa StatsBomb 360, com `actor` e `keeper`. Adaptar o freeze frame do chute exigiria mapear esses campos e preservar a cobertura observada. O classificador pode reagir às posições, mas a coluna `tiro_deviato` usa `shot_deflected`, um evento posterior ao contato. Excluído do teste. [Revisão auditada](https://github.com/andreamurari/Spatial-xg-Model/tree/fd773aa68ff9cf689f6d76305d1b330e4859917f) |
| XG-Insight | Código MIT, com preservação do aviso de copyright e da licença nas cópias pertinentes. Publica coeficientes padronizados do baseline em CSV, sem o intercepto e o scaler ajustado. Os pesos XGBoost e os artefatos completos da logística são gerados localmente. | Baseline com NumPy, pandas e scikit-learn. A rota XGBoost e o pipeline completo acrescentam outras dependências, incluindo StatsBombPy, Parquet e Streamlit. O extrator usa geometria, técnica, parte do corpo, pressão, contexto do passe e quatro atributos do freeze frame. Compatibilidade integral do ambiente upstream ficou sem teste. | Lê o freeze frame embutido via `location`, `teammate` e `position.name`. Defensores no triângulo, distância do goleiro ao centro do gol, um contra um e goleiro fora da linha são recalculáveis. A lista de entradas revisada usa contexto anterior ou do chute e deixa `is_goal` como alvo. A pressão observada exigiria uma hipótese própria ao mover jogadores. É uma referência licenciada para treino, sem artefato completo para inferência imediata. [Revisão e licença](https://github.com/iSoham007/XG-Insight/tree/5727be85ff0afe263b4e532a06136ee2f7c98169) |
| SoccerBoard | Sem licença explícita na revisão auditada. Publica `baseline.ubj` e metadados JSON, além de `baseline.joblib`. | Python 3.11+ declarado, portanto aceita 3.12. A inferência nativa usa NumPy, Pydantic para o estado e `xgboost-cpu`, sem a aplicação web. O booster ficou sem execução local. Nove entradas, todas posicionais: distância e ângulo do chute, desvio do centro, contagem de defensores, defensores no cone, defensor mais próximo, presença do goleiro e suas distâncias ao gol e ao chute. | O código de treino lê o freeze frame embutido diretamente, apesar do README chamar o conjunto de 360. Desfecho e xG oficial ficam no dataset de avaliação, fora das nove entradas. Cada deslocamento pode ser pontuado reconstruindo o estado e os atributos. É o candidato externo tecnicamente mais simples. O reuso no projeto depende de autorização e de checar sobreposição com a final, pois o treino inclui a Copa de 2022. [Revisão auditada](https://github.com/arnavmahadev/SoccerBoard/tree/c30b3900f4aa446b7798f6ac9acff7bf40369ed4) |

Nenhum pickle ou joblib de terceiros foi desserializado. A inspeção estática confirma conteúdo parcial e integridade da cópia, sem estabelecer confiança para execução. A regressão própria usa as dependências já travadas no LiveMotion e pode ser distribuída como coeficientes JSON.

### Validação mínima

- Dados históricos da [Copa de 2018 na mesma revisão](https://github.com/hudl/open-data/blob/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/matches/43/3.json). Das 64 partidas, 48 forneceram 1.176 chutes de treino (97 gols) e 16 forneceram 379 de teste (32 gols). Ordenar partidas numericamente e manter a ordem dos eventos no JSON. Filtrar bola rolando, período até 4, origem antes da linha de gol, exatamente um goleiro adversário e pelo menos um adversário de linha observado. Usar `GroupShuffleSplit(n_splits=1, test_size=.25, random_state=42)` por `match_id`. Toda a Copa de 2022 ficou fora do ajuste.
- Converter `(x,y)` StatsBomb para `(x*105/120,y*68/80)`. Em ordem, as entradas são distância ao centro do gol (m), ângulo entre as traves (graus), indicador de cabeceio, defensores de linha observados no triângulo bola–traves, menor distância de um defensor de linha à bola (m), profundidade do goleiro `105-x_gk` (m) e distância perpendicular do goleiro à reta bola–centro do gol (m). Usar as traves em `(105,34±3.66)`. No triângulo, exigir posição longitudinal estritamente entre bola e linha de gol e incluir as bordas laterais. O alvo de treino é `shot.outcome.name == "Goal"`. Desfecho, trajetória, desvio e xG oficial ficam fora das entradas.
- Padronizar no treino com `StandardScaler` e ajustar `LogisticRegression(C=1, solver="lbfgs", max_iter=1000)`, com scikit-learn 1.10.0 e NumPy 2.5.5. No teste histórico, Brier 0,0690, log loss 0,2539 e AUROC 0,7497. A regressão comparável com distância, ângulo e cabeceio teve Brier 0,0651, log loss 0,2361 e AUROC 0,8002. A PoC valida sensibilidade a posições. O desempenho histórico inferior e a resposta pequena do goleiro limitam a interpretação dos deltas.

**Lance de Di María, 35′**, evento `ef86f4d9-7acd-4ed0-a5ec-9129079e8fbe`. A bola fica em `(111.8,32.1)` StatsBomb, chute de pé esquerdo. Posições observadas dos adversários: Koundé `(111.7,51.7)`, Upamecano `(107.5,48.1)`, Tchouaméni `(110.4,37.7)`, Varane `(101.6,48.0)`, Hernández `(93.8,59.2)` e Lloris `(114.6,35.1)`. Em cada hipótese, modificar apenas o jogador indicado e recomputar a linha completa de atributos.

| Cenário | Defensor no cone | Defensor mais próximo (m) | Desvio do goleiro da reta (m) | xG contextual | Δ vs. original |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 0 | 4,915 | 0,188 | 36,543% | 0,000 pp |
| Tchouaméni em `(113.8,34.3)`, deslocamento de 4,15 m | 1 | 2,561 | 0,188 | 15,445% | −21,098 pp |
| Lloris em `(114.6,36.2764705882353)`, deslocamento lateral de 1 m | 0 | 4,915 | 0,918 | 36,189% | −0,354 pp |

Distância do chute de 9,827 m, ângulo de 32,270°, indicador de cabeceio 0 e profundidade do goleiro de 4,725 m nos três casos. O xG oficial do evento é **30,341%**, exibido apenas como referência externa. As hipóteses são instantâneas e condicionais. A direção e a magnitude dos deltas refletem o ajuste aos dados históricos e não estabelecem efeito causal ou viabilidade física do movimento.

Parâmetros da sondagem, na ordem de atributos acima. A inferência aplica `sigmoid(intercept + sum(coef * (valor - mean) / scale))`.

```json
{
  "mean": [
    16.39406613768196,
    27.526676940676346,
    0.19727891156462585,
    0.70578231292517,
    2.61642541890677,
    1.5863095238095237,
    0.9162315714461
  ],
  "scale": [
    7.702520129747163,
    18.13324336195773,
    0.3979446476791711,
    0.862187871291095,
    1.617065480756209,
    2.191490933437302,
    1.5126670286203459
  ],
  "coefficients": [
    -0.6546548690178811,
    0.42984065958063405,
    -0.10758543752429714,
    -0.5061015864910294,
    0.38553709310034806,
    0.4577055883492634,
    -0.031685966777205234
  ],
  "intercept": -2.9089369691690417
}
```

## Comportamento previsto

1. Manter a bola e os demais jogadores fixos. Testar passos de 0,5, 1 e 2 m. Mover o defensor de linha mais próximo em direção ao eixo bola–centro do gol, mirando 2 m à frente da bola em x, ou mover o goleiro lateralmente em cada sentido. Rejeitar destinos fora de campo, além do alvo ou a menos de 0,5 m de outro jogador visível ou do chutador. O deslocamento de 4,15 m do experimento é um teste histórico.
2. Recomputar todos os atributos. Calcular `delta_pp = 100 * (xG_alternativo - xG_observado)` com o mesmo modelo contextual.
3. Exigir pelo menos 1 pp de variação absoluta. Por lance, maximizar `abs(delta_pp)/(1 + deslocamento_m)`; desempatar por maior variação absoluta, menor deslocamento e ordem de geração. Selecionar até dois lances distintos pelo escore, com desempate pelo índice do evento.
4. Gerar um mapa e até dois cards em PNG com Matplotlib e mplsoccer. Incluir lance, desfecho, mudança de posição, atributo explicativo e variação estimada. Identificar xG oficial como referência externa quando exibido. Exportar cenários e seleção para auditoria.

## Critérios de aceite

- Um comando local lê dados fixados ou cache com hashes conferidos. Entrada inválida termina com erro legível.
- A auditoria registra 27 chutes, rejeições, probabilidades finitas entre 0 e 1 e até dois cards de eventos distintos. Repetir o cenário observado reproduz o escore original.
- O teste de Di María reproduz a tabela dentro de 0,01 pp. Verificar que remover desfecho, trajetória, desvio e xG oficial mantém as previsões.
- Duas execuções geram o mesmo CSV, ranking e frases. O manifesto identifica revisão, hashes, modelo, parâmetros, origem e divisão dos dados de treino.
- O PDF contém os gráficos gerados, explica valor editorial e limitações, credita StatsBomb e usa seu logo, com até 12 slides.
