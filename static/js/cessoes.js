
document.addEventListener("DOMContentLoaded", () => {

    "use strict";

    // =====================================================
    // CONFIGURAÇÕES
    // =====================================================

    const API_URL = "/api/cessoes";

    const DEFAULT_PAGE_SIZE = 50;

    const DEBOUNCE_DELAY = 350;

    // =====================================================
    // ELEMENTOS DO DOM
    // =====================================================

    const elements = {

        search: document.getElementById("searchCessoes"),

        empresa: document.getElementById("filtroEmpresa"),

        dataCessaoInicio:
            document.getElementById("dataCessaoInicio"),

        dataCessaoFim:
            document.getElementById("dataCessaoFim"),

        tabela: document.getElementById("tabelaCessoes"),

        tabelaBody: document.getElementById("tabelaCessoesBody"),

        totalRegistros: document.getElementById("totalRegistros"),

        seletorQuantidade:
            document.getElementById("quantidadePorPagina"),

        paginaAtual: document.getElementById("paginaAtual"),

        totalPaginas: document.getElementById("totalPaginas"),

        btnAnterior: document.getElementById("paginaAnterior"),

        btnProxima: document.getElementById("paginaProxima"),

        btnLimpar: document.getElementById("limparFiltros"),

        sidebar: document.getElementById("detalhesCessao"),

        sidebarConteudo:
            document.getElementById("detalhesCessaoConteudo"),

        sidebarFechar:
            document.getElementById("fecharDetalhes"),

        overlay: document.getElementById("overlayDetalhes"),

        loading: document.getElementById("loadingCessoes"),

        empty: document.getElementById("cessoesVazio"),

        btnAplicar:
            document.getElementById("aplicarFiltros")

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

        dataCessaoInicio: "",

        dataCessaoFim: "",

        empresasDisponiveis: [],

        cessoes: [],

        cessaoSelecionada: null,

        debounceTimer: null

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

            let mensagem = "Erro ao comunicar com o servidor.";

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

    function obterFiltros() {

        const cpf = normalizarCPF(state.search);

        return {

            busca: cpf.length >= 11
                ? cpf
                : state.search.trim(),

            empresa: state.empresa,

            data_cessao_inicio:
                state.dataCessaoInicio,

            data_cessao_fim:
                state.dataCessaoFim,

            pagina: state.page,

            limite: state.pageSize

        };

    }

    function construirQuery() {

        const filtros = obterFiltros();

        const params = new URLSearchParams();

        Object.entries(filtros).forEach(([chave, valor]) => {

            if (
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
    // CARREGAMENTO DAS CESSÕES
    // =====================================================

    async function carregarCessoes() {

        if (state.loading) return;

        exibirLoading(true);

        exibirVazio(false);

        try {

            const query = construirQuery();

            const dados = await requisicao(
                `${API_URL}?${query}`
            );

            console.log("RESPOSTA COMPLETA DA API:", dados);

            if (!dados || typeof dados !== "object") {
                throw new Error(
                    "A API retornou uma resposta vazia ou inválida."
                );
            }

            state.cessoes = dados.resultados || [];


            state.cessoes = dados.resultados || [];

            state.total = dados.total || 0;

            state.page = dados.pagina || 1;

            state.pageSize = dados.limite || DEFAULT_PAGE_SIZE;

            state.totalPages = dados.total_paginas || 0;

            renderizarTabela();

            atualizarPaginacao();

            atualizarContador();

            exibirVazio(state.cessoes.length === 0);

        } catch (erro) {

            console.error("Erro ao carregar cessões:", erro);

            notificar(erro.message, "error");

        } finally {

            exibirLoading(false);

        }

    }






    function renderizarTabela() {

        if (!elements.tabelaBody) return;

        if (!state.cessoes.length) {

            elements.tabelaBody.innerHTML = "";

            return;

        }

        elements.tabelaBody.innerHTML = state.cessoes.map(cessao => {

            const empresa = cessao.empresa || "-";

            const numeroCessao = cessao.cessao || "-";

            const quantidade =
                Number(cessao.quantidade_titulos || 0);

            const data = cessao.data_cessao || "-";

            const valorCessao =
                cessao.valor_cessao_total || 0;

            const valorLiberado =
                cessao.valor_liberado_total || 0;

            const tacTotal =
                cessao.tac_total || 0;

            const iofTotal =
                cessao.iof_total || 0;

            const feeCartos =
                cessao.fee_cartos_total || 0;

            const custoTotal =
                cessao.custo_total || 0;

            const agioTotal =
                cessao.agio_total || 0;

            return `
                <tr
                    class="linha-cessao"
                    data-empresa="${escaparHTML(empresa)}"
                    data-cessao="${escaparHTML(numeroCessao)}"
                    tabindex="0"
                    role="button"
                    aria-label="Visualizar títulos da cessão ${escaparHTML(numeroCessao)}"
                >

                    <!-- DATA -->
                    <td>
                        ${formatarData(data)}
                    </td>

                    <!-- EMPRESA -->
                    <td>
                        ${escaparHTML(empresa)}
                    </td>

                    <!-- CESSÃO -->
                    <td>
                        <strong>
                            ${escaparHTML(numeroCessao)}
                        </strong>
                    </td>

                    <!-- QUANTIDADE DE TÍTULOS -->
                    <td>
                        <span class="cessao-quantidade">
                            ${quantidade.toLocaleString("pt-BR")}
                        </span>
                    </td>

                    <!-- VALOR CESSÃO -->
                    <td class="cessao-valor">
                        ${formatarMoeda(valorCessao)}
                    </td>

                    <!-- LIBERADO -->
                    <td>
                        ${formatarMoeda(valorLiberado)}
                    </td>

                    <!-- TAC -->
                    <td>
                        ${formatarMoeda(tacTotal)}
                    </td>

                    <!-- IOF -->
                    <td>
                        ${formatarMoeda(iofTotal)}
                    </td>

                    <!-- FEE CARTOS -->
                    <td>
                        ${formatarMoeda(feeCartos)}
                    </td>

                    <!-- CUSTO -->
                    <td>
                        ${formatarMoeda(custoTotal)}
                    </td>

                    <!-- ÁGIO -->
                    <td>
                        ${formatarMoeda(agioTotal)}
                    </td>

                </tr>
            `;

        }).join("");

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

        carregarCessoes();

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

            state.empresasDisponiveis = empresas;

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
    // PAINEL LATERAL — TÍTULOS DA CESSÃO
    // =====================================================

    async function visualizarCessao(empresa, cessao) {

        try {

            if (!empresa || !cessao) {
                throw new Error("Identificação da cessão inválida.");
            }

            elements.sidebarConteudo.innerHTML = `
                <p>Carregando títulos da cessão...</p>
            `;

            abrirSidebar();

            const url =
                `${API_URL}/${encodeURIComponent(empresa)}` +
                `/${encodeURIComponent(cessao)}/titulos`;

            const dados = await requisicao(url);

            state.cessaoSelecionada = dados;

            renderizarDetalhes(dados);

        } catch (erro) {

            console.error("Erro ao carregar títulos da cessão:", erro);

            elements.sidebarConteudo.innerHTML = `
                <p>
                    ${escaparHTML(erro.message)}
                </p>
            `;

            notificar(
                "Não foi possível carregar os títulos da cessão.",
                "error"
            );

        }

    }

    // =====================================================
    // RENDERIZAÇÃO DOS DETALHES
    // =====================================================

    function renderizarDetalhes(cessao) {

        if (!elements.sidebarConteudo) return;

        const titulos = cessao.resultados || [];

        const valorTotal = titulos.reduce(
            (total, titulo) =>
                total + Number(titulo.valor_cessao || 0),
            0
        );

        const valorLiberado = titulos.reduce(
            (total, titulo) =>
                total + Number(titulo.valor_liberado || 0),
            0
        );

        const iofTotal = titulos.reduce(
            (total, titulo) =>
                total + Number(titulo.iof || 0),
            0
        );

        elements.sidebarConteudo.innerHTML = `

            <div class="detalhes-cessao-header">

                <span class="detalhes-label">
                    IDENTIFICAÇÃO DA CESSÃO
                </span>

                <h2>
                    Cessão ${escaparHTML(cessao.cessao || "-")}
                </h2>

                <p>
                    Empresa: ${escaparHTML(cessao.empresa || "-")}
                </p>

            </div>

            <div class="detalhes-cessao-valores">

                <div>
                    <span>Valor total da cessão</span>

                    <strong>
                        ${formatarMoeda(valorTotal)}
                    </strong>
                </div>

                <div>
                    <span>Valor liberado</span>

                    <strong>
                        ${formatarMoeda(valorLiberado)}
                    </strong>
                </div>

                <div>
                    <span>IOF total</span>

                    <strong>
                        ${formatarMoeda(iofTotal)}
                    </strong>
                </div>

                <div>
                    <span>Quantidade de títulos</span>

                    <strong>
                        ${Number(cessao.total || titulos.length).toLocaleString("pt-BR")}
                    </strong>
                </div>

            </div>

            <div class="detalhes-titulos-heading">

                <h3>Títulos vinculados</h3>

                <span>
                    ${titulos.length} registros carregados
                </span>

            </div>

            <div class="lista-titulos-cessao">

                ${titulos.length ? titulos.map(titulo => `

                    <div class="detalhe-titulo-card">

                        <div class="detalhe-titulo-card-header">

                            <strong>
                                ${escaparHTML(titulo.operacao_id || "-")}
                            </strong>

                            <span>
                                ${formatarMoeda(titulo.valor_cessao)}
                            </span>

                        </div>

                        <div class="detalhe-titulo-campo">

                            <span>Cliente</span>

                            <strong>
                                ${escaparHTML(titulo.cliente || "-")}
                            </strong>

                        </div>

                        <div class="detalhe-titulo-campo">

                            <span>CPF</span>

                            <strong>
                                ${escaparHTML(titulo.cpf || "-")}
                            </strong>

                        </div>

                        <div class="detalhe-titulo-campo">

                            <span>Data da solicitação</span>

                            <strong>
                                ${formatarData(titulo.data_solicitacao)}
                            </strong>

                        </div>

                        <div class="detalhe-titulo-campo">

                            <span>Valor liberado</span>

                            <strong>
                                ${formatarMoeda(titulo.valor_liberado)}
                            </strong>

                        </div>

                        <div class="detalhe-titulo-campo">

                            <span>IOF</span>

                            <strong>
                                ${formatarMoeda(titulo.iof)}
                            </strong>

                        </div>

                    </div>

                `).join("") : `

                    <p>Nenhum título encontrado.</p>

                `}

            </div>

        `;

    }

    // =====================================================
    // ABRIR E FECHAR PAINEL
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

        state.cessaoSelecionada = null;

    }


    // =====================================================
    // EVENTOS — BUSCA
    // =====================================================

    elements.search?.addEventListener("input", () => {

        clearTimeout(state.debounceTimer);

        state.debounceTimer = setTimeout(() => {

            state.search = elements.search.value.trim();

            state.page = 1;

            carregarCessoes();

        }, DEBOUNCE_DELAY);

    });


    // =====================================================
    // EVENTOS — EMPRESA
    // =====================================================

    elements.empresa?.addEventListener("change", () => {

        state.empresa = elements.empresa.value;

        state.page = 1;

        carregarCessoes();

    });


    // =====================================================
    // EVENTOS — DATA DA CESSÃO
    // =====================================================

    elements.dataCessaoInicio?.addEventListener("change", () => {

        state.dataCessaoInicio = elements.dataCessaoInicio.value;

        state.page = 1;

        carregarCessoes();

    });

    elements.dataCessaoFim?.addEventListener("change", () => {

        state.dataCessaoFim = elements.dataCessaoFim.value;

        state.page = 1;

        carregarCessoes();

    });


    // =====================================================
    // EVENTOS — PAGINAÇÃO
    // =====================================================

    elements.btnAnterior?.addEventListener("click", () => {

        if (state.page > 1) {

            state.page--;

            carregarCessoes();

        }

    });

    elements.btnProxima?.addEventListener("click", () => {

        if (state.page < state.totalPages) {

            state.page++;

            carregarCessoes();

        }

    });

    elements.seletorQuantidade?.addEventListener("change", () => {

        const quantidade = Number(elements.seletorQuantidade.value);

        if (![25, 50, 100].includes(quantidade)) return;

        state.pageSize = quantidade;

        state.page = 1;

        carregarCessoes();

    });



    // =====================================================
// EVENTOS — CLIQUE NA CESSÃO
// =====================================================

elements.tabelaBody?.addEventListener("click", evento => {

    const linha = evento.target.closest(".linha-cessao");

    if (!linha) return;

    const empresa = linha.dataset.empresa;
    const cessao = linha.dataset.cessao;

    if (!empresa || !cessao) return;

    visualizarCessao(empresa, cessao);

});


// =====================================================
// EVENTOS — TECLADO NA TABELA
// =====================================================

elements.tabelaBody?.addEventListener("keydown", evento => {

    if (evento.key !== "Enter" && evento.key !== " ") {
        return;
    }

    const linha = evento.target.closest(".linha-cessao");

    if (!linha) return;

    evento.preventDefault();

    const empresa = linha.dataset.empresa;
    const cessao = linha.dataset.cessao;

    if (empresa && cessao) {
        visualizarCessao(empresa, cessao);
    }

});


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
    // LIMPAR FILTROS
    // =====================================================

    function limparFiltros() {

        state.page = 1;

        state.search = "";

        state.empresa = "";

        state.dataCessaoInicio = "";

        state.dataCessaoFim = "";

        if (elements.search) {
            elements.search.value = "";
        }

        if (elements.empresa) {
            elements.empresa.value = "";
        }

        if (elements.dataCessaoInicio) {
            elements.dataCessaoInicio.value = "";
        }

        if (elements.dataCessaoFim) {
            elements.dataCessaoFim.value = "";
        }

        fecharSidebar();

        carregarCessoes();

    }


    // =====================================================
    // EVENTOS — BOTÕES
    // =====================================================

    elements.btnLimpar?.addEventListener(
        "click",
        limparFiltros
    );

    elements.btnAplicar?.addEventListener("click", () => {

        state.search = elements.search?.value.trim() || "";

        state.empresa = elements.empresa?.value || "";

        state.dataCessaoInicio =
            elements.dataCessaoInicio?.value || "";

        state.dataCessaoFim =
            elements.dataCessaoFim?.value || "";

        state.page = 1;

        carregarCessoes();

    });


    // =====================================================
    // INICIALIZAÇÃO
    // =====================================================

    async function inicializar() {

        if (elements.seletorQuantidade) {
            elements.seletorQuantidade.value = DEFAULT_PAGE_SIZE;
        }

        await carregarEmpresas();

        await carregarCessoes();

    }

    inicializar();


    // =====================================================
    // EXPOSIÇÃO PARA DEBUG
    // =====================================================

    window.CessoesApp = {

        recarregar: carregarCessoes,

        limparFiltros,

        fecharSidebar,

        obterEstado: () => ({ ...state })

    };

});