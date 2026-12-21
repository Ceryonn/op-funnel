OP-Funnel — Gerador Regulatório CADOC 3044

Documentação Técnica de Arquitetura, Implementação e Regras de Negócio

Propriedade	Descrição
Sistema	OP-Funnel
Módulo	CADOC 3044
Categoria	Relatório regulatório
Backend	Python / FastAPI
Banco de dados	SQLite
ORM / Acesso a dados	SQLAlchemy
Processamento	Python
Formatos de saída	JSON, CSV e ZIP
Status	Implementação desenvolvida, pendente de validação formal em QA
1. Visão geral

O módulo CADOC 3044 foi desenvolvido para automatizar a preparação de informações operacionais destinadas à geração do arquivo regulatório 3044.

A funcionalidade realiza a leitura das operações armazenadas no banco histórico de cessões, interpreta os dados originais de cada operação, identifica os eventos regulatórios aplicáveis ao período informado e constrói os registros conforme o layout definido.

O processamento contempla dois eventos independentes:

Concessão: representa a entrada da operação na carteira.
Cessão: representa a saída da operação da carteira por transferência ao cessionário.

A distinção entre esses eventos é fundamental para representar corretamente a movimentação da carteira e o saldo devedor correspondente.

O módulo gera dois arquivos complementares:

JSON: arquivo estruturado para utilização no processo regulatório.
CSV: arquivo de conferência operacional, permitindo que o time visualize os registros sem precisar interpretar toda a estrutura original dos dados.

Os dois arquivos são disponibilizados conjuntamente em um ZIP.

2. Arquitetura da solução

A funcionalidade foi desenvolvida seguindo a arquitetura modular já utilizada pelo OP-Funnel, separando responsabilidades entre acesso aos dados, regras de negócio, geração dos documentos e exposição das rotas HTTP.

2.1. Organização dos componentes
text
app/
│
├── main.py
│
├── database.py
│
├── routers/
│   └── relatorio_3044.py
│
├── services/
│   ├── relatorio_3044.py
│   └── gerador_3044.py
│
├── templates/
│   └── relatorio_3044.html
│
└── static/
    ├── css/
    │   └── relatorio_3044.css
    │
    └── js/
        └── relatorio_3044.js
│
└── exports/
    └── 3044/
        ├── CADOC_3044_*.json
        ├── CADOC_3044_*.csv
        └── CADOC_3044_*.zip

2.2. Responsabilidade de cada camada
database.py

Responsável pela configuração das conexões com os bancos SQLite.

O sistema possui duas conexões independentes:

Banco principal: op_funnel.db.
Banco histórico: historico_cessoes 1.db.

A funcionalidade CADOC 3044 utiliza exclusivamente a conexão com o banco histórico para consultar as operações.

Essa separação evita consultas em uma base que não contém os registros operacionais necessários.

A sessão utilizada pelo relatório é disponibilizada por get_db_historico().

routers/relatorio_3044.py

Camada responsável pela exposição da funcionalidade via HTTP.

Responsabilidades:

Receber o período solicitado.
Validar as datas.
Obter a sessão do banco histórico.
Acionar os serviços de busca e geração.
Criar os arquivos de saída.
Compactar os documentos.
Disponibilizar o download.

O router não concentra as regras de negócio de montagem dos registros.

services/relatorio_3044.py

Camada responsável pela consulta e seleção das operações elegíveis.

Responsabilidades:

Consultar operações não canceladas.
Interpretar o JSON original armazenado no banco.
Converter datas para objetos date.
Identificar concessões dentro do período.
Identificar cessões dentro do período.
Preservar a independência entre os eventos.
Retornar as operações preparadas para a geração.
services/gerador_3044.py

Camada responsável pelas regras de transformação e construção dos arquivos.

Responsabilidades:

Normalização de CPF e CNPJ.
Identificação de pessoa física ou jurídica.
Identificação da modalidade.
Identificação do cessionário.
Montagem do IPOC.
Conversão e arredondamento de valores.
Montagem dos eventos de concessão e cessão.
Cálculo do saldo devedor.
Geração do JSON.
Geração do CSV.
Exportação dos documentos.
Interface

A interface disponibiliza os filtros de período e a ação de geração do relatório.

O JavaScript realiza a comunicação com a API, apresenta o resultado do processamento e disponibiliza o download do arquivo ZIP.

3. Origem e estrutura dos dados

A fonte de dados é a tabela operacoes, localizada no banco histórico.

A tabela contém informações consolidadas da operação e um campo particularmente importante: dados.

O campo dados armazena o JSON original recebido na importação.

Exemplo simplificado:

json
{
    "UNIQUEID": "45400",
    "COD_OPERACAO": 45400,
    "CREDOR": "CARTOS SCD SA",
    "DOCUMENTO": "03262941395",
    "NOME_TITULAR_CONTA": "DAYANE DA SILVA ALVES",
    "SOLICITADO": 3583.53,
    "VALOR_LIBERADO": 3000,
    "DATA_DA_SOLICITACAO": "2026-11-04T00:00:00",
    "DATA_DO_PRIMEIRO_VENCIMENTO": "2027-01-05T00:00:00",
    "DATA_DO_ULTIMO_VENCIMENTO": "2027-10-05T00:00:00",
    "TAC": 499.99,
    "IOF": 83.54,
    "TAXA_AM": 8.5,
    "CET_AM": 11.8,
    "CNPJ_CESSIONARIO": "44619046000169",
    "VLR_CESSAO": 3619.37
}


O JSON original é preservado na base histórica.

O gerador não precisa de uma tabela adicional para cada campo do JSON, pois os dados são interpretados durante o processamento.

Isso permite manter a estrutura original da operação disponível para regras futuras e ampliações do relatório.

3.1. Dados utilizados
Informação	Origem
Documento do cliente	dados.DOCUMENTO
Contrato	dados.COD_OPERACAO
Empresa	dados.EMPRESA
Data da concessão	dados.DATA_DA_SOLICITACAO
Valor da concessão	dados.SOLICITADO
Data da cessão	operacoes.data_cessao
Valor da cessão	dados.VLR_CESSAO
CNPJ do cessionário	dados.CNPJ_CESSIONARIO
Nome do cessionário	dados.NOME_CESSIONARIO
Primeiro vencimento	dados.DATA_DO_PRIMEIRO_VENCIMENTO
Último vencimento	dados.DATA_DO_ULTIMO_VENCIMENTO
4. Regras de negócio

Esta é a camada mais importante da funcionalidade.

O relatório não trabalha simplesmente com operações cuja data de cessão esteja dentro do período.

Ele identifica eventos financeiros independentes.

4.1. Concessão — entrada

Uma concessão é identificada quando:

DATA_DA_SOLICITACAO estiver dentro do período informado.

A concessão representa a entrada da operação na carteira.

O registro utiliza:

acaoConcessao = 1 no CSV.
concessoes[].acao = 1 no JSON.
Data da solicitação.
Valor solicitado.
4.2. Cessão — saída

Uma cessão é identificada quando:

data_cessao estiver dentro do período informado.

A cessão representa a saída da operação da carteira.

O registro utiliza:

acaoCessao = 1 no CSV.
cessoes[].acao = 1 no JSON.
Data da cessão.
Código do cessionário.
Valor da cessão.
4.3. Independência dos eventos

Concessão e cessão são eventos independentes.

A ocorrência de um não impede a ocorrência do outro.

Concessão no período	Cessão no período	Resultado
Sim	Sim	Envia entrada e saída
Sim	Não	Envia somente entrada
Não	Sim	Envia somente saída
Não	Não	Não envia a operação

Essa regra é essencial para evitar perda de movimentações quando a entrada e a saída acontecem em períodos diferentes.

4.4. Saldo devedor

O saldo devedor representa o valor que permanece na carteira.

A regra operacional estabelecida é:

Situação	Saldo devedor
Somente concessão	Valor da concessão
Concessão e cessão no mesmo dia	Zero
Somente cessão	Zero
Concessão e cessão em datas diferentes, ambas no período	Zero

A interpretação é:

O valor entrou na carteira por meio da concessão.
Enquanto não ocorrer a cessão, permanece como saldo devedor.
Quando ocorre a cessão, o valor deixa de permanecer na carteira.

O saldo não deve ser confundido com o valor original da operação ou com o valor da cessão.

5. Consulta das operações

A função buscar_operacoes_3044() recebe:

Sessão SQLAlchemy.
Data inicial.
Data final.

Primeiramente, consulta a tabela operacoes, desconsiderando registros cancelados.

A consulta utiliza:

sql
SELECT
    chave,
    data_cessao,
    cessao,
    empresa,
    operacao_id,
    valor_cessao,
    valor_liberado,
    tac,
    iof,
    fee,
    custo,
    agio,
    dados,
    cancelado
FROM operacoes
WHERE COALESCE(cancelado, 0) = 0


Após a consulta, cada registro passa por um processo de interpretação.

O campo dados é convertido de JSON para dicionário Python quando necessário.

As datas são normalizadas para o tipo date.

A função calcula duas condições:

python
tem_concessao = (
    data_solicitacao is not None
    and data_inicio <= data_solicitacao <= data_fim
)

tem_cessao = (
    data_cessao is not None
    and data_inicio <= data_cessao <= data_fim
)


Essas condições são avaliadas separadamente.

Operações sem nenhum evento no período são descartadas.

As demais são devolvidas com os indicadores:

python
operacao["tem_concessao"] = tem_concessao
operacao["tem_cessao"] = tem_cessao


Esses indicadores orientam as etapas seguintes.

6. Regras de transformação e normalização
6.1. CPF e CNPJ

O documento é normalizado removendo caracteres não numéricos.

A identificação considera:

CPF: 11 dígitos.
CNPJ: utilização dos 8 primeiros dígitos como raiz.

Documentos com zeros à esquerda devem preservar esses zeros.

A identificação do tipo de pessoa ocorre pela quantidade de dígitos:

Tipo	Código Tp_p
Pessoa Física	1
Pessoa Jurídica	2
6.2. Modalidade

A modalidade é identificada conforme a empresa de origem.

Existe um dicionário de correspondência entre empresas e códigos regulatórios.

Para pessoa jurídica, a modalidade é identificada pela diferença entre as datas do primeiro e último vencimento:

Até 365 dias: modalidade 0215.
Acima de 365 dias: modalidade 0216.

Para pessoa física, é utilizada a correspondência configurada no dicionário MOD.

6.3. Cessionário

A identificação do cessionário prioriza o CNPJ presente no JSON original.

Quando não existe CNPJ direto, o código tenta identificar a instituição pelo nome do cessionário utilizando o dicionário CNPJ.

O resultado é normalizado para a raiz de oito dígitos.

6.4. IPOC

O IPOC é montado por concatenação dos seguintes componentes:

text
CNPJ_IF
+
MODALIDADE
+
TIPO_PESSOA
+
DOCUMENTO
+
CONTRATO


A função montar_ipoc() também realiza validações:

Documento com 8 ou 11 dígitos.
Modalidade com exatamente 4 dígitos.
Contrato com limite de 40 caracteres.
Presença dos componentes obrigatórios.
6.5. Valores monetários

A implementação utiliza Decimal para conversão e arredondamento monetário.

O arredondamento utiliza:

python
ROUND_HALF_UP


Os valores são normalizados para duas casas decimais.

Essa abordagem evita depender diretamente da precisão binária de números de ponto flutuante durante o cálculo financeiro.

7. Montagem do CSV

O CSV possui finalidade operacional e de conferência.

Ele apresenta os campos em formato tabular, sem exigir que o usuário interprete o JSON original.

A estrutura contempla:

text
CPF/CNPJ Raiz
Contrato
Mod
Tp_p
acao
ipoc
saldoDevedor
dataSaldoDevedor
atraso
acaoConcessao
dataConcessao
valorConcessao
acaoCessao
dataCessao
cdCessionario
valorCessao


Os eventos ausentes permanecem vazios.

Por exemplo, uma operação que possui somente cessão não recebe informações de concessão.

O CSV é uma representação simplificada dos registros e não substitui o JSON regulatório.

8. Montagem do JSON regulatório

O JSON possui a estrutura hierárquica exigida pelo layout definido para o processo.

Exemplo:

json
{
    "cnpjIF": "00000000",
    "dataHoraRemessa": "2026-12-21 14:00:00",
    "envia3050": "N",
    "operacoes": [
        {
            "acao": 1,
            "ipoc": "000000000000000000000000000000000000000000000000",
            "saldoDevedor": 15000.00,
            "dataSaldoDevedor": "2026-12-16",
            "atraso": "N",
            "concessoes": [
                {
                    "acao": 1,
                    "data": "2026-12-16",
                    "valor": 15000.00
                }
            ],
            "cessoes": [
                {
                    "acao": 1,
                    "data": "2026-12-20",
                    "cdCessionario": "00000000",
                    "valor": 15000.00
                }
            ]
        }
    ]
}

8.1. Estrutura condicional

Nem todos os campos são enviados obrigatoriamente em todas as operações.

Regras:

Sem concessão: não enviar concessoes.
Sem cessão: não enviar cessoes.
envia3050 permanece sempre como "N".
class3050 não é enviado.
Operação com ação 2: enviar somente acao e ipoc.

Essa estrutura condicional evita a inclusão de eventos inexistentes no período.

9. Tratamento de erros

A montagem das operações possui tratamento individualizado de exceções.

O objetivo é impedir que uma operação com dados inconsistentes interrompa automaticamente o processamento de todas as demais.

A estrutura de processamento retorna:

python
linhas, erros


Cada erro pode identificar:

ID da operação.
Descrição do problema.

Exemplos de situações que podem gerar erros:

Documento ausente ou inválido.
Contrato não informado.
Modalidade não identificada.
Cessionário não identificado.
Valor monetário inválido.
Dados insuficientes para montar o IPOC.

O processamento também desconsidera registros com JSON inválido ou datas que não podem ser interpretadas durante a busca.

A quantidade de operações encontradas e a quantidade efetivamente montada são disponibilizadas separadamente.

10. Exportação e organização dos arquivos

A exportação é realizada pelo router relatorio_3044.py.

Cada execução recebe um identificador baseado em data e hora:

python
identificador = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)


Isso permite gerar nomes distintos para cada execução.

São criados:

text
CADOC_3044_YYYYMMDD_HHMMSS_FFFFFF.json

CADOC_3044_YYYYMMDD_HHMMSS_FFFFFF.csv

CADOC_3044_YYYYMMDD_HHMMSS_FFFFFF.zip


Os arquivos são armazenados em:

text
exports/3044/


Após a exportação, os dois documentos são adicionados ao ZIP utilizando:

python
zipfile.ZipFile(
    caminho_zip,
    "w",
    compression=zipfile.ZIP_DEFLATED
)


O resultado é um único pacote para download.

11. API e fluxo HTTP

A funcionalidade é disponibilizada pelo router:

python
router = APIRouter(
    prefix="/relatorio-3044",
    tags=["Relatório CADOC 3044"]
)

11.1. Gerar relatório

Endpoint:

http
POST /relatorio-3044/gerar


Parâmetros:

text
data_inicio: date
data_fim: date


A rota valida o período e executa as etapas:

Consulta das operações.
Identificação dos eventos.
Geração do JSON.
Geração do CSV.
Exportação dos arquivos.
Compactação em ZIP.
Retorno dos dados da execução.

A resposta contém:

json
{
    "sucesso": true,
    "mensagem": "Relatório CADOC 3044 gerado.",
    "total_encontradas": 100,
    "total_json": 98,
    "total_csv": 98,
    "erros_json": [],
    "erros_csv": [],
    "arquivo_json": "CADOC_3044_arquivo.json",
    "arquivo_csv": "CADOC_3044_arquivo.csv",
    "arquivo_zip": "CADOC_3044_arquivo.zip",
    "download": "/relatorio-3044/download/CADOC_3044_arquivo.zip"
}


Os números são ilustrativos.

11.2. Download

Endpoint:

http
GET /relatorio-3044/download/{nome_arquivo}


A rota verifica:

Se o nome recebido não contém caminhos relativos ou absolutos.
Se o arquivo existe.
Se o caminho corresponde a um arquivo válido.

O documento é disponibilizado por FileResponse.

12. Técnicas de engenharia e integridade
12.1. Separação de responsabilidades

A implementação utiliza separação entre consulta, processamento, geração e exposição HTTP.

Isso reduz o acoplamento entre as camadas e permite modificar uma etapa sem precisar reescrever toda a funcionalidade.

Por exemplo:

Uma alteração na consulta não exige modificar o HTML.
Uma alteração no layout JSON não exige modificar a conexão com o banco.
Uma alteração na interface não exige reimplementar as regras financeiras.
12.2. Independência dos eventos

A concessão e a cessão são processadas separadamente.

Essa decisão evita que a seleção das operações dependa exclusivamente da data de cessão.

Também permite representar corretamente operações cuja concessão aconteceu em um período e cuja cessão ocorreu em outro.

12.3. Imutabilidade do dado original

O JSON original é utilizado como fonte de dados, sem necessidade de modificar o registro armazenado para produzir o relatório.

As transformações são realizadas em memória.

Isso preserva a rastreabilidade em relação aos dados recebidos na importação.

12.4. Precisão monetária

A utilização de Decimal e ROUND_HALF_UP reduz problemas associados à representação binária de valores monetários.

É especialmente importante em processos financeiros nos quais diferenças de arredondamento podem gerar divergências entre arquivos.

12.5. Isolamento das conexões

O uso de sessões distintas para o banco principal e o banco histórico evita misturar responsabilidades e consultar tabelas em bases incorretas.

O CADOC 3044 consulta o histórico de operações, enquanto a autenticação continua utilizando a base principal.

12.6. Atomicidade: situação atual e evolução

É importante diferenciar a atomicidade transacional do banco de dados da atomicidade da geração dos arquivos.

Atomicidade de banco de dados:

A consulta do relatório não realiza alterações nas operações históricas. Portanto, não existe uma transação de escrita sobre os registros operacionais durante a geração.

Atomicidade de arquivos:

Na implementação atual, os arquivos são exportados individualmente e depois compactados.

Isso não representa uma garantia completa de atomicidade: se ocorrer uma falha entre as etapas, poderão permanecer arquivos parciais ou incompletos no diretório de exportação.

Para uma evolução de nível produtivo, recomenda-se:

Gerar todos os documentos em um diretório temporário exclusivo da execução.
Validar a integridade do JSON e do CSV.
Confirmar a existência e a integridade dos dois arquivos.
Criar o ZIP somente após as validações.
Publicar o ZIP no diretório definitivo por meio de renomeação atômica no mesmo sistema de arquivos.
Remover os arquivos temporários em caso de falha.

Assim, o download somente disponibilizaria pacotes cuja geração tenha sido concluída.

Essa garantia ainda precisa ser implementada e validada.

12.7. Idempotência

O processamento é de leitura e geração de documentos.

Não existe alteração dos registros históricos durante a execução.

Entretanto, cada execução gera arquivos com identificadores diferentes. Portanto, a operação não é idempotente no sentido de produzir necessariamente o mesmo identificador ou o mesmo artefato físico.

Para uma evolução futura, pode ser implementado um identificador de execução baseado no período, versão das regras e parâmetros do relatório.

12.8. Tratamento de falhas

O sistema diferencia:

Erros de validação do período.
Erros individuais de montagem de operações.
Erros gerais de execução.
Erros de acesso aos arquivos.

A intenção é preservar o processamento das operações válidas sem ocultar inconsistências nas operações rejeitadas.

13. Segurança e integridade operacional

Alguns cuidados já estão contemplados na implementação:

Separação das conexões de banco.
Utilização de SQLAlchemy para acesso aos dados.
Validação do período informado.
Validação do nome do arquivo no endpoint de download.
Tratamento de registros cancelados.
Preservação do JSON original.
Identificação única dos arquivos gerados.

Pontos que devem ser verificados antes da liberação definitiva:

Autenticação e autorização nas rotas de geração e download.
Limpeza periódica dos arquivos exportados.
Controle de acesso ao diretório exports/3044.
Limitação de volume de operações por execução.
Registro de auditoria das gerações.
Proteção contra downloads de arquivos pertencentes a outras execuções ou usuários, caso haja isolamento por usuário.

A existência de um endpoint de download não deve ser considerada, isoladamente, uma garantia de controle de acesso.

14. Plano de validação em QA

A validação deve contemplar principalmente as regras de negócio e a conformidade estrutural dos documentos.

14.1. Seleção de operações
Operação com solicitação dentro do período.
Operação com cessão dentro do período.
Operação com ambos os eventos dentro do período.
Operação com somente concessão.
Operação com somente cessão.
Operação sem eventos no período.
Operação cancelada.
Operação com JSON inválido.
Operação sem data de solicitação.
Operação sem data de cessão.
14.2. Saldo devedor
Somente concessão: saldo igual ao valor concedido.
Concessão e cessão no mesmo dia: saldo zero.
Somente cessão: saldo zero.
Concessão e cessão em datas diferentes, ambas no período: saldo zero.
14.3. Identificação regulatória
CPF com 11 dígitos.
CPF com zeros à esquerda.
CNPJ com identificação da raiz.
Modalidade de pessoa física.
Modalidade de pessoa jurídica.
Identificação do cessionário pelo CNPJ.
Identificação do cessionário pelo nome.
Montagem e validação do IPOC.
14.4. JSON
Estrutura principal válida.
envia3050 sempre igual a "N".
Campo concessoes omitido quando não houver concessão.
Campo cessoes omitido quando não houver cessão.
Campo class3050 não enviado.
Operação com ação 2 contendo somente acao e ipoc.
Datas no formato AAAA-MM-DD.
Valores monetários com precisão adequada.
14.5. CSV e exportação
Correspondência entre operações do JSON e CSV.
Colunas na ordem esperada.
Campos ausentes corretamente vazios.
ZIP contendo JSON e CSV.
Arquivos com nomes únicos.
Download funcional.
Tratamento de falhas durante a exportação.
15. Pontos de evolução arquitetural

A funcionalidade foi construída com separação de responsabilidades e regras independentes, permitindo futuras evoluções.

Recomendações:

1. Histórico de gerações

Criar uma tabela específica para registrar:

Usuário responsável.
Período solicitado.
Data e hora da execução.
Quantidade de operações encontradas.
Quantidade de registros gerados.
Quantidade de erros.
Identificação dos arquivos.

2. Versionamento das regras

Registrar a versão do gerador utilizada em cada execução.

Isso facilita auditorias e comparações quando houver alterações no layout ou nas regras regulatórias.

3. Validação de esquema JSON

Implementar validação automática por meio de um schema, garantindo que os documentos respeitem os tipos e campos esperados.

4. Publicação atômica dos arquivos

Implementar o fluxo temporário de geração, validação e publicação definitiva descrito anteriormente.

5. Processamento escalável

Caso o volume de operações aumente significativamente, avaliar leitura em lotes e processamento incremental, evitando carregar todo o conjunto de dados simultaneamente na memória.

6. Auditoria

Registrar eventos de geração, falhas e downloads para garantir rastreabilidade operacional.

16. Considerações finais

O CADOC 3044 representa uma funcionalidade de processamento regulatório, e não apenas um exportador de dados.

Sua principal complexidade está na interpretação temporal dos eventos financeiros e na correta representação da movimentação da carteira.

A arquitetura implementada permite:

Consultar a base histórica sem interferir nos dados originais.
Interpretar o JSON original das operações.
Identificar concessões e cessões de maneira independente.
Aplicar regras de saldo devedor.
Normalizar documentos, modalidades e cessionários.
Construir o identificador IPOC.
Gerar documentos em formatos distintos para finalidades regulatórias e operacionais.
Disponibilizar os resultados em um pacote único.

A separação entre consulta, regras de negócio, montagem dos documentos e interface permite evoluir o módulo sem comprometer a estrutura geral do OP-Funnel.

Status técnico: implementação desenvolvida. A validação formal das regras, dos arquivos gerados e dos cenários de exceção deverá ser realizada pelo time de QA antes da homologação e disponibilização definitiva em produção.