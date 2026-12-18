
document.addEventListener("DOMContentLoaded", () => {

    "use strict";

    // =====================================================
    // CONFIGURAÇÕES
    // =====================================================

    const API_URL = "/api/iof";

    // =====================================================
    // ELEMENTOS DO DOM
    // =====================================================

    const elements = {

        dataInicio:
            document.getElementById("dataInicio"),

        dataFim:
            document.getElementById("dataFim"),

        btnAplicar:
            document.getElementById("aplicarFiltros"),

        btnLimpar:
            document.getElementById("limparFiltros"),

        btnExportar:
            document.getElementById("exportarExcel"),

        loading:
            document.getElementById("loadingIOF"),

        resultados:
            document.getElementById("resultadosIOF"),

        empty:
            document.getElementById("iofVazio"),

        tabelaDetalhada:
            document.getElementById("tabelaIOFBody"),

        tabelaConsolidada:
            document.getElementById("tabelaConsolidadoBody"),

        totalCessoes:
            document.getElementById("totalCessoes"),

        totalTitulos:
            document.getElementById("totalTitulos"),

        totalIOF:
            document.getElementById("totalIOF"),

        periodoExibido:
            document.getElementById("periodoExibido")

    };


    // =====================================================
    // ESTADO DA APLICAÇÃO
    // =====================================================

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

        const numero = Number(valor || 0) / 100;

        return numero.toLocaleString("pt-BR", {

            style: "currency",

            currency: "BRL"

        });

    }


    function formatarData(data) {

        if (!data) return "-";

        const valor = String(data).substring(0, 10);

        const partes = valor.split("-");

        if (partes.length !== 3) return valor;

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

            return;

        }

        console.info(`[${tipo.toUpperCase()}] ${mensagem}`);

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

            elements.btnExportar.disabled = ativo;

        }

    }


    function exibirVazio(ativo) {

        if (elements.empty) {

            elements.empty.hidden = !ativo;

        }

    }


    // =====================================================
    // VALIDAÇÃO DO PERÍODO
    // =====================================================

    function validarFiltros() {

        const inicio = state.dataInicio;

        const fim = state.dataFim;

        if (!inicio || !fim) {

            notificar(
                "Informe a data inicial e a data final.",
                "warning"
            );

            return false;

        }

        if (inicio > fim) {

            notificar(
                "A data inicial não pode ser maior que a final.",
                "warning"
            );

            return false;

        }

        return true;

    }


    // =====================================================
    // REQUISIÇÕES HTTP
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


    // =====================================================
    // CONSTRUÇÃO DA QUERY
    // =====================================================

    function construirQuery() {

        const params = new URLSearchParams({

            data_inicio: state.dataInicio,

            data_fim: state.dataFim

        });

        return params.toString();

    }


    // =====================================================
    // CARREGAMENTO DO RELATÓRIO
    // =====================================================

    async function carregarRelatorio() {

        if (state.loading) return;

        if (!validarFiltros()) return;

        exibirLoading(true);

        exibirVazio(false);

        try {

            const query = construirQuery();

            const resposta = await requisicao(
                `${API_URL}?${query}`
            );

            const dados = await resposta.json();

            if (!dados || typeof dados !== "object") {

                throw new Error(
                    "A API retornou uma resposta inválida."
                );

            }

            state.relatorio = dados;

            renderizarRelatorio(dados);

            if (!dados.detalhado?.length) {

                exibirVazio(true);

            }

        } catch (erro) {

            console.error(
                "Erro ao carregar relatório IOF:",
                erro
            );

            notificar(erro.message, "error");

        } finally {

            exibirLoading(false);

        }

    }


    // =====================================================
    // RENDERIZAÇÃO DO RELATÓRIO
    // =====================================================

    function renderizarRelatorio(dados) {

        renderizarTabelaDetalhada(dados.detalhado || []);

        renderizarTabelaConsolidada(dados.consolidado || []);

        renderizarTotais(dados.total_geral || {});

        renderizarPeriodo(dados.periodo || {});

    }


    // =====================================================
    // TABELA DETALHADA
    // =====================================================

    function renderizarTabelaDetalhada(registros) {

        if (!elements.tabelaDetalhada) return;

        if (!registros.length) {

            elements.tabelaDetalhada.innerHTML = "";

            return;

        }

        elements.tabelaDetalhada.innerHTML = registros.map(item => `

            <tr>

                <td>
                    ${formatarData(item.data_cessao)}
                </td>

                <td>
                    ${escaparHTML(item.empresa || "-")}
                </td>

                <td>
                    <strong>
                        ${escaparHTML(item.cessao || "-")}
                    </strong>
                </td>

                <td>
                    <span class="iof-quantidade">
                        ${Number(
                            item.quantidade_titulos || 0
                        ).toLocaleString("pt-BR")}
                    </span>
                </td>

                <td class="iof-valor">
                    ${formatarMoeda(item.iof_total)}
                </td>

            </tr>

        `).join("");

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
                    <strong>
                        ${escaparHTML(item.empresa || "-")}
                    </strong>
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
    // TOTAIS GERAIS
    // =====================================================

    function renderizarTotais(totais) {

        if (elements.totalCessoes) {

            elements.totalCessoes.textContent =
                Number(
                    totais.quantidade_cessoes || 0
                ).toLocaleString("pt-BR");

        }

        if (elements.totalTitulos) {

            elements.totalTitulos.textContent =
                Number(
                    totais.quantidade_titulos || 0
                ).toLocaleString("pt-BR");

        }

        if (elements.totalIOF) {

            elements.totalIOF.textContent =
                formatarMoeda(totais.iof_total);

        }

    }


    // =====================================================
    // PERÍODO EXIBIDO
    // =====================================================

    function renderizarPeriodo(periodo) {

        if (!elements.periodoExibido) return;

        elements.periodoExibido.textContent =

            `${formatarData(periodo.data_inicio)} até ` +
            `${formatarData(periodo.data_fim)}`;

    }




    // =====================================================
    // EXPORTAÇÃO EXCEL
    // =====================================================

    async function exportarExcel() {

        if (state.loading) return;

        if (!validarFiltros()) return;

        try {

            if (elements.btnExportar) {

                elements.btnExportar.disabled = true;

            }

            const query = construirQuery();

            const resposta = await fetch(
                `${API_URL}/exportar?${query}`,
                {
                    method: "GET",
                    credentials: "same-origin"
                }
            );

            if (resposta.status === 401) {

                window.location.href = "/";

                throw new Error("Sessão expirada.");

            }

            if (!resposta.ok) {

                let mensagem = "Erro ao exportar relatório.";

                try {

                    const erro = await resposta.json();

                    mensagem = erro.detail || mensagem;

                } catch (_) {}

                throw new Error(mensagem);

            }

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

                elements.btnExportar.disabled = false;

            }

        }

    }


    // =====================================================
    // APLICAR FILTROS
    // =====================================================

    function aplicarFiltros() {

        state.dataInicio =
            elements.dataInicio?.value || "";

        state.dataFim =
            elements.dataFim?.value || "";

        carregarRelatorio();

    }


    // =====================================================
    // LIMPAR FILTROS
    // =====================================================

    function limparFiltros() {

        state.dataInicio = "";

        state.dataFim = "";

        state.relatorio = null;

        if (elements.dataInicio) {

            elements.dataInicio.value = "";

        }

        if (elements.dataFim) {

            elements.dataFim.value = "";

        }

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

        if (elements.periodoExibido) {

            elements.periodoExibido.textContent = "-";

        }

        exibirVazio(false);

        notificar(
            "Filtros limpos.",
            "info"
        );

    }


    // =====================================================
    // EVENTOS — BOTÃO APLICAR
    // =====================================================

    elements.btnAplicar?.addEventListener(
        "click",
        aplicarFiltros
    );


    // =====================================================
    // EVENTOS — BOTÃO LIMPAR
    // =====================================================

    elements.btnLimpar?.addEventListener(
        "click",
        limparFiltros
    );


    // =====================================================
    // EVENTOS — EXPORTAR EXCEL
    // =====================================================

    elements.btnExportar?.addEventListener(
        "click",
        exportarExcel
    );


    // =====================================================
    // EVENTOS — ENTER NOS FILTROS
    // =====================================================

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
    // EXPOSIÇÃO PARA DEBUG
    // =====================================================

    window.IOFApp = {

        recarregar: carregarRelatorio,

        aplicarFiltros,

        limparFiltros,

        exportarExcel,

        obterEstado: () => ({ ...state })

    };


    // =====================================================
    // EXECUÇÃO
    // =====================================================

    inicializar();


});
