
# Módulo de Cancelamentos e Reimportação de Operações

## 1. Visão geral

Módulo responsável pelo gerenciamento de cancelamentos de operações, permitindo registrar cancelamentos, consultar históricos, rastrear responsáveis e controlar a reimportação de títulos anteriormente cancelados.

O objetivo é garantir rastreabilidade operacional, integridade dos registros e prevenção de duplicidades durante novas importações.

## 2. Funcionalidades implementadas

- Cancelamento de operações com confirmação obrigatória.
- Registro de motivo do cancelamento.
- Identificação do usuário responsável pela ação.
- Consulta de operações canceladas.
- Consulta do histórico de eventos por operação.
- Reimportação de títulos anteriormente cancelados.
- Preservação dos registros originais de operações canceladas.
- Identificação de duplicidades durante novas importações.
- Registro de eventos de cancelamento e reimportação.

## 3. Estrutura técnica

### Backend

Implementado utilizando FastAPI, com separação entre rotas, serviços e regras de negócio.

**Router:**
`app/routers/cancelamentos.py`

Responsável pelos endpoints:

| Método | Endpoint | Descrição |
|---|---|---|
| GET | `/cancelamentos` | Lista operações canceladas |
| POST | `/cancelamentos/{operacao_id}/cancelar` | Cancela uma operação |
| POST | `/cancelamentos/{operacao_id}/reativar` | Reativa uma operação |
| GET | `/cancelamentos/{operacao_id}/historico` | Consulta histórico de eventos |

**Service:**
`app/services/cancelamentos.py`

Responsável pelas regras de negócio relacionadas ao cancelamento, reativação e consulta de histórico.

### Frontend

Implementada interface utilizando HTML, CSS e JavaScript, seguindo o padrão visual do OP-Funnel.

Arquivos:

- `templates/cancelamentos.html`
- `static/css/cancelamentos.css`
- `static/js/cancelamentos.js`

Recursos da interface:

- Listagem de operações canceladas.
- Indicadores e métricas operacionais.
- Filtros por identificação, período e status.
- Consulta detalhada de operações.
- Visualização cronológica dos eventos.
- Atualização da listagem.

## 4. Estrutura de banco de dados

Implementado controle de histórico de cancelamentos, armazenando informações necessárias para auditoria e rastreabilidade.

A estrutura contempla:

- Identificação da operação.
- Chave do registro.
- Identificação do usuário responsável.
- Nome do responsável.
- Tipo de evento.
- Motivo informado.
- Data e hora do evento.

Os eventos são registrados na tabela:

`historico_cancelamentos`

Tipos de eventos contemplados:

- `CANCELAMENTO`
- `reativacao`

O histórico permite acompanhar as movimentações realizadas sobre uma operação, mantendo o registro dos eventos anteriores.

## 5. Integração com o importador

Realizada integração com o processo de importação de operações.

A identificação dos títulos considera os layouts de origem:

- Layout novo: identificação por `UNIQUEID` ou `IDENTIFICADOR_IMPORTACAO`.
- Layout legado: identificação por `CODIGO_DA_OPERACAO` ou `IDENTIFICADOR_IMPORTACAO`.

A identificação considera também o layout de origem, evitando conflitos entre identificadores de estruturas diferentes.

### Regras de importação

- Títulos já existentes e ativos são identificados como duplicados.
- Títulos duplicados na mesma planilha são rejeitados.
- Títulos anteriormente cancelados podem ser importados novamente.
- O registro cancelado original é preservado.
- A nova importação gera um novo registro na tabela `operacoes`.
- O histórico de cancelamento anterior permanece disponível para rastreabilidade.

## 6. Segurança e permissões

Implementado controle de acesso por nível de permissão:

- `require_operator`: permite executar cancelamentos e reativações.
- `require_viewer`: permite consultar operações canceladas e históricos.

As operações de alteração exigem autenticação e identificação do usuário responsável.

## 7. Fluxo operacional

1. Usuário seleciona uma operação.
2. Sistema solicita confirmação do cancelamento.
3. Backend executa o cancelamento e registra o evento.
4. Operação passa a constar na consulta de cancelamentos.
5. Em uma nova importação, o sistema identifica títulos anteriormente cancelados.
6. Caso permitido, uma nova ocorrência é inserida sem sobrescrever o registro anterior.
7. O histórico mantém a rastreabilidade dos eventos.

## 8. Arquitetura e tecnologias

- Python
- FastAPI
- SQLAlchemy
- SQLite
- HTML5
- CSS3
- JavaScript
- Jinja2

## 9. Status

**Implementação:** Concluída.

**Validação funcional:** Em andamento.

Testes previstos:
- Cancelamento de operação.
- Consulta do histórico de cancelamento.
- Tentativa de importação de título ativo já existente.
- Reimportação de título anteriormente cancelado.
- Verificação da preservação do registro original.
- Verificação da geração de novo registro.
- Conferência dos eventos registrados no banco de dados.
