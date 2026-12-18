document.addEventListener("DOMContentLoaded", () => {

    "use strict";

    // =========================================
    // 1. CONFIGURAÇÕES
    // =========================================

    const API = "/importacao";

    const VALOR_LOTE = "LOTE";

    let operacoes = [];
    let historico = [];
    let arquivoSelecionado = null;
    let importando = false;
    let cancelandoImportacao = false;


    // =========================================
    // 2. ELEMENTOS HTML
    // =========================================

    const elementos = {

        // Abas
        tabs: document.querySelectorAll(".input-tab"),
        tabNova: document.getElementById("tab-nova"),
        tabHistorico: document.getElementById("tab-historico"),

        // Formulário
        form: document.getElementById("form-importacao"),
        empresa: document.getElementById("empresa"),
        cessao: document.getElementById("cessao"),
        dataCessao: document.getElementById("data_cessao"),

        // Upload
        arquivo: document.getElementById("arquivo"),
        uploadArea: document.getElementById("upload-area"),
        arquivoSelecionado: document.getElementById("arquivo-selecionado"),
        arquivoNome: document.getElementById("arquivo-nome"),
        arquivoTamanho: document.getElementById("arquivo-tamanho"),
        removerArquivo: document.getElementById("remover-arquivo"),

        // Importação
        btnImportar: document.getElementById("btn-importar"),

        // Resultado
        resultado: document.getElementById("resultado-importacao"),
        resultadoMensagem: document.getElementById("resultado-mensagem"),
        resultadoStatus: document.getElementById("resultado-status"),
        resultadoTotal: document.getElementById("resultado-total"),
        resultadoImportados: document.getElementById("resultado-importados"),
        resultadoDuplicados: document.getElementById("resultado-duplicados"),
        resultadoErros: document.getElementById("resultado-erros"),
        listaErros: document.getElementById("lista-erros"),



        // Avisos
        listaAvisos: document.getElementById("lista-avisos"),
        resultadoAvisos: document.getElementById("resultado-avisos"),
        resultadoReativados: document.getElementById("resultado-reativados"),

        // Histórico
        historicoBody: document.getElementById("historico-tbody"),
        historicoVazio: document.getElementById("historico-vazio"),
        filtroHistorico: document.getElementById("filtro-historico"),
        btnAtualizarHistorico: document.getElementById("btn-atualizar-historico"),

        // Modal
        modal: document.getElementById("modal-detalhes"),
        modalConteudo: document.getElementById("modal-conteudo"),
        modalLoading: document.getElementById("modal-loading"),
        btnFecharModal: document.getElementById("fechar-modal"),
        btnFecharModalFooter: document.getElementById("fechar-modal-footer"),

        // Campos do modal
        detalheId: document.getElementById("detalhe-id"),
        detalheUsuario: document.getElementById("detalhe-usuario"),
        detalheEmpresa: document.getElementById("detalhe-empresa"),
        detalheOperacao: document.getElementById("detalhe-operacao"),
        detalheCessao: document.getElementById("detalhe-cessao"),
        detalheDataCessao: document.getElementById("detalhe-data-cessao"),
        detalheTotal: document.getElementById("detalhe-total"),
        detalheImportados: document.getElementById("detalhe-importados"),
        detalheDuplicados: document.getElementById("detalhe-duplicados"),
        detalheStatus: document.getElementById("detalhe-status"),
        detalheArquivo: document.getElementById("detalhe-arquivo"),
        detalheErrosContainer: document.getElementById("detalhe-erros-container"),
        detalheErros: document.getElementById("detalhe-erros")

    };


    // =========================================
    // 3. VALIDAR ELEMENTOS OBRIGATÓRIOS
    // =========================================

    const elementosObrigatorios = [
        elementos.form,
        elementos.empresa,
        elementos.cessao,
        elementos.dataCessao,
        elementos.arquivo,
        elementos.uploadArea,
        elementos.btnImportar,
        elementos.historicoBody,
        elementos.modal
    ];

    const elementosFaltantes = elementosObrigatorios
        .filter(elemento => !elemento);

    if (elementosFaltantes.length) {

        console.error(
            "[OP-Funnel] Existem elementos HTML obrigatórios ausentes."
        );

        return;

    }


    // =========================================
    // 4. FUNÇÕES AUXILIARES
    // =========================================

    function numeroSeguro(valor) {

        const numero = Number(valor);

        return Number.isFinite(numero) ? numero : 0;

    }


    function formatarNumero(valor) {

        return numeroSeguro(valor).toLocaleString("pt-BR");

    }


    function normalizarTexto(valor) {

        return String(valor ?? "")
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "")
            .toLowerCase()
            .trim();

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


    function formatarData(valor) {

        if (!valor) return "—";

        const texto = String(valor).slice(0, 10);

        const partes = texto.split("-");

        if (partes.length !== 3) return texto;

        return `${partes[2]}/${partes[1]}/${partes[0]}`;

    }


    function formatarDataHora(valor) {

        if (!valor) return "—";

        const data = new Date(valor);

        if (Number.isNaN(data.getTime())) {
            return String(valor);
        }

        return data.toLocaleString("pt-BR");

    }


    function formatarTamanho(bytes) {

        if (!bytes) return "0 KB";

        if (bytes < 1024 * 1024) {

            return `${(bytes / 1024).toFixed(1)} KB`;

        }

        return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;

    }


    function obterErros(erros) {

        if (!erros) return [];

        if (Array.isArray(erros)) {

            return erros.map(item => {

                if (typeof item === "string") {
                    return item;
                }

                if (item && typeof item === "object") {

                    return (
                        item.mensagem ||
                        item.message ||
                        item.erro ||
                        JSON.stringify(item)
                    );

                }

                return String(item);

            });

        }

        if (typeof erros === "string") {

            try {

                return obterErros(JSON.parse(erros));

            } catch {

                return [erros];

            }

        }

        return [String(erros)];

    }


    // =========================================
    // 5. NOTIFICAÇÕES
    // =========================================

    function notificar(mensagem, tipo = "success") {

        if (typeof window.showNotification === "function") {

            window.showNotification(mensagem, tipo);

            return;

        }

        let notificacao = document.querySelector(".app-notification");

        if (!notificacao) {

            notificacao = document.createElement("div");

            notificacao.className = "app-notification";

            document.body.appendChild(notificacao);

        }

        notificacao.textContent = mensagem;

        notificacao.className = `app-notification ${tipo}`;

        requestAnimationFrame(() => {

            notificacao.classList.add("show");

        });

        setTimeout(() => {

            notificacao.classList.remove("show");

        }, 3500);

    }


    function mostrarFeedback(mensagem, tipo = "error") {

        notificar(mensagem, tipo);

    }


    // =========================================
    // 6. COMUNICAÇÃO COM A API
    // =========================================

    async function requisicao(url, configuracao = {}) {

        const resposta = await fetch(url, {

            ...configuracao,

            credentials: "same-origin",

            headers: {
                ...(configuracao.headers || {})
            }

        });

        const conteudo = await resposta.text();

        let dados = {};

        if (conteudo) {

            try {

                dados = JSON.parse(conteudo);

            } catch {

                dados = {
                    detail: conteudo
                };

            }

        }

        if (!resposta.ok) {

            const mensagem =
                dados.detail ||
                dados.mensagem ||
                dados.message ||
                `Erro HTTP ${resposta.status}`;

            throw new Error(
                typeof mensagem === "string"
                    ? mensagem
                    : JSON.stringify(mensagem)
            );

        }

        return dados;

    }


    // =========================================
    // 7. CARREGAR EMPRESAS
    // =========================================

    async function carregarOperacoes() {

        elementos.empresa.innerHTML = `
            <option value="">Carregando empresas...</option>
        `;

        try {

            const dados = await requisicao(
                `${API}/operacoes`
            );

            operacoes = dados.operacoes || [];

            elementos.empresa.innerHTML = `
                <option value="">Selecione uma empresa</option>
                <option value="LOTE">LOTE</option>
            `;

            operacoes.forEach(item => {

                const option = document.createElement("option");

                option.value = item.empresa;
                option.textContent = item.nome;

                elementos.empresa.appendChild(option);

            });

        } catch (erro) {

            console.error(
                "[OP-Funnel] Erro ao carregar empresas:",
                erro
            );

            elementos.empresa.innerHTML = `
                <option value="">Erro ao carregar empresas</option>
                <option value="LOTE">LOTE</option>
            `;

            mostrarFeedback(
                "Não foi possível carregar as empresas.",
                "error"
            );

        }

    }


    // =========================================
    // 8. IDENTIFICAR MODO DE IMPORTAÇÃO
    // =========================================

    function importacaoEmLote() {

        return elementos.empresa.value === VALOR_LOTE;

    }


    function atualizarModoImportacao() {

        const lote = importacaoEmLote();

        const containerCessaoData = elementos.cessao.closest(
            ".import-form-grid"
        );

        if (containerCessaoData) {

            containerCessaoData.classList.toggle(
                "hidden",
                lote
            );

        }

        elementos.cessao.required = !lote;
        elementos.dataCessao.required = !lote;

        elementos.cessao.disabled = lote;
        elementos.dataCessao.disabled = lote;

        if (lote) {

            elementos.cessao.value = "";
            elementos.dataCessao.value = "";

            console.log(
                "[OP-Funnel] Modo de importação em lote ativado."
            );

        } else {

            console.log(
                "[OP-Funnel] Modo de importação individual ativado."
            );

        }

    }


    elementos.empresa.addEventListener("change", () => {

        atualizarModoImportacao();

        console.log(
            "[OP-Funnel] Empresa selecionada:",
            elementos.empresa.value
        );

    });

    // =========================================
    // 9. NAVEGAÇÃO ENTRE ABAS
    // =========================================

    elementos.tabs.forEach(tab => {

        tab.addEventListener("click", () => {

            const aba = tab.dataset.tab;

            elementos.tabs.forEach(item => {

                item.classList.toggle(
                    "active",
                    item === tab
                );

            });

            elementos.tabNova.classList.toggle(
                "hidden",
                aba !== "nova"
            );

            elementos.tabNova.classList.toggle(
                "active",
                aba === "nova"
            );

            elementos.tabHistorico.classList.toggle(
                "hidden",
                aba !== "historico"
            );

            elementos.tabHistorico.classList.toggle(
                "active",
                aba === "historico"
            );

            if (aba === "historico") {
                carregarHistorico();
            }

        });

    });


    // =========================================
    // 10. LIMPAR FEEDBACK
    // =========================================

    function limparFeedback() {

        const notificacao = document.querySelector(
            ".app-notification"
        );

        if (notificacao) {
            notificacao.classList.remove("show");
        }

    }


    // =========================================
    // 11. SELECIONAR ARQUIVO
    // =========================================

    function selecionarArquivo(arquivo) {

        limparFeedback();

        if (!arquivo) return;

        const extensao = arquivo.name
            .split(".")
            .pop()
            .toLowerCase();

        if (!["xlsx", "xls"].includes(extensao)) {

            limparArquivo();

            mostrarFeedback(
                "Formato inválido. Selecione um arquivo XLS ou XLSX.",
                "error"
            );

            return;

        }

        if (arquivo.size === 0) {

            limparArquivo();

            mostrarFeedback(
                "O arquivo selecionado está vazio.",
                "error"
            );

            return;

        }

        arquivoSelecionado = arquivo;

        elementos.arquivoNome.textContent = arquivo.name;

        elementos.arquivoTamanho.textContent =
            formatarTamanho(arquivo.size);

        elementos.arquivoSelecionado.classList.remove("hidden");

        elementos.uploadArea.classList.add("has-file");

    }


    // =========================================
    // 12. REMOVER ARQUIVO
    // =========================================

    function limparArquivo() {

        arquivoSelecionado = null;

        elementos.arquivo.value = "";

        elementos.arquivoNome.textContent = "";

        elementos.arquivoTamanho.textContent = "";

        elementos.arquivoSelecionado.classList.add("hidden");

        elementos.uploadArea.classList.remove(
            "has-file",
            "dragover"
        );

    }


    elementos.arquivo.addEventListener("change", () => {

        selecionarArquivo(
            elementos.arquivo.files[0]
        );

    });


    elementos.removerArquivo.addEventListener("click", () => {

        limparArquivo();

        limparFeedback();

    });


    // =========================================
    // 13. DRAG AND DROP
    // =========================================

    ["dragenter", "dragover"].forEach(evento => {

        elementos.uploadArea.addEventListener(evento, event => {

            event.preventDefault();

            event.stopPropagation();

            elementos.uploadArea.classList.add("dragover");

        });

    });


    ["dragleave", "drop"].forEach(evento => {

        elementos.uploadArea.addEventListener(evento, event => {

            event.preventDefault();

            event.stopPropagation();

            elementos.uploadArea.classList.remove("dragover");

        });

    });


    elementos.uploadArea.addEventListener("drop", event => {

        const arquivo = event.dataTransfer.files[0];

        selecionarArquivo(arquivo);

    });


    // =========================================
    // 14. ESTADO DO BOTÃO
    // =========================================

    function alterarEstadoImportacao(ativo) {

        importando = ativo;

        elementos.btnImportar.disabled = ativo;

        elementos.btnImportar.innerHTML = ativo
            ? "Processando importação..."
            : "<span>⇧</span> Importar planilha";

    }


    // =========================================
    // 15. VALIDAR FORMULÁRIO
    // =========================================

    function validarFormulario() {

        if (!elementos.empresa.value.trim()) {

            mostrarFeedback(
                "Selecione uma empresa ou LOTE.",
                "error"
            );

            elementos.empresa.focus();

            return false;

        }

        // No modo lote, empresa, cessão e data
        // serão identificadas diretamente pela planilha.

        if (!importacaoEmLote()) {

            if (!elementos.cessao.value.trim()) {

                mostrarFeedback(
                    "Informe a identificação da cessão.",
                    "error"
                );

                elementos.cessao.focus();

                return false;

            }

            if (!elementos.dataCessao.value) {

                mostrarFeedback(
                    "Informe a data da cessão.",
                    "error"
                );

                elementos.dataCessao.focus();

                return false;

            }

        }

        if (!arquivoSelecionado) {

            mostrarFeedback(
                "Selecione uma planilha para importar.",
                "error"
            );

            return false;

        }

        return true;

    }


    // =========================================
    // 16. EXIBIR RESULTADO DA IMPORTAÇÃO
    // =========================================

    function exibirResultado(resultado) {

        const total = numeroSeguro(resultado.total_registros);
        const importados = numeroSeguro(resultado.importados);
        const duplicados = numeroSeguro(resultado.duplicados);
        const reativados = numeroSeguro(resultado.reativados);

        // Indicadores

        elementos.resultadoTotal.textContent =
            formatarNumero(total);

        elementos.resultadoImportados.textContent =
            formatarNumero(importados);

        elementos.resultadoDuplicados.textContent =
            formatarNumero(duplicados);

        if (elementos.resultadoReativados) {
            elementos.resultadoReativados.textContent =
                formatarNumero(reativados);
        }

        // Mensagem

        elementos.resultadoMensagem.textContent =
            resultado.mensagem ||
            "O processamento da planilha foi finalizado.";

        // Status

        const status = String(resultado.status || "Concluído");

        elementos.resultadoStatus.textContent = status;

        let classeStatus = "badge-success";

        const statusNormalizado = normalizarTexto(status);

        if (
            statusNormalizado.includes("erro") ||
            statusNormalizado.includes("falha")
        ) {
            classeStatus = "badge-danger";

        } else if (
            statusNormalizado.includes("parcial") ||
            statusNormalizado.includes("aviso")
        ) {
            classeStatus = "badge-warning";
        }

        elementos.resultadoStatus.className =
            `badge ${classeStatus}`;

        // Erros

        const erros = obterErros(resultado.erros);

        elementos.listaErros.innerHTML = "";

        if (erros.length) {

            erros.forEach(erro => {

                const li = document.createElement("li");

                li.textContent = erro;

                elementos.listaErros.appendChild(li);

            });

            elementos.resultadoErros.classList.remove("hidden");

        } else {

            elementos.resultadoErros.classList.add("hidden");

        }

        // Avisos

        const avisos = obterErros(resultado.avisos);

        if (elementos.listaAvisos && elementos.resultadoAvisos) {

            elementos.listaAvisos.innerHTML = "";

            if (avisos.length) {

                avisos.forEach(aviso => {

                    const li = document.createElement("li");

                    li.textContent = aviso;

                    elementos.listaAvisos.appendChild(li);

                });

                elementos.resultadoAvisos.classList.remove("hidden");

            } else {

                elementos.resultadoAvisos.classList.add("hidden");

            }

        }

        // Mostrar resultado

        elementos.resultado.classList.remove("hidden");

        elementos.resultado.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });

    }

    // =========================================
    // 17. IMPORTAR PLANILHA
    // =========================================

    async function importarPlanilha() {

        if (importando) return;

        limparFeedback();

        if (!validarFormulario()) return;

        const lote = importacaoEmLote();

        const formData = new FormData();

        formData.append(
            "empresa",
            lote ? "LOTE" : elementos.empresa.value.trim()
        );

        formData.append(
            "cessao",
            lote ? "LOTE" : elementos.cessao.value.trim()
        );

        formData.append(
            "data_cessao",
            lote
                ? "2000-01-01"
                : elementos.dataCessao.value
        );

        formData.append(
            "arquivo",
            arquivoSelecionado,
            arquivoSelecionado.name
        );

        alterarEstadoImportacao(true);

        elementos.resultado.classList.add("hidden");

        try {

            const resultado = await requisicao(
                `${API}/upload`,
                {
                    method: "POST",
                    body: formData
                }
            );

            exibirResultado(resultado);

            limparArquivo();

            await carregarHistorico();

            notificar(
                "Importação processada com sucesso.",
                "success"
            );

        } catch (erro) {

            console.error(
                "[OP-Funnel] Erro na importação:",
                erro
            );

            mostrarFeedback(
                `Erro durante a importação: ${erro.message}`,
                "error"
            );

        } finally {

            alterarEstadoImportacao(false);

        }

    }


    // =========================================
    // 18. EVENTO DO FORMULÁRIO
    // =========================================

    elementos.form.addEventListener("submit", event => {

        event.preventDefault();

        importarPlanilha();

    });


    
// =========================================
// 19. STATUS DAS IMPORTAÇÕES
// =========================================

function obterClasseStatus(status) {

    const normalizado = normalizarTexto(status);

    if (
        normalizado.includes("erro") ||
        normalizado.includes("falha")
    ) {
        return "badge-danger";
    }

    if (
        normalizado.includes("parcial") ||
        normalizado.includes("aviso")
    ) {
        return "badge-warning";
    }

    if (normalizado.includes("cancelado")) {
        return "badge-neutral";
    }

    if (
        normalizado.includes("sucesso") ||
        normalizado.includes("concluido")
    ) {
        return "badge-success";
    }

    return "badge-neutral";
}


// =========================================
// 20. CARREGAR HISTÓRICO
// =========================================

async function carregarHistorico() {

    elementos.historicoBody.innerHTML = `
        <tr>
            <td colspan="8" class="text-center">
                Carregando histórico...
            </td>
        </tr>
    `;

    elementos.historicoVazio.classList.add("hidden");

    try {

        const dados = await requisicao(
            `${API}/historico`
        );

        historico = dados.historico || [];

        renderizarHistorico();

    } catch (erro) {

        console.error(
            "[OP-Funnel] Erro ao carregar histórico:",
            erro
        );

        elementos.historicoBody.innerHTML = `
            <tr>
                <td colspan="8" class="text-center">
                    Erro ao carregar histórico.
                </td>
            </tr>
        `;

        elementos.historicoVazio.classList.add("hidden");

        throw erro;
    }
}


// =========================================
// 21. RENDERIZAR HISTÓRICO
// =========================================

function renderizarHistorico() {

    const filtro = normalizarTexto(
        elementos.filtroHistorico.value
    );

    const registrosFiltrados = historico.filter(registro => {

        const campos = [
            registro.id,
            registro.usuario_nome,
            registro.arquivo_origem,
            registro.empresa,
            registro.operacao_id,
            registro.cessao,
            registro.status
        ];

        return campos.some(campo => {
            return normalizarTexto(campo).includes(filtro);
        });
    });

    elementos.historicoBody.innerHTML = "";

    if (!registrosFiltrados.length) {

        if (!historico.length && !filtro) {

            elementos.historicoVazio.classList.remove("hidden");

        } else {

            elementos.historicoVazio.classList.add("hidden");

            elementos.historicoBody.innerHTML = `
                <tr>
                    <td colspan="8" class="text-center">
                        Nenhuma importação encontrada.
                    </td>
                </tr>
            `;
        }

        return;
    }

    elementos.historicoVazio.classList.add("hidden");

    registrosFiltrados.forEach(registro => {

        const tr = document.createElement("tr");

        const statusClasse = obterClasseStatus(
            registro.status
        );

        tr.innerHTML = `

            <td>
                <strong>
                    #${escaparHTML(registro.id)}
                </strong>
            </td>

            <td>
                ${formatarDataHora(registro.criado_em)}
            </td>

            <td>
                <strong>
                    ${escaparHTML(registro.empresa || "—")}
                </strong>

                <br>

                <span class="text-muted">
                    ${escaparHTML(registro.operacao_id || "—")}
                </span>
            </td>

            <td>
                ${escaparHTML(registro.cessao || "—")}
            </td>

            <td>
                <span title="${escaparHTML(registro.arquivo_origem || "")}">
                    ${escaparHTML(registro.arquivo_origem || "—")}
                </span>
            </td>

            <td>
                ${formatarNumero(registro.total_registros)}
            </td>

            <td>
                <span class="badge ${statusClasse}">
                    ${escaparHTML(registro.status || "—")}
                </span>
            </td>

            <td>
                <button
                    type="button"
                    class="btn btn-secondary btn-detalhes"
                    data-id="${Number(registro.id)}"
                >
                    Detalhes
                </button>

                ${
                    normalizarTexto(registro.status) === "concluida"
                    && numeroSeguro(registro.importados) > 0
                    ? `
                        <button
                            type="button"
                            class="btn btn-danger btn-cancelar-importacao"
                            data-id="${Number(registro.id)}"
                            title="Excluir os registros deste lote"
                        >
                            Excluir lote
                        </button>
                    `
                    : ""
                }
            </td>
        `;

        elementos.historicoBody.appendChild(tr);
    });
}


// =========================================
// 22. PESQUISAR HISTÓRICO
// =========================================

elementos.filtroHistorico.addEventListener(
    "input",
    renderizarHistorico
);


// =========================================
// 23. EXCLUIR LOTE DE IMPORTAÇÃO
// =========================================

async function cancelarImportacao(importacaoId, botao) {

    if (cancelandoImportacao) return;

    const registro = historico.find(
        item => Number(item.id) === Number(importacaoId)
    );

    if (!registro) {

        mostrarFeedback(
            "Importação não encontrada no histórico.",
            "error"
        );

        return;
    }

    const confirmacao = window.confirm(
        `ATENÇÃO!\n\n` +
        `Você está prestes a excluir os registros importados deste lote.\n\n` +
        `Empresa: ${registro.empresa || "—"}\n` +
        `Cessão: ${registro.cessao || "—"}\n` +
        `Arquivo: ${registro.arquivo_origem || "—"}\n` +
        `Registros importados: ${formatarNumero(registro.importados)}\n\n` +
        `Essa operação não poderá ser desfeita.\n` +
        `O histórico será mantido com status "cancelado pelo usuário".\n\n` +
        `Deseja realmente continuar?`
    );

    if (!confirmacao) return;

    cancelandoImportacao = true;

    const textoOriginal = botao.textContent;

    botao.disabled = true;
    botao.textContent = "Excluindo...";

    try {

        const resultado = await requisicao(
            `${API}/historico/${importacaoId}/cancelar`,
            {
                method: "POST"
            }
        );

        notificar(
            resultado.mensagem ||
            "Lote excluído e histórico atualizado com sucesso.",
            "success"
        );

        await carregarHistorico();

    } catch (erro) {

        console.error(
            "[OP-Funnel] Erro ao excluir lote:",
            erro
        );

        mostrarFeedback(
            `Não foi possível excluir o lote: ${erro.message}`,
            "error"
        );

        botao.disabled = false;
        botao.textContent = textoOriginal;

    } finally {

        cancelandoImportacao = false;
    }
}


// =========================================
// 24. EVENTOS DOS BOTÕES DO HISTÓRICO
// =========================================

elementos.historicoBody.addEventListener(
    "click",
    event => {

        const botaoDetalhes = event.target.closest(
            ".btn-detalhes"
        );

        const botaoCancelar = event.target.closest(
            ".btn-cancelar-importacao"
        );

        if (botaoDetalhes) {

            const importacaoId = Number(
                botaoDetalhes.dataset.id
            );

            if (
                !Number.isInteger(importacaoId) ||
                importacaoId <= 0
            ) {
                return;
            }

            consultarDetalhes(importacaoId);

            return;
        }

        if (botaoCancelar) {

            const importacaoId = Number(
                botaoCancelar.dataset.id
            );

            if (
                !Number.isInteger(importacaoId) ||
                importacaoId <= 0
            ) {
                return;
            }

            cancelarImportacao(
                importacaoId,
                botaoCancelar
            );
        }
    }
);


// =========================================
// 25. ATUALIZAR HISTÓRICO
// =========================================

elementos.btnAtualizarHistorico.addEventListener(
    "click",
    async () => {

        elementos.btnAtualizarHistorico.disabled = true;

        elementos.btnAtualizarHistorico.textContent =
            "Atualizando...";

        try {

            await carregarHistorico();

            notificar(
                "Histórico atualizado.",
                "success"
            );

        } catch {

            notificar(
                "Não foi possível atualizar o histórico.",
                "error"
            );

        } finally {

            elementos.btnAtualizarHistorico.disabled = false;

            elementos.btnAtualizarHistorico.textContent =
                "↻ Atualizar";
        }
    }
);


// =========================================
// 26. ABRIR MODAL
// =========================================

function abrirModal() {

    elementos.modal.classList.remove("hidden");

    elementos.modal.setAttribute(
        "aria-hidden",
        "false"
    );

    document.body.style.overflow = "hidden";
}


// =========================================
// 27. FECHAR MODAL
// =========================================

function fecharModal() {

    elementos.modal.classList.add("hidden");

    elementos.modal.setAttribute(
        "aria-hidden",
        "true"
    );

    document.body.style.overflow = "";
}


elementos.btnFecharModal.addEventListener(
    "click",
    fecharModal
);


elementos.btnFecharModalFooter.addEventListener(
    "click",
    fecharModal
);


elementos.modal.addEventListener("click", event => {

    if (event.target === elementos.modal) {
        fecharModal();
    }
});


document.addEventListener("keydown", event => {

    if (
        event.key === "Escape" &&
        !elementos.modal.classList.contains("hidden")
    ) {
        fecharModal();
    }
});


// =========================================
// 28. PREENCHER CAMPO DO MODAL
// =========================================

function preencherDetalhe(elemento, valor) {

    elemento.textContent =
        valor !== null && valor !== undefined && valor !== ""
            ? valor
            : "—";
}


// =========================================
// 29. RENDERIZAR DETALHES
// =========================================

function renderizarDetalhes(dados) {

    preencherDetalhe(
        elementos.detalheId,
        `#${dados.id}`
    );

    preencherDetalhe(
        elementos.detalheUsuario,
        dados.usuario_nome
    );

    preencherDetalhe(
        elementos.detalheEmpresa,
        dados.empresa
    );

    preencherDetalhe(
        elementos.detalheOperacao,
        dados.operacao_id
    );

    preencherDetalhe(
        elementos.detalheCessao,
        dados.cessao
    );

    preencherDetalhe(
        elementos.detalheDataCessao,
        formatarData(dados.data_cessao)
    );

    preencherDetalhe(
        elementos.detalheTotal,
        formatarNumero(dados.total_registros)
    );

    preencherDetalhe(
        elementos.detalheImportados,
        formatarNumero(dados.importados)
    );

    preencherDetalhe(
        elementos.detalheDuplicados,
        formatarNumero(dados.duplicados)
    );

    preencherDetalhe(
        elementos.detalheStatus,
        dados.status
    );

    elementos.detalheStatus.className =
        `badge ${obterClasseStatus(dados.status)}`;

    preencherDetalhe(
        elementos.detalheArquivo,
        dados.arquivo_origem
    );

    const erros = obterErros(dados.erros);

    elementos.detalheErros.innerHTML = "";

    if (erros.length) {

        erros.forEach(erro => {

            const li = document.createElement("li");

            li.textContent = erro;

            elementos.detalheErros.appendChild(li);
        });

        elementos.detalheErrosContainer.classList.remove("hidden");

    } else {

        elementos.detalheErrosContainer.classList.add("hidden");
    }
}


// =========================================
// 30. CONSULTAR DETALHES DA IMPORTAÇÃO
// =========================================

async function consultarDetalhes(importacaoId) {

    elementos.modalLoading.textContent =
        "Carregando detalhes...";

    elementos.modalLoading.classList.remove("hidden");

    elementos.modalConteudo.classList.add("hidden");

    abrirModal();

    try {

        const dados = await requisicao(
            `${API}/historico/${importacaoId}`
        );

        renderizarDetalhes(dados);

        elementos.modalLoading.classList.add("hidden");

        elementos.modalConteudo.classList.remove("hidden");

    } catch (erro) {

        console.error(
            "[OP-Funnel] Erro ao consultar importação:",
            erro
        );

        elementos.modalLoading.textContent =
            `Não foi possível carregar os detalhes: ${erro.message}`;

        elementos.modalLoading.classList.remove("hidden");

        elementos.modalConteudo.classList.add("hidden");
    }
}


// =========================================
// 31. INICIALIZAÇÃO
// =========================================

async function inicializar() {

    await Promise.allSettled([

        carregarOperacoes(),

        carregarHistorico()

    ]);

    console.log(
        "[OP-Funnel] Módulo de importação inicializado."
    );
}


inicializar();

});
