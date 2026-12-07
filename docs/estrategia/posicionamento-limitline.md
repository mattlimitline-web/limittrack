# LIMITLINE · posicionamento e diferencial

*Registrado em 07/12/2026. Texto de direção estratégica trazido pelo fundador, guardado como referência.*

## A pergunta central

Praticamente qualquer pessoa com FastF1, Python e Claude Code consegue gerar gráficos de telemetria, comparar pilotos e montar um relatório visual. Saber usar essas ferramentas **não** é vantagem competitiva.

A diferença está entre **gerar** uma análise e produzir uma análise que alguém considere **confiável, útil e valiosa**. É aí que a LIMITLINE precisa construir sua posição.

> Se amanhã outras 100 pessoas criarem uma página de análise de F1 com inteligência artificial, o que faria alguém acompanhar a LIMITLINE em vez delas?

Não pode ser só o logotipo, os gráficos ou a velocidade de produção. O foco muda de "como produzir análises" para "como desenvolver uma capacidade de análise que outras pessoas não conseguem reproduzir facilmente".

Já existem projetos (por exemplo, no GitHub) que comparam telemetria, identificam diferenças por curva, calculam delta de tempo e geram relatórios automatizados. Esse tipo de entrega, sozinho, não diferencia.

## 1. Os quatro caminhos de diferenciação

### 1.1 Qualidade da interpretação

Colocar duas linhas de velocidade num gráfico é fácil. Explicar corretamente o que elas significam, não. Perguntas como:

- O piloto freou mais tarde?
- Isso realmente gerou vantagem?
- Ele perdeu velocidade mínima?
- Recuperou o tempo na saída?
- A diferença veio da pilotagem ou de condições diferentes?

A resposta precisa estar sustentada pelos dados. Quando não for possível concluir, isso precisa ser dito.

### 1.2 Metodologia própria: LIMITLINE Performance Method

1. **IDENTIFY**: identificar onde existe diferença de desempenho.
2. **MEASURE**: quantificar a diferença em tempo, distância e velocidade.
3. **EXPLAIN**: investigar quais fatores observáveis ajudam a explicar a diferença.
4. **VALIDATE**: verificar hipóteses, limitações e possíveis variáveis de confusão.
5. **COMMUNICATE**: transformar a descoberta numa conclusão clara e útil.

Pode se tornar a assinatura intelectual da marca.

### 1.3 Perspectiva própria sobre pilotagem

Os temas que despertam curiosidade natural servem de ponto de partida para perguntas analíticas: frenagem tardia, rotação, velocidade de entrada, comportamento de traseira, retomada de aceleração.

Exemplo: *"Um piloto que freia mais tarde necessariamente ganha tempo?"*. Em vez de só comparar tempos, investigar o custo e o benefício dessa abordagem.

**Cuidado:** preferência pessoal não é verdade técnica. É preciso estar disposto a encontrar dados que contrariem as próprias hipóteses.

### 1.4 Transparência sobre os dados

A telemetria pública não tem todos os parâmetros das equipes, como pressão de freio, temperatura dos pneus, carga de combustível e vários parâmetros internos do carro. Um analista confiável separa:

- o que os dados **mostram**;
- o que os dados **sugerem**;
- o que **não é possível concluir**.

Isso diferencia análise de especulação.

## 2. Proposta para o estudo de abertura

**LIMITLINE 001 · Where Was the Pole Position Won?**
*Norris × Piastri, classificação do GP de Abu Dhabi 2024*

Pergunta central: em quais partes da volta Norris construiu a vantagem sobre Piastri, e quais características observáveis da pilotagem contribuíram para essa diferença?

O relatório terá:

1. Diferença total de tempo.
2. Comparação por setor.
3. Análise das curvas mais decisivas.
4. Frenagem, velocidade mínima e retomada.
5. Identificação dos maiores ganhos e perdas.
6. Conclusões, limitações e hipóteses não comprovadas.

A entrega principal não é o gráfico. É a explicação de **onde o tempo foi construído**.

## 3. Quem precisa se interessar pelo trabalho

| Público | O que poderia comprar |
|---|---|
| Pilotos de simulador | Análise de voltas e pontos de perda |
| Equipes de sim racing | Relatórios e acompanhamento de desempenho |
| Criadores de conteúdo | Análises técnicas e estudos exclusivos |
| Kartistas | Comparação de desempenho e evolução |
| Profissionais do automobilismo | Estudos e demonstração de capacidade analítica |

Não começar vendendo para equipes de Fórmula 1: o acesso é difícil, as exigências técnicas são altas e dados públicos não substituem a engenharia de dentro de uma equipe. Começar construindo reputação com estudos públicos e buscando oportunidades menores, nas quais dê para demonstrar valor.

## 4. Visão para a LIMITLINE

- Perfil comum: *"Veja a diferença de telemetria entre Verstappen e Hamilton."*
- LIMITLINE: *"Hamilton ganhou na entrada, mas perdeu na saída. Veja onde e quanto isso custou."*

A segunda abordagem começa com uma pergunta, apresenta evidências e chega a uma conclusão. É esse o padrão.

## 5. Decisão em aberto: identidade profissional

| Identidade | Foco |
|---|---|
| **Analista de performance** | Identifica onde o piloto ganha e perde tempo e explica as diferenças |
| **Analista técnico de automobilismo** | Vai mais fundo em dinâmica veicular, comportamento do carro, pneus e desempenho |
| **Especialista em dados do automobilismo** | Constrói modelos, métricas, dashboards e ferramentas analíticas para o esporte |

Tentar ser os três ao mesmo tempo, logo no início, pode impedir de ficar realmente bom em qualquer um deles. **Escolha: ainda não definida.**

## Estado atual (referência)

- O primeiro estudo publicado foi **Hadjar × Verstappen, Q do GP de Abu Dhabi 2026** (notebook 03, `deliverables/projeto01/`). Ele já segue a estrutura do método: identifica o S3 (IDENTIFY), mede por setor e por tentativa (MEASURE), aponta os sinais da T9 e da reta T14–T15 (EXPLAIN), descarta trechos com dado falho e separa observado de hipótese (VALIDATE) e vira relatório e carrossel (COMMUNICATE).
- Norris × Piastri 2024 continua como próximo estudo candidato.
