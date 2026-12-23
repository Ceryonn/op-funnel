document.addEventListener("DOMContentLoaded", () => {

    "use strict";

    // ========================================================
    // ELEMENTOS
    // ========================================================

    const $ = id => document.getElementById(id);

    const form = $("formRelatorio3044");
    const dataInicio = $("dataInicio");
    const dataFim = $("dataFim");
    const btnGerar = $("btnGerar3044");

    const resultado = $("resultado3044");
    const loading = $("loading3044");
    const mensagem = $("mensagem3044");

    const periodoResultado = $("periodoResultado");
    const statusResultado = $("statusResultado");

    const totalOperacoes = $("totalOperacoes");
    const totalConcessoes = $("totalConcessoes");
    const totalCessoes = $("totalCessoes");
    const totalErros = $("totalErros");

    const listaErros = $("listaErros");
    const erros3044 = $("erros3044");

    const baixarZip = $("baixarZip3044");

    const sobreposicao = $("sobreposicao3044");
    const listaSobreposicoes = $("listaSobreposicoes3044");
    const btnCancelarSobreposicao = $("btnCancelarSobreposicao");
    const btnConfirmarRegeracao = $("btnConfirmarRegeracao3044");

    // ========================================================
    // VERIFICAÇÃO DOS ELEMENTOS PRINCIPAIS
    // ========================================================

    const obrigatorios = {
        form,
        dataInicio,
        dataFim,
        btnGerar,
        resultado,
        loading,
        mensagem,
        periodoResultado,
        statusResultado,
        totalOperacoes,
        totalConcessoes,
        totalCessoes,
        totalErros,
        listaErros,
        erros3044,
        baixarZip
    };

    const ausentes = Object.entries(obrigatorios)
        .filter(([_, elemento]) => !elemento)
        .map(([nome]) => nome);

    if (ausentes.length) {
        console.error(
            "CADOC 3044: elementos HTML não encontrados:",
            ausentes
        );
        return;
    }

    // ========================================================
    // ESTADO
    // ========================================================

    let arquivoZipGerado = null;
    let periodoSolicitado = null;
    let lotesHistorico = [];

    // ========================================================
    // FORMATAÇÃO
    // ========================================================

    function formatarData(data) {

        if (!data) return "-";

        const partes = String(data)
            .substring(0, 10)
            .split("-");

        if (partes.length !== 3) return data;

        return `${partes[2]}/${partes[1]}/${partes[0]}`;
    }

    function formatarDataHora(data) {

        if (!data) return "-";

        const valor = String(data);

        if (valor.includes("T")) {

            const [dataParte, horaParte] = valor.split("T");

            return `${formatarData(dataParte)} ${horaParte.substring(0, 8)}`;
        }

        return formatarData(valor);
    }

    function formatarValor(valor) {

        if (valor === null || valor === undefined) {
            return "-";
        }

        const numero = Number(valor);

        if (!Number.isFinite(numero)) {
            return String(valor);
        }

        return numero.toLocaleString("pt-BR", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    }

    // ========================================================
    // REQUISIÇÕES
    // ========================================================

    async function requisicao(url, opcoes = {}) {

        const resposta = await fetch(url, {
            ...opcoes,
            headers: {
                Accept: "application/json",
                ...(opcoes.headers || {})
            }
        });

        const tipoConteudo =
            resposta.headers.get("content-type") || "";

        let dados = null;

        if (tipoConteudo.includes("application/json")) {
            dados = await resposta.json();
        } else {
            dados = await resposta.text();
        }

        if (!resposta.ok) {

            let detalhe = "Erro inesperado.";

            if (typeof dados === "string") {
                detalhe = dados;

            } else if (typeof dados === "object" && dados !== null) {

                const mensagemErro =
                    dados.detail ||
                    dados.mensagem ||
                    dados.message;

                if (typeof mensagemErro === "string") {
                    detalhe = mensagemErro;

                } else if (mensagemErro && typeof mensagemErro === "object") {
                    detalhe =
                        mensagemErro.mensagem ||
                        mensagemErro.message ||
                        mensagemErro.erro ||
                        JSON.stringify(mensagemErro);

                } else {
                    detalhe = JSON.stringify(dados);
                }
            }

            throw new Error(
                detalhe || `Erro HTTP ${resposta.status}`
            );
        }
        return dados;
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
        mensagem.className = "report-message";
        mensagem.hidden = true;
    }

    // ========================================================
    // CARREGAMENTO
    // ========================================================

    function definirCarregamento(ativo) {

        loading.hidden = !ativo;
        btnGerar.disabled = ativo;

        btnGerar.innerHTML = ativo
            ? "<span>↻</span> Processando..."
            : "<span>↻</span> Gerar relatório";
    }

    // ========================================================
    // LIMPAR RESULTADO
    // ========================================================

    function limparResultado() {

        resultado.hidden = true;
        listaErros.hidden = true;

        erros3044.replaceChildren();

        arquivoZipGerado = null;
        baixarZip.disabled = true;
    }

    // ========================================================
    // VALIDAR PERÍODO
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
    // APRESENTAR ERROS
    // ========================================================

    function apresentarErros(errosJson, errosExcel) {

        const erros = [
            ...(errosJson || []).map(erro => ({
                origem: "JSON",
                ...erro
            })),

            ...(errosExcel || []).map(erro => ({
                origem: "EXCEL",
                ...erro
            }))
        ];

        totalErros.textContent = erros.length;

        if (!erros.length) {

            listaErros.hidden = true;
            return;
        }

        listaErros.hidden = false;
        erros3044.replaceChildren();

        erros.forEach(erro => {

            const item = document.createElement("li");

            const identificacao =
                erro.operacao_id || "Operação não identificada";

            const descricao =
                erro.erro ||
                erro.mensagem ||
                "Erro não detalhado";

            item.textContent =
                `[${erro.origem}] ${identificacao}: ${descricao}`;

            erros3044.appendChild(item);
        });
    }

    // ========================================================
    // APRESENTAR RESULTADO
    // ========================================================

    function apresentarResultado(dados) {

        resultado.hidden = false;

        periodoResultado.textContent =
            `Período: ${formatarData(dados.periodo.inicio)} até ${formatarData(dados.periodo.fim)}`;

        totalOperacoes.textContent =
            dados.total_geradas ?? 0;

        totalConcessoes.textContent =
            dados.total_json ?? 0;

        totalCessoes.textContent =
            dados.total_excel ?? 0;

        apresentarErros(
            dados.erros_json,
            dados.erros_excel
        );

        const quantidadeErros =
            Number(totalErros.textContent) || 0;

        if (quantidadeErros > 0) {

            statusResultado.textContent =
                "Concluído com ocorrências";

            statusResultado.style.background = "#fff4e5";
            statusResultado.style.color = "#9a6415";
            statusResultado.style.borderColor = "#f0dfbd";

        } else {

            statusResultado.textContent = "Concluído";

            statusResultado.style.background = "#eaf5ee";
            statusResultado.style.color = "#287344";
            statusResultado.style.borderColor = "#d3ead9";
        }

        arquivoZipGerado = dados.arquivo_zip || null;

        baixarZip.disabled = !arquivoZipGerado;
    }

    // ========================================================
    // GERAR RELATÓRIO
    // ========================================================

    async function gerarRelatorio() {

        if (!validarPeriodo()) return;

        limparMensagem();
        limparResultado();

        definirCarregamento(true);

        periodoSolicitado = {
            inicio: dataInicio.value,
            fim: dataFim.value
        };

        const parametros = new URLSearchParams({
            data_inicio: periodoSolicitado.inicio,
            data_fim: periodoSolicitado.fim
        });

        try {

            const dados = await requisicao(
                `/relatorio-3044/gerar?${parametros.toString()}`,
                {
                    method: "POST"
                }
            );

            if (!dados.sucesso) {

                const bloqueados = dados.bloqueados || [];

                const mensagemErro =
                    dados.mensagem ||
                    "Não foi possível gerar o relatório.";

                if (bloqueados.length) {
                    throw new Error(
                        `${mensagemErro} Eventos bloqueados: ${bloqueados.length}.`
                    );
                }

                throw new Error(mensagemErro);
            }

            apresentarResultado(dados);

            mostrarMensagem(
                dados.mensagem ||
                "Relatório CADOC 3044 gerado com sucesso.",
                "success"
            );

            await atualizarHistorico();

        } catch (erro) {

            console.error("Erro ao gerar CADOC 3044:", erro);

            mostrarMensagem(erro.message);

        } finally {

            definirCarregamento(false);
        }
    }

    // ========================================================
    // DOWNLOAD DE ARQUIVO
    // ========================================================

    async function baixarArquivo(nomeArquivo) {

        if (!nomeArquivo) {
            throw new Error("Arquivo não informado.");
        }

        const url =
            `/relatorio-3044/download/${encodeURIComponent(nomeArquivo)}`;

        const resposta = await fetch(url);

        if (!resposta.ok) {

            let detalhe = "Erro ao baixar o arquivo.";

            try {
                const dados = await resposta.json();
                detalhe = dados.detail || detalhe;
            } catch (_) {}

            throw new Error(detalhe);
        }

        const blob = await resposta.blob();

        const urlTemporaria =
            URL.createObjectURL(blob);

        const link = document.createElement("a");

        link.href = urlTemporaria;
        link.download = nomeArquivo;

        document.body.appendChild(link);

        link.click();
        link.remove();

        setTimeout(() => {
            URL.revokeObjectURL(urlTemporaria);
        }, 1000);
    }

    // ========================================================
    // DOWNLOAD DO ZIP GERADO
    // ========================================================

    async function baixarArquivoZip() {

        if (!arquivoZipGerado) {

            mostrarMensagem(
                "Gere o relatório antes de realizar o download."
            );

            return;
        }

        baixarZip.disabled = true;

        try {

            await baixarArquivo(arquivoZipGerado);

        } catch (erro) {

            console.error("Erro no download:", erro);
            mostrarMensagem(erro.message);

        } finally {

            baixarZip.disabled = !arquivoZipGerado;
        }
    }

    // ========================================================
    // EVENTOS DA GERAÇÃO
    // ========================================================

    form.addEventListener("submit", evento => {

        evento.preventDefault();
        gerarRelatorio();
    });

    baixarZip.addEventListener(
        "click",
        baixarArquivoZip
    );

    // ========================================================
    // SOBREPOSIÇÃO
    // ========================================================

    if (sobreposicao) {
        sobreposicao.hidden = true;
    }

    if (listaSobreposicoes) {
        listaSobreposicoes.replaceChildren();
    }

    if (btnCancelarSobreposicao) {
        btnCancelarSobreposicao.addEventListener("click", () => {
            sobreposicao.hidden = true;
        });
    }

    if (btnConfirmarRegeracao) {
        btnConfirmarRegeracao.disabled = true;
    }

    // ========================================================
    // ELEMENTOS DO HISTÓRICO
    // ========================================================

    const btnAtualizarHistorico = $("btnAtualizarHistorico3044");
    const historicoTotal = $("historicoTotalLotes");
    const historicoPendentes = $("historicoPendentes");
    const historicoEnviados = $("historicoEnviados");

    const filtroStatus = $("filtroStatus3044");
    const filtroUsuario = $("filtroUsuario3044");

    const tabelaHistorico = $("tabelaHistorico3044");
    const historicoVazio = $("historicoVazio3044");

    const modal = $("modalLote3044");
    const modalTitulo = $("modalLoteTitulo");
    const detalhesLote = $("detalhesLote3044");
    const fecharModal = $("fecharModalLote3044");

    const areaConfirmarEnvio = $("areaConfirmarEnvio3044");
    const formConfirmarEnvio = $("formConfirmarEnvio3044");
    const loteIdEnvio = $("loteIdEnvio3044");
    const protocoloBacen = $("protocoloBacen3044");
    const btnConfirmarEnvio = $("btnConfirmarEnvio3044");

    const obrigatoriosHistorico = {
        btnAtualizarHistorico,
        historicoTotal,
        historicoPendentes,
        historicoEnviados,
        filtroStatus,
        filtroUsuario,
        tabelaHistorico,
        historicoVazio,
        modal,
        modalTitulo,
        detalhesLote,
        fecharModal,
        areaConfirmarEnvio,
        formConfirmarEnvio,
        loteIdEnvio,
        protocoloBacen,
        btnConfirmarEnvio
    };

    const ausentesHistorico = Object.entries(obrigatoriosHistorico)
        .filter(([_, elemento]) => !elemento)
        .map(([nome]) => nome);

    if (ausentesHistorico.length) {

        console.error(
            "CADOC 3044: elementos não encontrados:",
            ausentesHistorico
        );

        return;
    }


        // ========================================================
    // STATUS
    // ========================================================

    function obterStatus(lote) {

        if (lote.status === "SUBSTITUIDO") {
            return "SUBSTITUIDO";
        }

        return lote.enviado ? "ENVIADO" : "PENDENTE";
    }

    function textoStatus(status) {

        const textos = {
            PENDENTE: "Aguardando envio",
            ENVIADO: "Enviado",
            SUBSTITUIDO: "Substituído"
        };

        return textos[status] || status;
    }

    // ========================================================
    // INDICADORES
    // ========================================================

    function atualizarIndicadores() {

        historicoTotal.textContent = lotesHistorico.length;

        historicoPendentes.textContent =
            lotesHistorico.filter(
                lote => obterStatus(lote) === "PENDENTE"
            ).length;

        historicoEnviados.textContent =
            lotesHistorico.filter(
                lote => obterStatus(lote) === "ENVIADO"
            ).length;
    }

    // ========================================================
    // CÉLULAS DA TABELA
    // ========================================================

    function criarCelula(valor, classe = "") {

        const td = document.createElement("td");

        td.textContent =
            valor === null || valor === undefined || valor === ""
                ? "-"
                : String(valor);

        if (classe) {
            td.className = classe;
        }

        return td;
    }


    // ========================================================
    // EXCLUIR / CANCELAR LOTE
    // ========================================================

    async function cancelarLote(lote, botao) {

        if (!lote || !lote.id) {
            mostrarMensagem("Não foi possível identificar o lote.");
            return;
        }

        // Validar novamente antes de chamar a API
        if (lote.enviado || lote.status !== "ATIVO") {

            mostrarMensagem(
                "Somente lotes ativos e ainda não enviados podem ser cancelados."
            );

            return;
        }

        const confirmar = window.confirm(
            `Deseja realmente cancelar o lote #${lote.id}?\n\n` +
            `Período: ${formatarData(lote.data_inicio)} até ${formatarData(lote.data_fim)}\n\n` +
            "Esta ação excluirá o lote, seus eventos e os arquivos gerados.\n\n" +
            "Os eventos poderão ser gerados novamente.\n\n" +
            "Esta operação não poderá ser desfeita."
        );

        if (!confirmar) return;

        botao.disabled = true;
        botao.textContent = "Cancelando...";

        try {

            const dados = await requisicao(
                `/relatorio-3044/historico/${lote.id}`,
                {
                    method: "DELETE"
                }
            );

            mostrarMensagem(
                dados.mensagem ||
                `Lote #${lote.id} cancelado com sucesso.`,
                "success"
            );

            // Atualizar tabela e indicadores
            await atualizarHistorico();

        } catch (erro) {

            console.error(
                "Erro ao cancelar lote:",
                erro
            );

            mostrarMensagem(
                erro.message ||
                "Não foi possível cancelar o lote."
            );

            botao.disabled = false;
            botao.textContent = "Cancelar lote";
        }
    }

    // ========================================================
    // RENDERIZAR HISTÓRICO
    // ========================================================

    function renderizarHistorico() {

        const statusFiltro = filtroStatus.value;
        const usuarioFiltro =
            filtroUsuario.value.trim().toLowerCase();

        const filtrados = lotesHistorico.filter(lote => {

            const status = obterStatus(lote);

            const usuario = String(
                lote.usuario_nome || ""
            ).toLowerCase();

            return (
                (!statusFiltro || status === statusFiltro) &&
                (!usuarioFiltro || usuario.includes(usuarioFiltro))
            );
        });

        tabelaHistorico.replaceChildren();

        historicoVazio.hidden = filtrados.length > 0;

        if (!filtrados.length) {

            const tr = document.createElement("tr");

            const td = criarCelula(
                "Nenhum lote encontrado.",
                "history-empty"
            );

            td.colSpan = 8;

            tr.appendChild(td);
            tabelaHistorico.appendChild(tr);

            return;
        }

        filtrados.forEach(lote => {

            const tr = document.createElement("tr");
            const status = obterStatus(lote);

            tr.appendChild(criarCelula(`#${lote.id}`));

            tr.appendChild(criarCelula(
                `${formatarData(lote.data_inicio)} até ${formatarData(lote.data_fim)}`
            ));

            tr.appendChild(criarCelula(lote.usuario_nome));

            tr.appendChild(criarCelula(
                formatarDataHora(lote.gerado_em)
            ));

            tr.appendChild(criarCelula(
                lote.gerado ? "Gerado" : "Não gerado"
            ));

            tr.appendChild(criarCelula(
                textoStatus(status),
                `history-status ${status.toLowerCase()}`
            ));

            tr.appendChild(criarCelula(lote.protocolo_bacen));


            // AÇÕES

            const tdAcoes = document.createElement("td");

            // BOTÃO DETALHES

            const btnDetalhes = document.createElement("button");

            btnDetalhes.type = "button";
            btnDetalhes.className = "btn-secondary";
            btnDetalhes.textContent = "Detalhes";

            btnDetalhes.addEventListener("click", () => {
                abrirDetalhesLote(lote.id);
            });

            tdAcoes.appendChild(btnDetalhes);

            // BOTÃO CANCELAR LOTE

            const podeCancelar =
                !lote.enviado &&
                lote.status === "ATIVO";

            if (podeCancelar) {

                const btnCancelar = document.createElement("button");

                btnCancelar.type = "button";
                btnCancelar.className = "btn-secondary btn-cancelar-lote";

                btnCancelar.textContent = "Cancelar lote";

                btnCancelar.style.marginLeft = "8px";
                btnCancelar.style.color = "#c0392b";
                btnCancelar.style.borderColor = "#e5bcbc";

                btnCancelar.addEventListener("click", () => {
                    cancelarLote(lote, btnCancelar);
                });

                tdAcoes.appendChild(btnCancelar);
            }

            tr.appendChild(tdAcoes);

            tabelaHistorico.appendChild(tr);
        });
    }

    // ========================================================
    // CONSULTAR HISTÓRICO
    // ========================================================

    async function atualizarHistorico() {

        btnAtualizarHistorico.disabled = true;

        tabelaHistorico.innerHTML = `
            <tr>
                <td colspan="8" class="history-empty">
                    Consultando histórico...
                </td>
            </tr>
        `;

        try {

            const dados = await requisicao(
                "/relatorio-3044/historico"
            );

            lotesHistorico = Array.isArray(dados.lotes)
                ? dados.lotes
                : [];

            atualizarIndicadores();
            renderizarHistorico();

        } catch (erro) {

            console.error(
                "Erro ao consultar histórico:",
                erro
            );

            tabelaHistorico.replaceChildren();

            const tr = document.createElement("tr");

            const td = criarCelula(
                erro.message,
                "history-empty"
            );

            td.colSpan = 8;

            tr.appendChild(td);
            tabelaHistorico.appendChild(tr);

        } finally {

            btnAtualizarHistorico.disabled = false;
        }
    }

    // ========================================================
    // ABRIR DETALHES DO LOTE
    // ========================================================

    async function abrirDetalhesLote(id) {

        modal.hidden = false;

        modalTitulo.textContent = `Lote #${id}`;

        detalhesLote.textContent =
            "Carregando informações do lote...";

        areaConfirmarEnvio.hidden = true;
        loteIdEnvio.value = "";

        try {

            const dados = await requisicao(
                `/relatorio-3044/historico/${id}`
            );

            apresentarDetalhesLote(
                dados.lote,
                dados.total_eventos ?? 0
            );

        } catch (erro) {

            console.error(
                "Erro ao consultar detalhes:",
                erro
            );

            detalhesLote.textContent = erro.message;
        }
    }

    // ========================================================
    // APRESENTAR DETALHES DO LOTE
    // ========================================================

    function apresentarDetalhesLote(lote, totalEventos) {

        if (!lote) {

            detalhesLote.textContent =
                "O backend não retornou os dados do lote.";

            return;
        }

        detalhesLote.replaceChildren();

        // ----------------------------------------------------
        // INFORMAÇÕES DO LOTE
        // ----------------------------------------------------

        const informacoes = [

            ["Identificação", `#${lote.id}`],

            ["Período",
                `${formatarData(lote.data_inicio)} até ${formatarData(lote.data_fim)}`
            ],

            ["Responsável pela geração", lote.usuario_nome],

            ["Gerado em", formatarDataHora(lote.gerado_em)],

            ["Responsável pelo envio", lote.usuario_envio_nome],

            ["Enviado em", formatarDataHora(lote.enviado_em)],

            ["Status", textoStatus(obterStatus(lote))],

            ["Protocolo BACEN", lote.protocolo_bacen],

            ["Arquivo ZIP", lote.arquivo_zip]

        ];

        const tabela = document.createElement("table");

        tabela.className = "history-table";

        const tbody = document.createElement("tbody");

        informacoes.forEach(([titulo, valor]) => {

            const tr = document.createElement("tr");

            const th = document.createElement("th");
            const td = document.createElement("td");

            th.textContent = titulo;

            td.textContent =
                valor === null || valor === undefined || valor === ""
                    ? "-"
                    : String(valor);

            tr.append(th, td);

            tbody.appendChild(tr);
        });

        tabela.appendChild(tbody);

        detalhesLote.appendChild(tabela);

        // ----------------------------------------------------
        // RESUMO DOS EVENTOS
        // ----------------------------------------------------

        const resumo = document.createElement("div");

        resumo.className = "history-event-summary";

        resumo.style.marginTop = "20px";
        resumo.style.padding = "15px";
        resumo.style.borderRadius = "8px";
        resumo.style.background = "#f5f7fa";

        const tituloEventos = document.createElement("h3");

        tituloEventos.textContent = "Eventos do lote";

        tituloEventos.style.margin = "0 0 8px 0";

        const quantidadeEventos = document.createElement("p");

        quantidadeEventos.textContent =
            `Total de eventos registrados: ${Number(totalEventos) || 0}`;

        quantidadeEventos.style.margin = "0";

        resumo.append(
            tituloEventos,
            quantidadeEventos
        );

        detalhesLote.appendChild(resumo);

        // ----------------------------------------------------
        // DOWNLOAD NOVAMENTE
        // ----------------------------------------------------

        const areaDownload = document.createElement("div");

        areaDownload.style.marginTop = "20px";

        const btnDownload = document.createElement("button");

        btnDownload.type = "button";
        btnDownload.className = "btn-secondary";

        btnDownload.textContent = "Baixar lote novamente";

        btnDownload.disabled = !lote.arquivo_zip;

        btnDownload.addEventListener("click", async () => {

            btnDownload.disabled = true;
            btnDownload.textContent = "Preparando download...";

            try {

                await baixarArquivo(lote.arquivo_zip);

                btnDownload.textContent = "Baixar lote novamente";

            } catch (erro) {

                console.error(
                    "Erro ao baixar lote histórico:",
                    erro
                );

                mostrarMensagem(erro.message);

                btnDownload.textContent = "Tentar novamente";

            } finally {

                btnDownload.disabled = !lote.arquivo_zip;
            }
        });

        areaDownload.appendChild(btnDownload);

        detalhesLote.appendChild(areaDownload);

        // ----------------------------------------------------
        // CONFIRMAÇÃO DE ENVIO
        // ----------------------------------------------------

        const podeEnviar =
            !lote.enviado &&
            lote.status === "ATIVO" &&
            Number(totalEventos) > 0;

        areaConfirmarEnvio.hidden = !podeEnviar;

        if (podeEnviar) {

            loteIdEnvio.value = lote.id;
            protocoloBacen.value = "";
        }
    }


        // ========================================================
    // FECHAR MODAL
    // ========================================================

    function fecharDetalhes() {

        modal.hidden = true;

        loteIdEnvio.value = "";
        protocoloBacen.value = "";
    }

    fecharModal.addEventListener(
        "click",
        fecharDetalhes
    );

    modal.addEventListener("click", evento => {

        if (evento.target === modal) {
            fecharDetalhes();
        }
    });

    document.addEventListener("keydown", evento => {

        if (evento.key === "Escape" && !modal.hidden) {
            fecharDetalhes();
        }
    });

    // ========================================================
    // CONFIRMAR ENVIO AO BACEN
    // ========================================================

    formConfirmarEnvio.addEventListener(
        "submit",
        async evento => {

            evento.preventDefault();

            const id = loteIdEnvio.value;
            const protocolo = protocoloBacen.value.trim();

            if (!id) {

                mostrarMensagem(
                    "Não foi possível identificar o lote."
                );

                return;
            }

            if (!protocolo) {

                protocoloBacen.focus();
                return;
            }

            btnConfirmarEnvio.disabled = true;

            btnConfirmarEnvio.textContent =
                "Registrando envio...";

            try {

                const dados = await requisicao(
                    `/relatorio-3044/historico/${id}/enviar`,
                    {
                        method: "POST",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        body: JSON.stringify({
                            protocolo_bacen: protocolo
                        })
                    }
                );

                fecharDetalhes();

                mostrarMensagem(
                    dados.mensagem ||
                    "Envio ao BACEN registrado com sucesso.",
                    "success"
                );

                await atualizarHistorico();

            } catch (erro) {

                console.error(
                    "Erro ao confirmar envio:",
                    erro
                );

                mostrarMensagem(erro.message);

            } finally {

                btnConfirmarEnvio.disabled = false;

                btnConfirmarEnvio.textContent =
                    "Confirmar envio";
            }
        }
    );

    // ========================================================
    // FILTROS
    // ========================================================

    filtroStatus.addEventListener(
        "change",
        renderizarHistorico
    );

    filtroUsuario.addEventListener(
        "input",
        renderizarHistorico
    );

    // ========================================================
    // ATUALIZAR HISTÓRICO
    // ========================================================

    btnAtualizarHistorico.addEventListener(
        "click",
        atualizarHistorico
    );

    // ========================================================
    // ESTADO INICIAL
    // ========================================================

    limparResultado();

    limparMensagem();

    definirCarregamento(false);

    atualizarHistorico();

});
