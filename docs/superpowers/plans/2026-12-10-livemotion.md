# Plano de implementação do LiveMotion

**Meta** · Gerar dois exemplos de replay editorial a partir de finalizações reais, com cenários auditáveis e figuras prontas para a apresentação.

**Arquitetura** · Um script de ingestão baixa o JSON fixado. Um script de análise aplica a regressão logística contextual validada, classifica os cenários e rende os gráficos. A apresentação usa as figuras da execução verificada.

**Stack** · Python 3.12, uv, biblioteca padrão, scikit-learn para ajuste e validação, Matplotlib e mplsoccer. [PRD](../../../PRD.md) define fórmula, regras e aceite.

| Etapa | Entrega | Estado |
| --- | --- | --- |
| Dados e modelo | Ingestão com SHA-256, atributos compartilhados, parâmetros do experimento em JSON e comando de reajuste | Verificado na Copa de 2018 e na final de 2022 |
| Cenários e seleção | Deslocamentos individuais de 0,5, 1 e 2 m, rejeições espaciais, escore editorial e frases por template | Verificado em 27 chutes reais |
| Auditoria | Relatório JSON com todos os cenários e tabela CSV com a seleção por finalização | Duas execuções idênticas com o modelo versionado |
| Visualização | Mapa e painéis de análise e hipótese para os três lances prioritários, em PNG e SVG | Exportados e revisados |
| PDF | Apresentação em até 12 slides com figuras e créditos | Próxima etapa |

O [README](../../../README.md) contém os comandos de execução e teste. O [PRD](../../../PRD.md) registra a referência histórica de Di María e os critérios editoriais da execução automática.
