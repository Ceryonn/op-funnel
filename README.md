PROJETO — CONTROLE SISTÊMICO DO RECOLHIMENTO DO IOF (operations-funnel)

Plataforma para processamento e gestão do IOF, com importação de dados, rastreamento de operações, controle de movimentações financeiras, conciliação de recolhimentos, auditoria e integração com controles regulatórios do BACEN no CADOC 3044 e 3040.

Documento de visão e direcionamento do projeto

1. Resumo do projeto

O projeto tem como objetivo desenvolver uma solução sistêmica para controlar, acompanhar e consolidar os valores de IOF incidentes sobre as operações de cessão, garantindo rastreabilidade desde a entrada das operações nos relatórios de origem até a apuração e o recolhimento dos valores.

Atualmente, existe a necessidade de melhorar o controle sobre operações processadas, canceladas e ajustadas, evitando que operações canceladas sejam simplesmente excluídas dos controles e garantindo que seus respectivos valores sejam considerados corretamente na apuração do IOF.

A proposta é construir um ambiente centralizado que interprete as informações recebidas, identifique as movimentações financeiras positivas e negativas, consolide os valores por cessão, operação e decêndio e disponibilize informações gerenciais para acompanhamento e conferência.

Além disso, a solução deverá manter histórico das movimentações, cancelamentos e alterações, permitindo identificar o que foi processado, o que foi cancelado, o que sofreu ajustes e quais valores efetivamente compõem o recolhimento.

Resultado esperado: ter uma visão confiável, rastreável e conciliada do IOF, reduzindo controles manuais e permitindo acompanhar todo o ciclo operacional e financeiro do recolhimento.

2. Os cinco pilares do projeto
PILAR 1 — Controle das operações de cessão

Objetivo: garantir que todas as operações recebidas sejam identificadas e acompanhadas, independentemente de terem sido processadas ou canceladas posteriormente.

O sistema deverá:

Receber e identificar as operações enviadas nos relatórios.
Identificar cada cessão e sua respectiva operação.
Controlar o status de processamento.
Identificar operações canceladas.
Registrar a data do cancelamento.
Preservar o registro original da operação.
Diferenciar operações processadas, canceladas e pendentes.

Pergunta que esse pilar responde:

O que entrou no processo, o que efetivamente rodou e o que foi cancelado?

PILAR 2 — Controle financeiro e consolidação do IOF

Objetivo: calcular corretamente os valores de IOF, considerando entradas, saídas, cancelamentos e eventuais ajustes.

O sistema deverá:

Identificar movimentações positivas e negativas.
Considerar entradas decorrentes de operações processadas.
Considerar saídas decorrentes de cancelamentos ou devoluções.
Permitir ajustes de valores.
Consolidar os valores por cessão.
Consolidar os valores por operação.
Consolidar os valores por decêndio.
Apresentar o saldo líquido de IOF.

Exemplo:

Movimentação	Tipo	Valor
Cessão X	Entrada / Rodou	+300
Cessão X	Saída / Cancelou	-50
Total líquido		250

Pergunta que esse pilar responde:

Considerando tudo o que entrou e saiu, qual é o valor efetivo de IOF?

PILAR 3 — Consolidação analítica e gerencial por decêndio

Objetivo: disponibilizar informações detalhadas e consolidadas para acompanhamento e conferência do recolhimento.

O sistema deverá disponibilizar duas visões:

Visão analítica:

Detalhamento por cessão.
Data de processamento.
Data de cancelamento.
Status da operação.
Natureza da movimentação.
Valor individual de IOF.
Decêndio de referência.

Visão consolidada:

Total de entradas.
Total de saídas.
Total de ajustes.
Saldo líquido.
Total por operação.
Total por decêndio.

Pergunta que esse pilar responde:

Como o valor consolidado foi formado e quais operações compõem esse resultado?

PILAR 4 — Logs, auditoria e rastreabilidade

Objetivo: garantir transparência sobre todas as movimentações e alterações realizadas no sistema.

O sistema deverá:

Registrar as operações recebidas.
Registrar os processamentos realizados.
Registrar os cancelamentos.
Registrar os ajustes financeiros.
Identificar divergências.
Registrar alterações de informações.
Identificar usuário responsável pela alteração.
Registrar data e horário.
Preservar o histórico anterior à alteração.
Permitir consultar o histórico de cada operação.

É importante separar o log operacional do log de auditoria.

Log operacional: mostra o que o sistema processou, identificou, rejeitou ou cancelou.
Log de auditoria: mostra quem alterou uma informação, quando alterou e qual era o valor anterior e o novo valor.

Pergunta que esse pilar responde:

O que aconteceu com determinada operação e como chegamos ao valor apresentado?

PILAR 5 — Controle do recolhimento, 3044 e dashboard

Objetivo: acompanhar os valores apurados e recolhidos, identificando pendências, divergências e necessidades de ajustes regulatórios.

O sistema deverá:

Apresentar os valores de IOF calculados por decêndio.
Controlar os valores efetivamente recolhidos.
Identificar diferenças entre valores calculados e recolhidos.
Identificar operações canceladas antes e depois do recolhimento.
Controlar situações em que as informações já foram enviadas ao 3044.
Identificar necessidades de ajustes ou tratamentos posteriores.
Disponibilizar dashboard gerencial.
Permitir consulta do histórico de recolhimentos.

O tratamento do código 2 no 3044 deverá ser validado com a área responsável, considerando as regras regulatórias aplicáveis.

Pergunta que esse pilar responde:

Quanto deveria ser recolhido, quanto foi efetivamente recolhido e o que ainda precisa de tratamento?

3. Estrutura base de funcionamento do projeto

O fluxo abaixo representa a proposta inicial de funcionamento da solução.

Etapa 1 — Recebimento dos dados

Identificar a origem das informações e como elas entrarão no sistema.

Pontos a definir:

O relatório do Gusmão será a fonte principal?
O recebimento será automático ou por upload?
Qual será a frequência de atualização?
Quais campos serão necessários?
Como identificar uma operação e uma cessão de maneira única?

Entrega: definição da origem dos dados e do layout de entrada.

Etapa 2 — Tratamento e identificação das operações

Após receber as informações, o sistema deverá interpretar os registros.

Pontos a definir:

Como identificar operações processadas?
Como identificar operações canceladas?
Como identificar cancelamentos posteriores?
Como identificar operações duplicadas?
Como tratar informações inconsistentes?
Como identificar alterações entre relatórios?

Entrega: regras de identificação e classificação das operações.

Etapa 3 — Controle de movimentações financeiras

Transformar os eventos identificados em movimentações de IOF.

Exemplo:

Cessão	Evento	Natureza	Valor
X	Processamento	Entrada	+100
X	Cancelamento	Saída	-25
Y	Processamento	Entrada	+50
Y	Cancelamento	Saída	-25
Z	Processamento	Entrada	+150
Total			250

Pontos a definir:

O cancelamento sempre gera uma saída?
A saída será integral ou poderá ser parcial?
Como serão tratados ajustes?
Como evitar contabilizar duas vezes o mesmo cancelamento?
Qual será a regra para cancelamentos em decêndios posteriores?

Entrega: regras de cálculo e movimentação financeira.

Etapa 4 — Consolidação por decêndio

Com as movimentações identificadas, o sistema deverá gerar os consolidados.

Pontos a definir:

Regra de classificação do decêndio.
Critério de data utilizado.
Consolidação por operação.
Consolidação por cessão.
Consolidação geral do decêndio.
Tratamento de ajustes de períodos anteriores.

Entrega: modelo de consolidação analítica e consolidada.

Etapa 5 — Conciliação e controle do recolhimento

Comparar os valores apurados pelo sistema com os valores efetivamente recolhidos.

Pontos a definir:

Qual será a fonte de confirmação do recolhimento?
Como registrar a data do pagamento?
Como identificar diferenças?
Como tratar cancelamentos após o recolhimento?
Como acompanhar os ajustes do 3044?

Entrega: processo de conciliação do IOF.

Etapa 6 — Logs e auditoria

Implementar a rastreabilidade de todo o processo.

Pontos a definir:

Quais eventos precisam gerar log?
Quais usuários poderão realizar alterações?
Como armazenar os valores anteriores e posteriores?
Como consultar o histórico?
Como identificar erros e divergências de processamento?

Entrega: estrutura de logs operacionais e de auditoria.

Etapa 7 — Dashboard e disponibilização das informações

Criar uma visão gerencial para acompanhamento dos resultados.

Indicadores sugeridos:

Total de IOF apurado.
Total de IOF recolhido.
Saldo pendente de recolhimento.
Total de entradas.
Total de saídas.
Total de operações processadas.
Total de operações canceladas.
Quantidade de divergências.
Quantidade de operações pendentes.
Valores por decêndio.

Entrega: dashboard gerencial e relatórios analíticos.

4. Estrutura sugerida de dados do sistema

Como direcionamento inicial para discutir com TI, sugiro trabalhar com as seguintes informações:

Campo	Finalidade
ID da operação	Identificação da operação
ID da cessão	Identificação da cessão
Data da operação	Data original da operação
Data do processamento	Quando a operação rodou
Data do cancelamento	Quando ocorreu o cancelamento
Decêndio	Período de apuração
Status	Processada, cancelada ou pendente
Tipo de movimentação	Entrada, saída ou ajuste
Valor original do IOF	Valor inicialmente apurado
Valor da movimentação	Valor positivo ou negativo
Valor consolidado	Resultado após movimentações
Status do recolhimento	Pendente, recolhido ou divergente
Data do pagamento	Data do recolhimento
Status do 3044	Não enviado, enviado ou pendente de ajuste
Histórico	Referência aos registros de eventos e alterações

Essa estrutura é uma referência inicial. O modelo definitivo dependerá dos dados disponíveis nos relatórios de origem e das regras de negócio.

5. Plano de execução do projeto

Sugestão de organização das atividades:

Fase	Atividade	Resultado esperado
1. Entendimento	Levantar o processo atual e as dores operacionais	Visão AS IS
2. Requisitos	Documentar regras de negócio e necessidades	Requisitos funcionais
3. Dados	Mapear relatórios, campos e fontes	Layout de entrada
4. Regras	Definir processamento, cancelamentos e cálculos	Regras de negócio
5. Desenho	Definir fluxo e estrutura da solução	Desenho TO BE
6. Desenvolvimento	Construir controles, consolidação e logs	Sistema desenvolvido
7. Homologação	Validar cálculos e cenários reais	Solução homologada
8. Implantação	Disponibilizar a solução	Processo operacionalizado
9. Monitoramento	Acompanhar resultados e divergências	Controle contínuo
6. Critérios de sucesso do projeto

O projeto poderá ser considerado bem-sucedido quando:

Todas as operações recebidas puderem ser identificadas e rastreadas.
Operações canceladas permanecerem no histórico.
Os valores positivos e negativos forem calculados corretamente.
O consolidado por cessão e decêndio for reproduzível.
For possível identificar a origem de cada valor.
Os valores apurados puderem ser conciliados com os recolhimentos.
As alterações e os processamentos tiverem histórico consultável.
As situações relacionadas ao 3044 forem identificadas e acompanhadas.
O dashboard apresentar informações consistentes e confiáveis.
7. Direcionamento inicial

A recomendação é não iniciar o projeto diretamente pela construção do dashboard.

O primeiro passo deve ser entender a origem dos dados e definir as regras de negócio, principalmente aquelas relacionadas aos cancelamentos e à apuração do IOF.

A construção deve seguir uma lógica de dependência:

Dados de origem → Tratamento das operações → Movimentações financeiras → Consolidação por decêndio → Conciliação → Logs e auditoria → Dashboard.

O dashboard será a representação visual de um processo que precisa estar correto desde a entrada dos dados.

Visão final: construir um controle centralizado, automatizado e auditável, que permita saber exatamente o que aconteceu com cada cessão, qual foi o impacto financeiro de cada movimentação e qual o valor correto de IOF a recolher em cada decêndio.