# Módulo de Relatório de IOF — OP-Funnel

## Visão geral

Implementado módulo de relatório de IOF (`/iof`), permitindo consultar valores por período, visualizar detalhamentos por data, empresa e cessão, além de consolidar os resultados por empresa e no total geral.

## Funcionalidades

- Consulta de operações por período.
- Detalhamento dos valores de IOF por data, empresa e cessão.
- Consolidação dos valores por empresa.
- Exibição do total geral do período.
- Exportação dos resultados para Excel.
- Geração de planilha com abas de detalhamento e consolidado.
- Formatação monetária no padrão brasileiro (R$).
- Conversão de valores armazenados em centavos para reais.

## Aspectos técnicos

- Implementação integrada à estrutura existente do OP-Funnel.
- Consulta aos dados de operações armazenados no banco de dados.
- Processamento e agrupamento dos registros conforme os filtros selecionados.
- Tratamento dos valores monetários para evitar inconsistências entre centavos e reais.
- Geração de arquivo Excel com organização dos dados em abas distintas.
- Interface desenvolvida seguindo o design system global do projeto (`base.html`, `base.css` e `base.js`).

## Validação

Resultados conferidos com fechamento manual realizado pelo time, validando a consistência dos valores apresentados e exportados.