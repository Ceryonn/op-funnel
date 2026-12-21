
document.addEventListener("DOMContentLoaded", () => {

    "use strict";

    const API_URL = "/api/iof";

    const elements = {
        dataInicio: document.getElementById("dataInicio"),
        dataFim: document.getElementById("dataFim"),
        btnAplicar: document.getElementById("aplicarFiltros"),
        btnLimpar: document.getElementById("limparFiltros"),
        btnExportar: document.getElementById("exportarExcel"),
        loading: document.getElementById("loadingIOF"),
        empty: document.getElementById("iofVazio"),
        tabelaDetalhada: document.getElementById("tabelaIOFBody"),
        tabelaConsolidada: document.getElementById("tabelaConsolidadoBody"),
        totalCessoes: document.getElementById("totalCessoes"),
        totalTitulos: document.getElementById("totalTitulos"),
        totalIOF: document.getElementById("totalIOF"),
        totalRegistros: document.getElementById("totalRegistros")
    };

    const state = {
        loading: false,
        dataInicio: "",
        dataFim: "",
        relatorio: null
    };

    // =====================================================
    // UTILITÁRIOS
    // =====================================================

    function formatarMoeda(valor) {

        return (Number(valor || 0) / 100).toLocaleString("pt-BR", {
            style: "currency",
            currency: "BRL"
        });

    }

    function formatarData(data) {

        if (!data) return "-";

        const partes = String(data).substring(0, 10).split("-");

        if (partes.length !== 3) return data;

        return `${partes[2]}/${partes[1]}/${partes[0]}`;

    }

    function escaparHTML(valor) {

        return String(valor ?? "").replace(
            /[&<>"']/g,
            caractere => ({
                "&": "&amp;",
                "<": "&lt;",
                ">": "&gt;",
                '"': "&quot;",
                "'": "&#039;"
            })[caractere]
        );

    }

    function notificar(mensagem, tipo = "info") {

        if (typeof window.showToast === "function") {
            window.showToast(mensagem, tipo);
        } else {
            console.info(`[${tipo.toUpperCase()}] ${mensagem}`);
        }

    }

    function exibirLoading(ativo) {

        state.loading = ativo;

        if (elements.loading) {
            elements.loading.hidden = !ativo;
        }

        if (elements.btnAplicar) {
            elements.btnAplicar.disabled = ativo;
        }

        if (elements.btnExportar) {
            elements.btnExportar.disabled = ativo || !state.relatorio;
        }

    }

    function exibirVazio(ativo) {

        if (elements.empty) {
            elements.empty.hidden = !ativo;
        }

    }

    // =====================================================
    // VALIDAÇÃO
    // =====================================================

    function validarFiltros() {

        if (!state.dataInicio || !state.dataFim) {

            notificar(
                "Informe a data inicial e a data final.",
                "warning"
            );

            return false;

        }

        if (state.dataInicio > state.dataFim) {

            notificar(
                "A data inicial não pode ser maior que a final.",
                "warning"
            );

            return false;

        }

        return true;

    }

    // =====================================================
    // REQUISIÇÕES
    // =====================================================

    async function requisicao(url, opcoes = {}) {

        const resposta = await fetch(url, {
            credentials: "same-origin",
            ...opcoes
        });

        if (resposta.status === 401) {

            window.location.href = "/";
            throw new Error("Sessão expirada.");

        }

        if (!resposta.ok) {

            let mensagem = "Erro ao comunicar com o servidor.";

            try {
                const erro = await resposta.json();
                mensagem = erro.detail || mensagem;
            } catch (_) {}

            throw new Error(mensagem);

        }

        return resposta;

    }

    function construirQuery() {

        return new URLSearchParams({
            data_inicio: state.dataInicio,
            data_fim: state.dataFim
        }).toString();

    }

    // =====================================================
    // CARREGAR RELATÓRIO
    // =====================================================

    async function carregarRelatorio() {

        if (state.loading || !validarFiltros()) return;

        exibirLoading(true);
        exibirVazio(false);

        try {

            const resposta = await requisicao(
                `${API_URL}?${construirQuery()}`
            );

            const dados = await resposta.json();

            if (!dados || !Array.isArray(dados.detalhado)) {
                throw new Error("Resposta inválida da API de IOF.");
            }

            state.relatorio = dados;

            renderizarRelatorio(dados);

            exibirVazio(!dados.detalhado.length);

            if (elements.btnExportar) {
                elements.btnExportar.disabled = !dados.detalhado.length;
            }

        } catch (erro) {

            console.error("Erro ao carregar IOF:", erro);

            state.relatorio = null;

            notificar(erro.message, "error");

        } finally {

            exibirLoading(false);

        }

    }

    // =====================================================
    // RENDERIZAÇÃO GERAL
    // =====================================================

    function renderizarRelatorio(dados) {

        renderizarTabelaDetalhada(dados.detalhado || []);

        renderizarTabelaConsolidada(dados.consolidado || []);

        renderizarTotais(dados.total_geral || {});

    }

    // =====================================================
    // TABELA DETALHADA - 7 COLUNAS
    // =====================================================

    function renderizarTabelaDetalhada(registros) {

        if (!elements.tabelaDetalhada) return;

        if (elements.totalRegistros) {
            elements.totalRegistros.textContent =
                registros.length.toLocaleString("pt-BR");
        }

        if (!registros.length) {
            elements.tabelaDetalhada.innerHTML = "";
            return;
        }

        elements.tabelaDetalhada.innerHTML = registros.map(item => {

            const cancelado = item.tipo_lancamento === "CANCELADOS";

            const classe = cancelado
                ? "iof-lancamento-cancelado"
                : "iof-lancamento-ativo";

            const situacao = cancelado
                ? `<span class="iof-status-cancelado">CANCELADO</span>`
                : `<span class="iof-status-ativo">CESSÃO</span>`;

            return `
                <tr class="${classe}">

                    <td>
                        ${formatarData(item.data_cessao)}
                    </td>

                    <td>
                        ${escaparHTML(item.empresa || "-")}
                    </td>

                    <td>
                        <strong>${escaparHTML(item.cessao || "-")}</strong>
                    </td>

                    <td>
                        ${situacao}
                    </td>

                    <td>
                        ${escaparHTML(item.tipo_pessoa || "-")}
                    </td>

                    <td>
                        ${Number(
                            item.quantidade_titulos || 0
                        ).toLocaleString("pt-BR")}
                    </td>

                    <td class="iof-valor ${cancelado ? "iof-valor-cancelado" : ""}">
                        ${formatarMoeda(item.iof_total)}
                    </td>

                </tr>
            `;

        }).join("");

    }

    // =====================================================
    // TABELA CONSOLIDADA
    // =====================================================

    function renderizarTabelaConsolidada(registros) {

        if (!elements.tabelaConsolidada) return;

        if (!registros.length) {
            elements.tabelaConsolidada.innerHTML = "";
            return;
        }

        elements.tabelaConsolidada.innerHTML = registros.map(item => `

            <tr>

                <td>
                    <strong>${escaparHTML(item.empresa || "-")}</strong>
                </td>

                <td>
                    ${escaparHTML(item.tipo_pessoa || "-")}
                </td>

                <td>
                    ${Number(
                        item.quantidade_cessoes || 0
                    ).toLocaleString("pt-BR")}
                </td>

                <td>
                    ${Number(
                        item.quantidade_titulos || 0
                    ).toLocaleString("pt-BR")}
                </td>

                <td class="iof-valor">
                    ${formatarMoeda(item.iof_total)}
                </td>

            </tr>

        `).join("");

    }

    // =====================================================
    // INDICADORES
    // =====================================================

    function renderizarTotais(totais) {

        if (elements.totalCessoes) {

            elements.totalCessoes.textContent =
                Number(totais.quantidade_cessoes || 0)
                    .toLocaleString("pt-BR");

        }

        if (elements.totalTitulos) {

            elements.totalTitulos.textContent =
                Number(totais.quantidade_titulos || 0)
                    .toLocaleString("pt-BR");

        }

        if (elements.totalIOF) {

            elements.totalIOF.textContent =
                formatarMoeda(totais.iof_total);

        }

    }

    // =====================================================
    // APLICAR FILTROS
    // =====================================================

    function aplicarFiltros() {

        state.dataInicio = elements.dataInicio?.value || "";
        state.dataFim = elements.dataFim?.value || "";

        carregarRelatorio();

    }

    // =====================================================
    // LIMPAR FILTROS
    // =====================================================

    function limparFiltros() {

        state.dataInicio = "";
        state.dataFim = "";
        state.relatorio = null;

        if (elements.dataInicio) elements.dataInicio.value = "";
        if (elements.dataFim) elements.dataFim.value = "";

        if (elements.tabelaDetalhada) {
            elements.tabelaDetalhada.innerHTML = "";
        }

        if (elements.tabelaConsolidada) {
            elements.tabelaConsolidada.innerHTML = "";
        }

        if (elements.totalCessoes) {
            elements.totalCessoes.textContent = "0";
        }

        if (elements.totalTitulos) {
            elements.totalTitulos.textContent = "0";
        }

        if (elements.totalIOF) {
            elements.totalIOF.textContent = formatarMoeda(0);
        }

        if (elements.totalRegistros) {
            elements.totalRegistros.textContent = "0";
        }

        if (elements.btnExportar) {
            elements.btnExportar.disabled = true;
        }

        exibirVazio(false);

        notificar("Filtros limpos.", "info");

    }



    // =====================================================
    // EXPORTAÇÃO EXCEL
    // =====================================================

    async function exportarExcel() {

        if (state.loading || !state.relatorio) return;

        if (!validarFiltros()) return;

        try {

            if (elements.btnExportar) {
                elements.btnExportar.disabled = true;
            }

            const resposta = await requisicao(
                `${API_URL}/exportar?${construirQuery()}`
            );

            const blob = await resposta.blob();

            const url = URL.createObjectURL(blob);

            const link = document.createElement("a");

            link.href = url;

            link.download =
                `relatorio_iof_${state.dataInicio}_${state.dataFim}.xlsx`;

            document.body.appendChild(link);

            link.click();

            link.remove();

            URL.revokeObjectURL(url);

            notificar(
                "Relatório exportado com sucesso.",
                "success"
            );

        } catch (erro) {

            console.error("Erro ao exportar Excel:", erro);

            notificar(erro.message, "error");

        } finally {

            if (elements.btnExportar) {
                elements.btnExportar.disabled = !state.relatorio;
            }

        }

    }

    // =====================================================
    // EVENTOS
    // =====================================================

    elements.btnAplicar?.addEventListener(
        "click",
        aplicarFiltros
    );

    elements.btnLimpar?.addEventListener(
        "click",
        limparFiltros
    );

    elements.btnExportar?.addEventListener(
        "click",
        exportarExcel
    );

    [
        elements.dataInicio,
        elements.dataFim
    ].forEach(campo => {

        campo?.addEventListener("keydown", evento => {

            if (evento.key === "Enter") {
                evento.preventDefault();
                aplicarFiltros();
            }

        });

    });

    // =====================================================
    // INICIALIZAÇÃO
    // =====================================================

    async function inicializar() {

        const hoje = new Date();

        const primeiroDia = new Date(
            hoje.getFullYear(),
            hoje.getMonth(),
            1
        );

        function dataLocalISO(data) {

            const ano = data.getFullYear();

            const mes = String(
                data.getMonth() + 1
            ).padStart(2, "0");

            const dia = String(
                data.getDate()
            ).padStart(2, "0");

            return `${ano}-${mes}-${dia}`;

        }

        state.dataInicio = dataLocalISO(primeiroDia);
        state.dataFim = dataLocalISO(hoje);

        if (elements.dataInicio) {
            elements.dataInicio.value = state.dataInicio;
        }

        if (elements.dataFim) {
            elements.dataFim.value = state.dataFim;
        }

        await carregarRelatorio();

    }

    // =====================================================
    // DEBUG
    // =====================================================

    window.IOFApp = {

        recarregar: carregarRelatorio,

        aplicarFiltros,

        limparFiltros,

        exportarExcel,

        obterEstado: () => ({ ...state })

    };

    inicializar();

});

