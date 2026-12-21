
/* ============================================================
   OP-FUNNEL — CADOC 3044
   BLOCO 1 — ELEMENTOS E FUNÇÕES AUXILIARES
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {

    // ========================================================
    // ELEMENTOS
    // ========================================================

    const form = document.getElementById("formRelatorio3044");

    const dataInicio = document.getElementById("dataInicio");
    const dataFim = document.getElementById("dataFim");

    const btnGerar = document.getElementById("btnGerar3044");

    const resultado = document.getElementById("resultado3044");
    const loading = document.getElementById("loading3044");
    const mensagem = document.getElementById("mensagem3044");

    const periodoResultado = document.getElementById("periodoResultado");
    const statusResultado = document.getElementById("statusResultado");

    const totalOperacoes = document.getElementById("totalOperacoes");
    const totalConcessoes = document.getElementById("totalConcessoes");
    const totalCessoes = document.getElementById("totalCessoes");
    const totalErros = document.getElementById("totalErros");

    const listaErros = document.getElementById("listaErros");
    const erros3044 = document.getElementById("erros3044");

    const baixarCsv = document.getElementById("baixarCsv3044");
    const baixarJson = document.getElementById("baixarJson3044");

    // ========================================================
    // ESTADO
    // ========================================================

    let arquivoGerado = null;

    // ========================================================
    // FORMATAÇÃO DE DATA
    // ========================================================

    function formatarData(data) {

        if (!data) return "";

        const partes = data.split("-");

        if (partes.length !== 3) return data;

        return `${partes[2]}/${partes[1]}/${partes[0]}`;
    }

    // ========================================================
    // MENSAGENS
    // ========================================================

    function mostrarMensagem(texto, tipo = "error") {

        mensagem.textContent = texto;

        mensagem.className = `report-message ${tipo}`;

        mensagem.hidden = false;
    }

    function limparMensagem() {

        mensagem.textContent = "";

        mensagem.hidden = true;

        mensagem.className = "report-message";
    }

    // ========================================================
    // ESTADO DE CARREGAMENTO
    // ========================================================

    function definirCarregamento(ativo) {

        loading.hidden = !ativo;

        btnGerar.disabled = ativo;

        btnGerar.innerHTML = ativo
            ? "<span>↻</span> Processando..."
            : "<span>↻</span> Gerar relatório";
    }

    // ========================================================
    // LIMPAR RESULTADO ANTERIOR
    // ========================================================

    function limparResultado() {

        resultado.hidden = true;

        listaErros.hidden = true;

        erros3044.innerHTML = "";

        arquivoGerado = null;

        baixarCsv.disabled = true;
        baixarJson.disabled = true;
    }

    // ========================================================
    // VALIDAÇÃO DO PERÍODO
    // ========================================================

    function validarPeriodo() {

        const inicio = dataInicio.value;
        const fim = dataFim.value;

        if (!inicio || !fim) {

            mostrarMensagem(
                "Informe a data inicial e a data final."
            );

            return false;
        }

        if (inicio > fim) {

            mostrarMensagem(
                "A data inicial não pode ser posterior à data final."
            );

            return false;
        }

        return true;
    }


    // ========================================================
    // GERAR RELATÓRIO
    // ========================================================

    async function gerarRelatorio() {

        if (!validarPeriodo()) return;

        limparMensagem();
        limparResultado();

        definirCarregamento(true);

        try {

            const parametros = new URLSearchParams({
                data_inicio: dataInicio.value,
                data_fim: dataFim.value
            });

            const resposta = await fetch(
                `/relatorio-3044/gerar?${parametros.toString()}`,
                {
                    method: "POST",
                    headers: {
                        "Accept": "application/json"
                    }
                }
            );

            const dados = await resposta.json();

            if (!resposta.ok) {

                throw new Error(
                    dados.detail || "Erro ao gerar relatório."
                );
            }

            if (!dados.sucesso) {

                throw new Error(
                    dados.mensagem || "Não foi possível gerar o relatório."
                );
            }

            arquivoGerado = dados.arquivo_zip;

            apresentarResultado(dados);

            mostrarMensagem(
                "Relatório CADOC 3044 gerado com sucesso.",
                "success"
            );

        } catch (erro) {

            console.error("Erro CADOC 3044:", erro);

            mostrarMensagem(
                erro.message || "Erro inesperado ao gerar relatório."
            );

        } finally {

            definirCarregamento(false);
        }
    }

    // ========================================================
    // APRESENTAR RESULTADO
    // ========================================================

    function apresentarResultado(dados) {

        resultado.hidden = false;

        periodoResultado.textContent =
            `Período: ${formatarData(dados.periodo.inicio)} até ${formatarData(dados.periodo.fim)}`;

        totalOperacoes.textContent =
            dados.total_encontradas ?? 0;

        totalConcessoes.textContent =
            dados.total_json ?? 0;

        totalCessoes.textContent =
            dados.total_csv ?? 0;

        const errosJson = dados.erros_json || [];
        const errosCsv = dados.erros_csv || [];

        const quantidadeErros =
            errosJson.length + errosCsv.length;

        totalErros.textContent = quantidadeErros;

        if (quantidadeErros > 0) {

            statusResultado.textContent = "Concluído com ocorrências";

            statusResultado.style.background = "#fff4e5";
            statusResultado.style.color = "#9a6415";
            statusResultado.style.borderColor = "#f0dfbd";

            apresentarErros(errosJson, errosCsv);

        } else {

            statusResultado.textContent = "Concluído";

            statusResultado.style.background = "#eaf5ee";
            statusResultado.style.color = "#287344";
            statusResultado.style.borderColor = "#d3ead9";
        }

        baixarCsv.disabled = false;
        baixarJson.disabled = false;
    }

    // ========================================================
    // APRESENTAR ERROS
    // ========================================================

    function apresentarErros(errosJson, errosCsv) {

        const erros = [
            ...errosJson.map(erro => ({
                origem: "JSON",
                ...erro
            })),

            ...errosCsv.map(erro => ({
                origem: "CSV",
                ...erro
            }))
        ];

        if (!erros.length) return;

        listaErros.hidden = false;

        erros3044.innerHTML = "";

        erros.forEach(erro => {

            const item = document.createElement("li");

            const identificacao =
                erro.operacao_id || "Operação não identificada";

            const descricao =
                erro.erro || erro.mensagem || "Erro não detalhado";

            item.textContent =
                `[${erro.origem}] ${identificacao}: ${descricao}`;

            erros3044.appendChild(item);
        });
    }


    // ========================================================
    // DOWNLOAD DO ARQUIVO ZIP
    // ========================================================

    async function baixarArquivo() {

        if (!arquivoGerado) {

            mostrarMensagem(
                "Gere o relatório antes de realizar o download."
            );

            return;
        }

        try {

            const url =
                `/relatorio-3044/download/${encodeURIComponent(arquivoGerado)}`;

            const resposta = await fetch(url);

            if (!resposta.ok) {

                let detalhe = "Erro ao baixar os arquivos.";

                try {
                    const dados = await resposta.json();
                    detalhe = dados.detail || detalhe;
                } catch (_) {}

                throw new Error(detalhe);
            }

            const blob = await resposta.blob();

            const urlTemporaria = URL.createObjectURL(blob);

            const link = document.createElement("a");

            link.href = urlTemporaria;
            link.download = arquivoGerado;

            document.body.appendChild(link);

            link.click();

            link.remove();

            URL.revokeObjectURL(urlTemporaria);

        } catch (erro) {

            console.error("Erro no download:", erro);

            mostrarMensagem(
                erro.message || "Não foi possível baixar os arquivos."
            );
        }
    }

    // ========================================================
    // EVENTOS
    // ========================================================

    form.addEventListener("submit", async (evento) => {

        evento.preventDefault();

        await gerarRelatorio();
    });

    baixarCsv.addEventListener("click", baixarArquivo);

    baixarJson.addEventListener("click", baixarArquivo);

    // ========================================================
    // ESTADO INICIAL
    // ========================================================

    limparResultado();

    limparMensagem();

    definirCarregamento(false);

});
