Roadmap — Sistema de Controle do IOF

Projeto: Controle Sistêmico do Recolhimento do IOF
Backend: Python + FastAPI
Frontend: JavaScript
Banco de dados: SQLite
ORM: SQLAlchemy
Validação: Pydantic

1. Visão geral do projeto

Desenvolver uma aplicação para controlar, processar, consolidar e acompanhar os valores de IOF relacionados às operações de cessão.

O sistema deverá permitir importar relatórios, identificar operações processadas e canceladas, controlar movimentações financeiras positivas e negativas, consolidar valores por cessão e decêndio e acompanhar os respectivos recolhimentos.

A aplicação também deverá possuir mecanismos de auditoria e rastreabilidade, permitindo consultar o histórico de processamento, cancelamentos, alterações e divergências.

Objetivos principais
Centralizar o controle das operações.
Automatizar a interpretação dos relatórios recebidos.
Identificar operações processadas e canceladas.
Controlar entradas e saídas de IOF.
Consolidar valores por cessão e decêndio.
Acompanhar os valores calculados e efetivamente recolhidos.
Manter histórico e rastreabilidade.
Disponibilizar informações gerenciais em dashboard.


2. Estrutura dos módulos do sistema
01. Dashboard

Objetivo: apresentar uma visão gerencial e consolidada da situação do IOF.

Indicadores
IOF total apurado.
IOF recolhido.
Saldo pendente.
Operações processadas.
Operações canceladas.
Divergências identificadas.
Funcionalidades
Filtros por decêndio.
Filtros por período.
Visualização de indicadores.
Gráficos de evolução.
Resumo financeiro.
Acesso rápido aos detalhes das operações.
Resultado esperado

Ter uma visão centralizada da situação do IOF, permitindo identificar rapidamente os valores apurados, recolhidos e pendentes.

02. Importação de relatórios

Objetivo: permitir a entrada das informações operacionais utilizadas pelo sistema.

Funcionalidades
Upload do relatório.
Pré-visualização dos registros.
Validação dos campos.
Identificação de duplicidades.
Validação da estrutura do arquivo.
Processamento das informações.
Apresentação do resultado do processamento.
Informações importantes
Nome do arquivo.
Data da importação.
Quantidade de registros recebidos.
Quantidade de registros processados.
Quantidade de registros rejeitados.
Quantidade de duplicidades.
Mensagens de erro e inconsistências.
Resultado esperado

Garantir que as informações recebidas sejam interpretadas corretamente antes de alimentar os controles do sistema.

03. Operações e cessões

Objetivo: permitir o acompanhamento individual das operações e suas respectivas cessões.

Funcionalidades
Consulta de operações.
Consulta de cessões.
Filtros por decêndio.
Filtros por status.
Identificação de operações processadas.
Identificação de operações canceladas.
Exibição da data de cancelamento.
Histórico de movimentações.
Consulta dos valores de IOF.
Status sugeridos
Pendente.
Processada.
Cancelada.
Com divergência.
Resultado esperado

Permitir identificar o que entrou no processo, o que efetivamente rodou e o que foi cancelado, preservando o histórico original das operações.

04. Consolidação

Objetivo: calcular e apresentar os valores de IOF de forma analítica e consolidada.

Funcionalidades
Consolidado por decêndio.
Analítico por cessão.
Consolidação por operação.
Identificação de entradas.
Identificação de saídas.
Identificação de ajustes.
Cálculo do total líquido de IOF.
Exemplo de movimentação
Cessão	Evento	Tipo	Valor
X	Processamento	Entrada	+100
X	Cancelamento	Saída	-25
Y	Processamento	Entrada	+50
Y	Cancelamento	Saída	-25
Z	Processamento	Entrada	+150
Total			250
Resultado esperado

Disponibilizar o valor líquido de IOF por cessão, operação e decêndio, permitindo rastrear a composição de cada consolidado.

05. Recolhimento

Objetivo: acompanhar os valores calculados e os valores efetivamente recolhidos.

Funcionalidades
Consulta do valor calculado.
Registro do valor pago.
Registro da data de pagamento.
Identificação de diferenças.
Identificação de pendências.
Histórico de recolhimentos.
Controle por decêndio.
Informações principais
Decêndio de referência.
Valor total apurado.
Valor efetivamente recolhido.
Data do pagamento.
Saldo pendente.
Status do recolhimento.
Resultado esperado

Permitir a conciliação entre os valores apurados pelo sistema e os valores efetivamente recolhidos.

06. Logs e auditoria

Objetivo: manter a rastreabilidade de todas as operações e alterações realizadas no sistema.

Funcionalidades
Histórico de processamento.
Histórico de importações.
Registro de alterações.
Registro de cancelamentos.
Registro de ajustes.
Identificação de divergências.
Identificação do usuário responsável.
Registro de data e horário.
Consulta do histórico anterior e posterior às alterações.
Tipos de logs

Log operacional

Operação recebida.
Operação processada.
Operação cancelada.
Arquivo importado.
Erro de processamento.
Divergência identificada.

Log de auditoria

Informação anterior.
Informação atualizada.
Usuário responsável.
Data e horário.
Motivo da alteração.
Resultado esperado

Garantir que todas as movimentações e alterações possam ser rastreadas e auditadas.

3. Ordem de desenvolvimento

A recomendação é desenvolver primeiro o motor de negócio e depois construir a interface.

O sistema precisa conseguir processar corretamente os dados antes de apresentar os resultados visualmente.

Fase	Desenvolvimento	Prioridade
01	Criar estrutura do projeto e banco	Inicial
02	Criar modelos e relacionamentos	Inicial
03	Desenvolver importação Excel	Alta
04	Desenvolver identificação das operações	Alta
05	Desenvolver motor de movimentações	Crítica
06	Desenvolver consolidação por decêndio	Crítica
07	Implementar logs e auditoria	Alta
08	Desenvolver APIs	Alta
09	Construir frontend	Média
10	Desenvolver dashboard e recolhimento	Média
11	Realizar homologação	Crítica


4. Detalhamento das fases de desenvolvimento
Fase 01 — Estrutura do projeto e banco
Criar estrutura de diretórios.
Configurar ambiente Python.
Instalar dependências.
Configurar FastAPI.
Configurar SQLite.
Configurar SQLAlchemy.
Criar conexão com banco de dados.

Entrega: aplicação inicial executando e conectada ao banco.

Fase 02 — Modelagem de dados

Criar as tabelas principais:

operacoes
cessoes
movimentacoes_iof
decendios
recolhimentos
importacoes
logs

Definir:

Chaves primárias.
Chaves estrangeiras.
Relacionamentos.
Campos obrigatórios.
Tipos de dados.
Restrições de integridade.

Entrega: estrutura inicial do banco implementada.

Fase 03 — Importação Excel
Criar endpoint de upload.
Ler arquivos utilizando Pandas ou Openpyxl.
Validar colunas obrigatórias.
Validar formatos de dados.
Identificar registros inválidos.
Identificar possíveis duplicidades.
Registrar histórico de importação.

Entrega: módulo de importação funcional.

Fase 04 — Identificação das operações
Identificar operações únicas.
Identificar cessões.
Identificar operações já cadastradas.
Identificar operações processadas.
Identificar cancelamentos.
Identificar alterações entre importações.
Controlar o status atual das operações.

Entrega: mecanismo de identificação e classificação das operações.

Fase 05 — Motor de movimentações

Essa é uma das etapas mais importantes do projeto.

Desenvolver a lógica responsável por transformar eventos operacionais em movimentações financeiras.

Regras esperadas:

Processamento gera movimentação positiva.
Cancelamento gera movimentação negativa, conforme regra de negócio.
Ajustes geram movimentações específicas.
Movimentações anteriores não devem ser apagadas.
Evitar duplicidade de eventos.
Preservar histórico financeiro.

Entrega: motor de movimentações de IOF.

Fase 06 — Consolidação por decêndio
Identificar decêndio de referência.
Consolidar por cessão.
Consolidar por operação.
Consolidar por decêndio.
Calcular total de entradas.
Calcular total de saídas.
Calcular saldo líquido.
Permitir consulta analítica.

Entrega: mecanismo de consolidação funcional.

Fase 07 — Logs e auditoria
Registrar eventos operacionais.
Registrar alterações.
Registrar cancelamentos.
Registrar ajustes.
Registrar erros.
Identificar usuário responsável.
Manter histórico das informações.

Entrega: módulo de auditoria e rastreabilidade.

Fase 08 — Desenvolvimento das APIs

Criar endpoints para comunicação com o frontend.

Endpoints iniciais sugeridos:

Método	Endpoint	Finalidade
GET	/operacoes	Listar operações
GET	/operacoes/{id}	Consultar operação
POST	/importacoes/upload	Importar relatório
GET	/importacoes	Histórico de importações
GET	/movimentacoes	Listar movimentações
GET	/consolidacao	Consultar consolidado
GET	/recolhimentos	Consultar recolhimentos
POST	/recolhimentos	Registrar recolhimento
GET	/dashboard	Consultar indicadores
GET	/logs	Consultar logs

Entrega: API funcional e documentada.

Fase 09 — Construção do frontend

Desenvolver a interface utilizando HTML, CSS e JavaScript.

Telas:

Dashboard.
Importação.
Operações e cessões.
Consolidação.
Recolhimento.
Logs e auditoria.

Entrega: interface integrada ao backend.

Fase 10 — Dashboard e recolhimento
Criar indicadores.
Criar gráficos.
Criar filtros.
Exibir totais por decêndio.
Exibir valores pendentes.
Exibir valores recolhidos.
Exibir divergências.

Entrega: painel gerencial integrado aos dados processados.

Fase 11 — Homologação

Testar cenários reais e validar os resultados.

Cenários mínimos:

Operação processada sem cancelamento.
Operação processada e posteriormente cancelada.
Cancelamento parcial.
Cancelamento em outro decêndio.
Cancelamento após recolhimento.
Operação duplicada em uma nova importação.
Alteração de valor de IOF.
Divergência entre relatórios.
Reprocessamento de arquivo.
Ajuste posterior ao envio do 3044.

Entrega: aplicação homologada e pronta para utilização.

5. Tecnologias e dependências
Tecnologia	Utilização
Python	Linguagem do backend
FastAPI	Construção da API
Uvicorn	Servidor da aplicação
SQLAlchemy	ORM e persistência
SQLite	Banco de dados
Pydantic	Validação dos dados
Pandas	Tratamento de planilhas
Openpyxl	Leitura de Excel
HTML	Estrutura do frontend
CSS	Estilização
JavaScript	Interação e consumo da API
Chart.js	Gráficos e indicadores
6. Critérios de conclusão do projeto

O sistema deverá ser capaz de:

Importar relatórios e validar suas informações.
Identificar operações e cessões.
Diferenciar operações processadas e canceladas.
Registrar entradas, saídas e ajustes de IOF.
Preservar o histórico das movimentações.
Consolidar valores por cessão e decêndio.
Identificar o valor líquido de IOF.
Controlar os valores recolhidos e pendentes.
Registrar divergências.
Manter logs e histórico de alterações.
Disponibilizar indicadores gerenciais.
Permitir rastrear a origem de cada valor consolidado.
7. Direcionamento de desenvolvimento

A construção deverá seguir a seguinte sequência lógica:

Estrutura e banco → Modelagem → Importação → Identificação → Movimentações → Consolidação → Auditoria → API → Frontend → Dashboard → Homologação.

A prioridade inicial deve ser garantir que o processamento dos dados esteja correto.

O frontend e o dashboard serão construídos sobre as informações já tratadas pelo backend.

Princípio central do projeto: nenhuma operação ou movimentação deverá desaparecer do histórico. O sistema deve preservar os eventos, identificar cancelamentos e permitir reconstruir a composição do IOF apurado em qualquer decêndio.

Status do projeto: Planejamento inicial
Próxima etapa: Definição da modelagem do banco de dados e implementação da estrutura inicial do FastAPI.








Feito:

30/11 - 
Funcionalidade para busca de títulos contemplando itens do módulo 03. 
Funcionalidade para que time operacional possa subir próprios clientes no banco

02/12 - 

Funcionalidade de imput agora permite planilhas do legado e entende conceito padrão
Logs criados com erros. Não permite duplicado, se tiver erro ou inconsistência não sobe caso isolado e avisa no log o problema que deu.


Pró:


• Ajustar relatório para pegar o do legado
∟ Feito em 02/12 e testes funcionaram em 2 modelos > leiaute cass e leiaute legado


• Visualização por cessão

• Consolidado geral
• Recolhimento IOF
  ∟ Decêndio 
• Dashboard de operação
• Controle de cancelados
*• Controle de 3044
*• Controle de estoque
  ∟ Esses dois criar algo como no banco: saida_ok, entrasda_ok
• Definir o que vou criar e como vai ficar  
• Tela de admin
• Tela de logs
• Poder baixar relatórios de títulos

