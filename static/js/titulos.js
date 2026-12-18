
document.addEventListener("DOMContentLoaded", () => {

    "use strict";

    // =====================================================
    // CONFIGURAÇÕES
    // =====================================================

    const API_URL = "/api/titulos";
    const API_EXPORT_URL = "/api/titulos/exportar";

    const DEFAULT_PAGE_SIZE = 50;
    const DEBOUNCE_DELAY = 350;

    // =====================================================
    // ELEMENTOS DO DOM
    // =====================================================

    const elements = {

        search: document.getElementById("searchTitulos"),
        empresa: document.getElementById("filtroEmpresa"),
        cessao: document.getElementById("filtroCessao"),

        dataSolicitacaoInicio:
            document.getElementById("dataSolicitacaoInicio"),

        dataSolicitacaoFim:
            document.getElementById("dataSolicitacaoFim"),

        dataCessaoInicio:
            document.getElementById("dataCessaoInicio"),

        dataCessaoFim:
            document.getElementById("dataCessaoFim"),

        tabela: document.getElementById("tabelaTitulos"),
        tabelaBody: document.getElementById("tabelaTitulosBody"),

        selecionarTodos:
            document.getElementById("selecionarTodosTitulos"),

        totalRegistros:
            document.getElementById("totalRegistros"),

        seletorQuantidade:
            document.getElementById("quantidadePorPagina"),

        paginaAtual:
            document.getElementById("paginaAtual"),

        totalPaginas:
            document.getElementById("totalPaginas"),

        btnAnterior:
            document.getElementById("paginaAnterior"),

        btnProxima:
            document.getElementById("paginaProxima"),

        btnLimpar:
            document.getElementById("limparFiltros"),

        btnAplicar:
            document.getElementById("aplicarFiltros"),

        btnExportar:
            document.getElementById("exportarTitulos"),

        btnExportarSelecionados:
            document.getElementById("exportarSelecionados"),

        contadorSelecionados:
            document.getElementById("contadorSelecionados"),

        sidebar:
            document.getElementById("detalhesTitulo"),

        sidebarConteudo:
            document.getElementById("detalhesTituloConteudo"),

        sidebarFechar:
            document.getElementById("fecharDetalhes"),

        overlay:
            document.getElementById("overlayDetalhes"),

        loading:
            document.getElementById("loadingTitulos"),

        empty:
            document.getElementById("titulosVazio")

    };

    // =====================================================
    // ESTADO DA APLICAÇÃO
    // =====================================================

    const state = {

        page: 1,
        pageSize: DEFAULT_PAGE_SIZE,
        total: 0,
        totalPages: 0,
        loading: false,

        search: "",
        empresa: "",
        cessao: [],

        dataSolicitacaoInicio: "",
        dataSolicitacaoFim: "",

        dataCessaoInicio: "",
        dataCessaoFim: "",

        operacoesDisponiveis: [],
        cessoesDisponiveis: [],

        titulos: [],
        tituloSelecionado: null,

        titulosSelecionados: new Set(),

        debounceTimer: null,

        ultimaAtualizacao: null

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

    function normalizarCPF(valor) {

        return String(valor || "").replace(/\D/g, "");

    }

    function exibirLoading(ativo) {

        state.loading = ativo;

        if (elements.loading) {
            elements.loading.hidden = !ativo;
        }

    }

    function exibirVazio(ativo) {

        if (elements.empty) {
            elements.empty.hidden = !ativo;
        }

    }

    function notificar(mensagem, tipo = "info") {

        if (typeof window.showToast === "function") {
            window.showToast(mensagem, tipo);
            return;
        }

        console.info(`[${tipo.toUpperCase()}] ${mensagem}`);

    }

    // =====================================================
    // REQUISIÇÕES HTTP
    // =====================================================

    async function requisicao(url, opcoes = {}) {

        const resposta = await fetch(url, {

            credentials: "same-origin",

            headers: {
                "Content-Type": "application/json",
                ...(opcoes.headers || {})
            },

            ...opcoes

        });

        if (resposta.status === 401) {

            window.location.href = "/";

            throw new Error("Sessão expirada.");

        }

        if (!resposta.ok) {

            let mensagem =
                "Erro ao comunicar com o servidor.";

            try {

                const erro = await resposta.json();

                mensagem = erro.detail || mensagem;

            } catch (_) {}

            throw new Error(mensagem);

        }

        return resposta.json();

    }

    // =====================================================
    // CONSTRUÇÃO DOS FILTROS
    // =====================================================

    function obterFiltros(incluirPaginacao = true) {

        const filtros = {

            busca: state.search.trim(),

            empresa: state.empresa,

            cessoes: state.cessao,

            data_solicitacao_inicio:
                state.dataSolicitacaoInicio,

            data_solicitacao_fim:
                state.dataSolicitacaoFim,

            data_cessao_inicio:
                state.dataCessaoInicio,

            data_cessao_fim:
                state.dataCessaoFim

        };

        if (incluirPaginacao) {

            filtros.pagina = state.page;

            filtros.limite = state.pageSize;

        }

        return filtros;

    }

    function construirQuery(incluirPaginacao = true) {

        const filtros = obterFiltros(incluirPaginacao);

        const params = new URLSearchParams();

        Object.entries(filtros).forEach(([chave, valor]) => {

            if (Array.isArray(valor)) {

                valor.forEach(item => {
                    params.append(chave, item);
                });

            } else if (
                valor !== "" &&
                valor !== null &&
                valor !== undefined
            ) {

                params.append(chave, valor);

            }

        });

        return params.toString();

    }

    // =====================================================
    // CARREGAMENTO DOS TÍTULOS
    // =====================================================

    async function carregarTitulos() {

        if (state.loading) return;

        exibirLoading(true);
        exibirVazio(false);

        try {

            const query = construirQuery();

            const dados = await requisicao(
                `${API_URL}?${query}`
            );

            state.titulos = dados.resultados || [];

            state.total = dados.total || 0;

            state.page = dados.pagina || 1;

            state.pageSize =
                dados.limite || DEFAULT_PAGE_SIZE;

            state.totalPages = dados.total_paginas || 0;

            state.ultimaAtualizacao = new Date();

            renderizarTabela();

            atualizarPaginacao();

            atualizarContador();

            atualizarSelecao();

            exibirVazio(state.titulos.length === 0);

        } catch (erro) {

            console.error("Erro ao carregar títulos:", erro);

            notificar(erro.message, "error");

        } finally {

            exibirLoading(false);

        }

    }

    // =====================================================
    // RENDERIZAÇÃO DA TABELA
    // =====================================================

    function renderizarTabela() {

        if (!elements.tabelaBody) return;

        if (!state.titulos.length) {

            elements.tabelaBody.innerHTML = "";

            return;

        }

        elements.tabelaBody.innerHTML = state.titulos.map(titulo => {

            const dados = titulo.dados || {};

            const nome =
                titulo.cliente ||
                titulo.nome ||
                dados.NOME_TITULAR_CONTA ||
                dados.COMMON_NAME ||
                "-";

            const cpf =
                titulo.cpf ||
                dados.DOCUMENTO ||
                "-";

            const operacao = titulo.operacao_id || "-";

            const empresa = titulo.empresa || "-";

            const cessao = titulo.cessao || "-";

            const valor = titulo.valor_cessao || 0;

            const data = titulo.data_cessao || "-";

            const chave = String(titulo.chave);

            const selecionado =
                state.titulosSelecionados.has(chave);

            return `
                <tr
                    class="linha-titulo"
                    data-chave="${escaparHTML(chave)}"
                    tabindex="0"
                    role="button"
                    aria-label="Visualizar título ${escaparHTML(operacao)}"
                >

                    <td class="coluna-selecao">

                        <input
                            type="checkbox"
                            class="checkbox-titulo"
                            data-chave="${escaparHTML(chave)}"
                            aria-label="Selecionar título ${escaparHTML(operacao)}"
                            ${selecionado ? "checked" : ""}
                        >

                    </td>

                    <td>
                        ${escaparHTML(operacao)}
                    </td>

                    <td>
                        <div class="titulo-cliente">

                            <strong>
                                ${escaparHTML(nome)}
                            </strong>

                            <small>
                                CPF: ${escaparHTML(cpf)}
                            </small>

                        </div>
                    </td>

                    <td>
                        ${escaparHTML(empresa)}
                    </td>

                    <td>
                        ${escaparHTML(cessao)}
                    </td>

                    <td>
                        ${formatarData(data)}
                    </td>

                    <td>
                        ${formatarMoeda(valor)}
                    </td>

                    <td>

                    <button
                        type="button"
                        class="btn-visualizar-titulo"
                        data-chave="${escaparHTML(chave)}"
                    >
                        Visualizar
                    </button>

                    <button
                        type="button"
                        class="btn-cancelar-titulo"
                        data-operacao="${escaparHTML(operacao)}"
                        data-chave="${escaparHTML(chave)}"
                    >
                        Cancelar
                    </button>

                    </td>

                </tr>
            `;

        }).join("");

    }

    // =====================================================
    // SELEÇÃO DE TÍTULOS
    // =====================================================

    function selecionarTitulo(chave, selecionado) {

        chave = String(chave);

        if (selecionado) {

            state.titulosSelecionados.add(chave);

        } else {

            state.titulosSelecionados.delete(chave);

        }

        atualizarSelecao();

    }

    function selecionarTodosDaPagina(selecionado) {

        state.titulos.forEach(titulo => {

            const chave = String(titulo.chave);

            if (selecionado) {

                state.titulosSelecionados.add(chave);

            } else {

                state.titulosSelecionados.delete(chave);

            }

        });

        renderizarTabela();

        atualizarSelecao();

    }

    function limparSelecao() {

        state.titulosSelecionados.clear();

        if (elements.selecionarTodos) {

            elements.selecionarTodos.checked = false;

            elements.selecionarTodos.indeterminate = false;

        }

        atualizarSelecao();

    }

    function atualizarSelecao() {

        const quantidade =
            state.titulosSelecionados.size;

        if (elements.contadorSelecionados) {

            elements.contadorSelecionados.textContent =
                `${quantidade} ${quantidade === 1
                    ? "título selecionado"
                    : "títulos selecionados"}`;

        }

        if (elements.btnExportarSelecionados) {

            elements.btnExportarSelecionados.disabled =
                quantidade === 0;

        }

        if (elements.selecionarTodos) {

            const selecionadosNaPagina =
                state.titulos.filter(titulo =>
                    state.titulosSelecionados.has(
                        String(titulo.chave)
                    )
                ).length;

            elements.selecionarTodos.checked =
                state.titulos.length > 0 &&
                selecionadosNaPagina === state.titulos.length;

            elements.selecionarTodos.indeterminate =
                selecionadosNaPagina > 0 &&
                selecionadosNaPagina < state.titulos.length;

        }

    }


// =====================================================
// PAGINAÇÃO
// =====================================================

function atualizarPaginacao() {

    if (elements.paginaAtual) {
        elements.paginaAtual.textContent = state.page;
    }

    if (elements.totalPaginas) {
        elements.totalPaginas.textContent =
            state.totalPages || 1;
    }

    if (elements.btnAnterior) {
        elements.btnAnterior.disabled = state.page <= 1;
    }

    if (elements.btnProxima) {
        elements.btnProxima.disabled =
            state.page >= state.totalPages;
    }
}

function atualizarContador() {

    if (!elements.totalRegistros) return;

    elements.totalRegistros.textContent =
        state.total.toLocaleString("pt-BR");
}

function irParaPagina(pagina) {

    if (
        pagina < 1 ||
        pagina > state.totalPages ||
        state.loading
    ) {
        return;
    }

    state.page = pagina;

    carregarTitulos();
}

// =====================================================
// CARREGAR EMPRESAS
// =====================================================

async function carregarEmpresas() {

    if (!elements.empresa) return;

    try {

        const dados = await requisicao(
            `${API_URL}/empresas`
        );

        const empresas = dados.empresas || [];

        state.operacoesDisponiveis = empresas;

        elements.empresa.innerHTML = `
            <option value="">Todas as empresas</option>

            ${empresas.map(item => {

                const nome =
                    typeof item === "string"
                        ? item
                        : item.empresa || item.nome;

                return `
                    <option value="${escaparHTML(nome)}">
                        ${escaparHTML(nome)}
                    </option>
                `;

            }).join("")}
        `;

    } catch (erro) {

        console.error("Erro ao carregar empresas:", erro);

        notificar(
            "Não foi possível carregar as empresas.",
            "error"
        );
    }
}

// =====================================================
// CARREGAR CESSÕES
// =====================================================

async function carregarCessoes(empresa) {

    if (!empresa || !elements.cessao) {

        state.cessoesDisponiveis = [];
        state.cessao = [];

        atualizarSelectCessoes([]);

        return;
    }

    try {

        const params = new URLSearchParams({
            empresa: empresa
        });

        const dados = await requisicao(
            `${API_URL}/cessoes?${params}`
        );

        const cessoes = dados.cessoes || [];

        state.cessoesDisponiveis = cessoes;

        atualizarSelectCessoes(cessoes);

    } catch (erro) {

        console.error("Erro ao carregar cessões:", erro);

        notificar(
            "Não foi possível carregar as cessões.",
            "error"
        );
    }
}

function atualizarSelectCessoes(cessoes) {

    if (!elements.cessao) return;

    elements.cessao.innerHTML = "";

    cessoes.forEach(item => {

        const valor =
            typeof item === "string" ||
            typeof item === "number"
                ? item
                : item.cessao;

        const option = document.createElement("option");

        option.value = valor;
        option.textContent = `Cessão ${valor}`;

        elements.cessao.appendChild(option);

    });

    elements.cessao.disabled = cessoes.length === 0;
}

// =====================================================
// EXPORTAÇÃO EXCEL
// =====================================================

async function exportarTitulos(somenteSelecionados = false) {

    if (
        somenteSelecionados &&
        state.titulosSelecionados.size === 0
    ) {

        notificar(
            "Selecione pelo menos um título.",
            "warning"
        );

        return;
    }

    try {

        const query = construirQuery(false);

        const params = new URLSearchParams(query);

        if (somenteSelecionados) {

            state.titulosSelecionados.forEach(chave => {
                params.append("chaves", chave);
            });
        }

        const resposta = await fetch(
            `${API_EXPORT_URL}?${params.toString()}`,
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

            let mensagem = "Erro ao gerar relatório.";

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

        link.download = somenteSelecionados
            ? "titulos_selecionados.xlsx"
            : "relatorio_titulos.xlsx";

        document.body.appendChild(link);

        link.click();

        link.remove();

        URL.revokeObjectURL(url);

        notificar(
            "Relatório exportado com sucesso.",
            "success"
        );

    } catch (erro) {

        console.error("Erro na exportação:", erro);

        notificar(erro.message, "error");
    }
}

// =====================================================
// CANCELAR TÍTULO
// =====================================================

async function cancelarTitulo(operacaoId, chave) {

    if (!operacaoId || operacaoId === "-") {
        notificar("Identificação da operação inválida.", "error");
        return;
    }

    const confirmar = window.confirm(
        `Deseja realmente cancelar o título da operação ${operacaoId}?\n\n` +
        "Essa ação irá cancelar somente este título."
    );

    if (!confirmar) return;

    try {

        const resultado = await requisicao(
            `/cancelamentos/${encodeURIComponent(operacaoId)}/cancelar`,
            {
                method: "POST",
                body: JSON.stringify({
                    confirmacao: true,
                    motivo: "Cancelamento realizado pela tela de Títulos."
                })
            }
        );

        state.titulosSelecionados.delete(String(chave));

        fecharSidebar();

        notificar(
            resultado.mensagem || "Título cancelado com sucesso.",
            "success"
        );

        await carregarTitulos();

    } catch (erro) {

        console.error("Erro ao cancelar título:", erro);

        notificar(erro.message, "error");

    }

}


// =====================================================
// DETALHES DO TÍTULO
// =====================================================

async function visualizarTitulo(chave) {

    try {

        const titulo = await requisicao(
            `${API_URL}/${encodeURIComponent(chave)}`
        );

        state.tituloSelecionado = titulo;

        renderizarDetalhes(titulo);

        abrirSidebar();

    } catch (erro) {

        console.error("Erro ao visualizar título:", erro);

        notificar(
            "Não foi possível carregar os detalhes.",
            "error"
        );
    }
}

function renderizarDetalhes(titulo) {

    if (!elements.sidebarConteudo) return;

    const dados = titulo.dados || {};

    const campos = {

        "Identificação": titulo.operacao_id,

        "Cliente": dados.NOME_TITULAR_CONTA,

        "CPF": dados.DOCUMENTO,

        "Empresa": titulo.empresa,

        "Cessão": titulo.cessao,

        "Data da cessão":
            formatarData(titulo.data_cessao),

        "Data da solicitação":
            formatarData(dados.DATA_DA_SOLICITACAO),

        "Valor da cessão":
            formatarMoeda(titulo.valor_cessao),

        "Valor liberado":
            formatarMoeda(titulo.valor_liberado),

        "IOF":
            formatarMoeda(titulo.iof),

        "TAC":
            formatarMoeda(titulo.tac),

        "Fee":
            formatarMoeda(titulo.fee),

        "Custo":
            formatarMoeda(titulo.custo),

        "Ágio":
            formatarMoeda(titulo.agio),

        "Prazo":
            dados.PRAZO ? `${dados.PRAZO} meses` : "-",

        "Banco": dados.BANK,

        "Agência": dados.AGENCY,

        "Conta": dados.NUMBER,

        "E-mail": dados.EMAIL,

        "Arquivo de origem": titulo.arquivo_origem,

        "Importado em": titulo.importado_em
    };

    elements.sidebarConteudo.innerHTML = `

        <div class="detalhes-header">

            <span class="detalhes-label">
                IDENTIFICAÇÃO DO TÍTULO
            </span>

            <h2>
                ${escaparHTML(titulo.operacao_id || "-")}
            </h2>

            <p>
                ${escaparHTML(
                    dados.NOME_TITULAR_CONTA || "-"
                )}
            </p>

        </div>

        <div class="detalhes-valores">

            <div>
                <span>Valor da cessão</span>

                <strong>
                    ${formatarMoeda(titulo.valor_cessao)}
                </strong>
            </div>

            <div>
                <span>IOF</span>

                <strong>
                    ${formatarMoeda(titulo.iof)}
                </strong>
            </div>

        </div>

        <div class="detalhes-grupo">

            <h3>Informações do título</h3>

            ${Object.entries(campos).map(([label, valor]) => `

                <div class="detalhes-campo">

                    <span>
                        ${escaparHTML(label)}
                    </span>

                    <strong>
                        ${escaparHTML(valor ?? "-")}
                    </strong>

                </div>

            `).join("")}

        </div>

    `;
}


// =====================================================
// SIDEBAR
// =====================================================

function abrirSidebar() {

    elements.sidebar?.classList.add("active");

    elements.overlay?.classList.add("active");

    document.body.classList.add("sidebar-open");
}

function fecharSidebar() {

    elements.sidebar?.classList.remove("active");

    elements.overlay?.classList.remove("active");

    document.body.classList.remove("sidebar-open");

    state.tituloSelecionado = null;
}

// =====================================================
// LIMPAR FILTROS
// =====================================================

function limparFiltros() {

    clearTimeout(state.debounceTimer);

    state.page = 1;

    state.search = "";

    state.empresa = "";

    state.cessao = [];

    state.dataSolicitacaoInicio = "";

    state.dataSolicitacaoFim = "";

    state.dataCessaoInicio = "";

    state.dataCessaoFim = "";

    limparSelecao();

    if (elements.search) {
        elements.search.value = "";
    }

    if (elements.empresa) {
        elements.empresa.value = "";
    }

    if (elements.dataSolicitacaoInicio) {
        elements.dataSolicitacaoInicio.value = "";
    }

    if (elements.dataSolicitacaoFim) {
        elements.dataSolicitacaoFim.value = "";
    }

    if (elements.dataCessaoInicio) {
        elements.dataCessaoInicio.value = "";
    }

    if (elements.dataCessaoFim) {
        elements.dataCessaoFim.value = "";
    }

    atualizarSelectCessoes([]);

    carregarTitulos();
}

// =====================================================
// EVENTOS — BUSCA
// =====================================================

if (elements.search) {

    elements.search.addEventListener("input", () => {

        clearTimeout(state.debounceTimer);

        state.debounceTimer = setTimeout(() => {

            state.search = elements.search.value;

            state.page = 1;

            carregarTitulos();

        }, DEBOUNCE_DELAY);

    });
}

// =====================================================
// EVENTOS — EMPRESA
// =====================================================

elements.empresa?.addEventListener("change", async () => {

    state.empresa = elements.empresa.value;

    state.cessao = [];

    state.page = 1;

    await carregarCessoes(state.empresa);

    carregarTitulos();
});

// =====================================================
// EVENTOS — CESSÕES
// =====================================================

elements.cessao?.addEventListener("change", () => {

    state.cessao = Array.from(
        elements.cessao.selectedOptions
    ).map(option => option.value);

    state.page = 1;

    carregarTitulos();
});

// =====================================================
// EVENTOS — DATAS
// =====================================================

function registrarEventoData(elemento, propriedade) {

    if (!elemento) return;

    elemento.addEventListener("change", () => {

        state[propriedade] = elemento.value;

        state.page = 1;

        carregarTitulos();
    });
}

registrarEventoData(
    elements.dataSolicitacaoInicio,
    "dataSolicitacaoInicio"
);

registrarEventoData(
    elements.dataSolicitacaoFim,
    "dataSolicitacaoFim"
);

registrarEventoData(
    elements.dataCessaoInicio,
    "dataCessaoInicio"
);

registrarEventoData(
    elements.dataCessaoFim,
    "dataCessaoFim"
);

// =====================================================
// EVENTOS — PAGINAÇÃO
// =====================================================

elements.btnAnterior?.addEventListener("click", () => {

    irParaPagina(state.page - 1);
});

elements.btnProxima?.addEventListener("click", () => {

    irParaPagina(state.page + 1);
});

elements.seletorQuantidade?.addEventListener("change", () => {

    const quantidade = Number(
        elements.seletorQuantidade.value
    );

    if (![25, 50, 100].includes(quantidade)) return;

    state.pageSize = quantidade;

    state.page = 1;

    carregarTitulos();
});

// =====================================================
// EVENTOS — CHECKBOXES E TABELA
// =====================================================

elements.selecionarTodos?.addEventListener("change", evento => {

    selecionarTodosDaPagina(evento.target.checked);
});

elements.tabelaBody?.addEventListener("change", evento => {

    const checkbox = evento.target.closest(
        ".checkbox-titulo"
    );

    if (!checkbox) return;

    selecionarTitulo(
        checkbox.dataset.chave,
        checkbox.checked
    );
});

elements.tabelaBody?.addEventListener("click", evento => {


    const botaoCancelar = evento.target.closest(
        ".btn-cancelar-titulo"
    );

    if (botaoCancelar) {

        evento.stopPropagation();

        cancelarTitulo(
            botaoCancelar.dataset.operacao,
            botaoCancelar.dataset.chave
        );

        return;
    }

    const botao = evento.target.closest(
        ".btn-visualizar-titulo"
    );

    if (botao) {

        visualizarTitulo(botao.dataset.chave);

        return;
    }

    if (evento.target.closest(".checkbox-titulo")) {
        return;
    }

    const linha = evento.target.closest(".linha-titulo");

    if (linha) {
        visualizarTitulo(linha.dataset.chave);
    }
});

elements.tabelaBody?.addEventListener("keydown", evento => {

    if (
        evento.key !== "Enter" &&
        evento.key !== " "
    ) {
        return;
    }

    if (evento.target.closest("button, input")) return;

    const linha = evento.target.closest(".linha-titulo");

    if (!linha) return;

    evento.preventDefault();

    visualizarTitulo(linha.dataset.chave);
});

// =====================================================
// EVENTOS — EXPORTAÇÃO
// =====================================================

elements.btnExportar?.addEventListener("click", () => {

    exportarTitulos(false);
});

elements.btnExportarSelecionados?.addEventListener(
    "click",
    () => {
        exportarTitulos(true);
    }
);

// =====================================================
// EVENTOS — SIDEBAR
// =====================================================

elements.sidebarFechar?.addEventListener(
    "click",
    fecharSidebar
);

elements.overlay?.addEventListener(
    "click",
    fecharSidebar
);

document.addEventListener("keydown", evento => {

    if (evento.key === "Escape") {
        fecharSidebar();
    }
});

// =====================================================
// EVENTOS — FILTROS
// =====================================================

elements.btnLimpar?.addEventListener(
    "click",
    limparFiltros
);

elements.btnAplicar?.addEventListener("click", () => {

    clearTimeout(state.debounceTimer);

    state.search = elements.search?.value || "";

    state.page = 1;

    carregarTitulos();
});

// =====================================================
// INICIALIZAÇÃO
// =====================================================

async function inicializar() {

    if (elements.seletorQuantidade) {

        elements.seletorQuantidade.value =
            DEFAULT_PAGE_SIZE;
    }

    if (elements.btnExportarSelecionados) {

        elements.btnExportarSelecionados.disabled = true;
    }

    await carregarEmpresas();

    await carregarTitulos();
}

inicializar();

// =====================================================
// EXPOSIÇÃO PARA DEBUG
// =====================================================

window.TitulosApp = {

    recarregar: carregarTitulos,

    limparFiltros,

    visualizarTitulo,

    fecharSidebar,

    exportarTitulos,

    obterEstado: () => ({

        ...state,

        titulosSelecionados: [
            ...state.titulosSelecionados
        ]
    })
};

});
