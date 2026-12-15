Arquitetura — Módulo de Controle CADOC 3044
1. Objetivo do módulo

Desenvolver um módulo independente de controle do CADOC 3044, integrado ao sistema operacional, permitindo que a equipe de Ativos gere os arquivos regulatórios diretamente a partir das operações registradas no banco de dados.

O objetivo principal é eliminar a necessidade de consolidação manual de planilhas e implementar um controle individualizado das movimentações de cada operação.

O módulo deverá controlar:

Operações que ainda não foram declaradas.
Entradas (concessões) já declaradas.
Saídas (cessões) já declaradas.
Operações que tiveram somente entrada declarada.
Operações que tiveram somente saída declarada.
Remessas geradas e seus respectivos períodos.
Histórico de geração, transmissão e validação.
Pendências, duplicidades e possíveis inconsistências.

Princípio fundamental: o controle do CADOC deverá acontecer por evento, e não somente por operação. Uma mesma operação poderá possuir uma entrada e uma saída com controles independentes.

2. Separação de responsabilidades

O sistema deverá trabalhar com duas estruturas de dados distintas.

2.1. Banco operacional

Responsável por armazenar as informações originais das operações.

Exemplos:

Identificação da operação.
CPF/CNPJ.
Número do contrato.
Modalidade.
Tipo de pessoa.
Valor solicitado.
Data da solicitação.
Data efetiva da cessão.
Valor da cessão.
Cessionário.
Instituição responsável.

O banco operacional será a fonte de origem das informações.

2.2. Banco de controle CADOC

Responsável por controlar o ciclo de vida regulatório das operações.

Não deverá funcionar como uma simples cópia do banco operacional. Deverá armazenar os vínculos das operações, os eventos regulatórios, as remessas geradas e o histórico dos dados efetivamente declarados.

Deverá permitir identificar individualmente quais eventos já foram incluídos em arquivos CADOC.

3. Estrutura de tabelas proposta

A estrutura inicial deverá contemplar quatro tabelas principais.

3.1. Tabela cadoc_operacoes

Representa a operação vinculada ao controle regulatório.

Campo	Descrição
id	Identificador interno
operacao_id	Identificador da operação no banco operacional
contrato	Número do contrato
documento	CPF/CNPJ raiz
modalidade	Código da modalidade
tipo_pessoa	Tipo de pessoa
criado_em	Data de inclusão
atualizado_em	Última atualização

Regras:

Cada operação deverá possuir uma identificação interna única.
O vínculo com a operação original deverá ser preservado.
Não utilizar somente CPF/CNPJ e contrato como identificador interno.
Evitar duplicidade de operações no controle CADOC.
3.2. Tabela cadoc_eventos

Tabela central do módulo.

Cada operação poderá possuir múltiplos eventos regulatórios, sendo inicialmente:

ENTRADA: concessão da operação.
SAIDA: cessão da operação.
Campo	Descrição
id	Identificador do evento
operacao_id	Referência à operação CADOC
tipo_evento	ENTRADA ou SAIDA
data_evento	Data efetiva do evento
valor	Valor correspondente
status	Situação atual do evento
remessa_id	Referência à remessa, quando aplicável
criado_em	Data de criação
atualizado_em	Data de atualização

Status inicialmente previstos:

PENDENTE: evento identificado, ainda não incluído em remessa.
RESERVADO: evento separado para uma geração em andamento.
GERADO: evento incluído em arquivo CADOC.
ENVIADO: remessa efetivamente transmitida.
ACEITO: remessa aceita pelo processo de validação.
REJEITADO: remessa rejeitada, exigindo tratamento.

Os status deverão ser definidos conforme o fluxo real de transmissão e validação adotado pela instituição.

Importante: entrada e saída deverão possuir controles independentes. A declaração de uma entrada não poderá alterar automaticamente o status da saída da mesma operação.

3.3. Tabela cadoc_remessas

Representa cada arquivo CADOC gerado pelo sistema.

Campo	Descrição
id	Identificador da remessa
data_inicio	Data inicial do período
data_fim	Data final do período
usuario_id	Usuário responsável pela geração
criado_em	Data e hora da geração
status	Status da remessa
caminho_arquivo	Localização do arquivo
nome_arquivo	Nome do arquivo gerado
quantidade_eventos	Total de eventos incluídos

Cada geração deverá criar um registro de remessa, permitindo rastreabilidade completa.

3.4. Tabela cadoc_remessa_eventos

Tabela responsável por relacionar os eventos às respectivas remessas.

Campo	Descrição
id	Identificador
remessa_id	Referência à remessa
evento_id	Referência ao evento
dados_enviados	Snapshot dos dados incluídos no arquivo
criado_em	Data de vinculação

Essa tabela permitirá identificar exatamente quais eventos foram incluídos em cada remessa.

Também permitirá consultar o conteúdo histórico enviado, mesmo que os dados originais da operação sejam alterados posteriormente.

Restrição importante: um mesmo evento não poderá ser vinculado a duas remessas ativas ou concluídas, salvo quando houver um fluxo formal de retificação, cancelamento ou reprocessamento devidamente registrado.

4. Regra fundamental: controle independente de entrada e saída

O sistema não deverá considerar que uma operação está totalmente declarada apenas porque um de seus eventos foi enviado.

Exemplo:

Operação 123456:

Data da solicitação: 03/11.
Data efetiva da cessão: 10/11.

Nesse cenário, existem dois eventos independentes:

Evento	Data	Status inicial
Entrada	03/11	PENDENTE
Saída	10/11	PENDENTE
Primeira geração — Período de 01/11 a 03/11

O sistema deverá identificar:

Entrada em 03/11: elegível para geração.
Saída em 10/11: fora do período.

Resultado:

Entrada incluída na remessa.
Saída permanece pendente.
Segunda geração — Período de 01/11 a 10/11

O sistema deverá consultar o histórico de eventos:

Entrada em 03/11: já vinculada à primeira remessa.
Saída em 10/11: ainda pendente.

Resultado:

Entrada não será duplicada.
Saída será incluída na nova remessa.

Essa regra deverá ser aplicada independentemente do período anteriormente selecionado pelo usuário.

5. Fluxo de geração do CADOC

O processo deverá seguir as seguintes etapas:

Usuário seleciona a data inicial e a data final.
Sistema consulta as operações no banco operacional.
Sistema identifica os eventos de entrada e saída correspondentes.
Sistema consulta o banco de controle CADOC.
Sistema verifica quais eventos já foram vinculados a remessas anteriores.
Sistema identifica os eventos elegíveis para geração.
Sistema apresenta uma prévia ao usuário.
Usuário confirma a geração.
Sistema reserva os eventos selecionados.
Sistema cria o registro da remessa.
Sistema gera o arquivo Excel e/ou JSON.
Sistema armazena o snapshot dos dados enviados.
Sistema confirma a geração e atualiza os vínculos dos eventos.

Eventos já declarados não deverão ser incluídos novamente em uma nova remessa comum.

Eventos fora do período deverão permanecer pendentes, mesmo que pertençam a operações que já tiveram outros eventos declarados.

6. Prévia antes da geração

Antes de gerar o arquivo, o sistema deverá apresentar um resumo dos eventos encontrados.

Exemplo:

Operação	Evento	Data	Situação
123456	Entrada	03/11	Já declarado
123456	Saída	10/11	Pendente
123457	Entrada	04/11	Pendente
123458	Saída	05/11	Já declarado

O usuário deverá conseguir identificar:

Quantos eventos estão pendentes.
Quantos já foram declarados.
Quantos estão reservados em outra geração.
Quantos possuem inconsistências.
Quais eventos serão efetivamente incluídos no arquivo.

A interface deverá permitir a consulta do histórico das remessas anteriores.

7. Controle de concorrência e duplicidade

Como vários usuários poderão gerar arquivos simultaneamente, será necessário implementar controle transacional no banco.

Regras:

A seleção e reserva dos eventos deverão ocorrer de forma atômica.
Um evento não poderá ser reservado simultaneamente por duas gerações.
A geração deverá possuir identificação própria.
Em caso de falha, as reservas deverão ser tratadas e liberadas de maneira segura.
A confirmação da remessa e dos eventos deverá ocorrer em uma transação consistente.
O banco deverá possuir restrições de unicidade para impedir vínculos duplicados indevidos.

O objetivo é evitar que dois usuários gerem arquivos contendo os mesmos eventos.

8. Histórico e auditoria

O sistema deverá manter histórico das ações realizadas.

Informações importantes:

Usuário responsável.
Data e hora da geração.
Período selecionado.
Eventos incluídos.
Arquivo gerado.
Dados efetivamente enviados.
Status da remessa.
Histórico de transmissão.
Resultado da validação.
Eventuais cancelamentos, rejeições e retificações.

Os registros históricos não deverão ser apagados para corrigir informações.

Correções deverão ser realizadas por meio de novos registros ou fluxos específicos de retificação, mantendo a rastreabilidade do histórico original.

9. Regras para alterações nas operações

Caso uma operação seja alterada no banco operacional depois de ter sido declarada, o sistema deverá identificar a diferença entre os dados originais e os dados anteriormente declarados.

Não deverá atualizar silenciosamente o histórico de eventos já enviados.

Será necessário avaliar se a alteração:

Não possui impacto regulatório.
Exige atualização de evento.
Exige retificação.
Exige cancelamento e novo envio.

As regras específicas deverão seguir o leiaute e os procedimentos regulatórios aplicáveis ao CADOC 3044.

10. Tratamento de falhas na geração

A geração de arquivos deverá ser protegida contra falhas parciais.

Exemplo de situação:

Eventos foram reservados.
O arquivo JSON apresentou erro.
A geração foi interrompida.

Nesse cenário, os eventos não poderão permanecer presos indefinidamente como reservados.

O sistema deverá:

Registrar a falha.
Identificar a geração interrompida.
Liberar ou recuperar as reservas de forma segura.
Permitir uma nova tentativa.
Evitar que arquivos incompletos sejam tratados como remessas concluídas.

O status GERADO deverá representar um arquivo efetivamente criado e armazenado, não apenas uma tentativa de geração.

11. Estrutura arquitetural resumida
text
SISTEMA OPERACIONAL
        |
        v
BANCO OPERACIONAL
        |
        v
INTEGRAÇÃO CADOC
        |
        v
BANCO DE CONTROLE CADOC
        |
        +-------------------------+
        |                         |
        v                         v
 CADOC_OPERACOES             CADOC_EVENTOS
                                  |
                                  v
                            CADOC_REMESSAS
                                  |
                                  v
                        CADOC_REMESSA_EVENTOS
                                  |
                                  v
                         MOTOR DE GERAÇÃO
                                  |
                         +--------+--------+
                         |                 |
                         v                 v
                       EXCEL             JSON

12. Princípios de desenvolvimento

A implementação deverá respeitar os seguintes princípios:

O controle regulatório será realizado por evento, não somente por operação.
Entrada e saída serão independentes.
Uma entrada já declarada não deverá impedir a declaração futura de sua saída.
Um evento não deverá ser declarado novamente em uma remessa comum.
A data efetiva de cada evento deverá ser preservada.
O histórico das remessas deverá ser permanente e rastreável.
Os dados enviados deverão possuir snapshot.
A geração deverá possuir controle transacional e proteção contra concorrência.
Falhas de geração não poderão resultar em eventos indevidamente considerados concluídos.
Alterações posteriores deverão ser avaliadas conforme as regras de retificação aplicáveis.
13. Objetivo final

Transformar a geração do CADOC 3044 em um processo integrado, automatizado e rastreável, no qual o sistema tenha conhecimento individual do histórico regulatório de cada operação.

A equipe de Ativos não precisará mais identificar manualmente quais operações já foram declaradas em períodos anteriores.

O próprio sistema deverá identificar os eventos pendentes, evitar duplicidades e gerar somente as movimentações elegíveis para cada remessa.

Visão final: cada operação possui um histórico regulatório próprio, cada evento possui seu controle individual e cada remessa possui rastreabilidade completa.