
document.addEventListener("DOMContentLoaded", () => {

    "use strict";

    // =====================================================
    // ELEMENTOS
    // =====================================================

    const $ = id => document.getElementById(id);

    const painel = $("adminPanel");

    if (!painel) return;

    const usuarioAtualId = Number(
        painel.dataset.currentUserId
    );

    const mensagem = $("adminMensagem");
    const listaUsuarios = $("listaUsuariosAdmin");

    const btnAtualizar = $("btnAtualizarAdmin");

    const filtroBusca = $("filtroBuscaAdmin");
    const filtroNivel = $("filtroNivelAdmin");
    const filtroStatus = $("filtroStatusAdmin");

    const totalTabela = $("totalUsuariosTabela");
    const resultadoFiltro = $("resultadoFiltroAdmin");

    const modal = $("modalUsuarioAdmin");
    const modalTitulo = $("modalUsuarioTitulo");
    const modalConteudo = $("modalUsuarioConteudo");
    const fecharModal = $("fecharModalAdmin");

    let usuarios = [];

    // =====================================================
    // FORMATAÇÃO
    // =====================================================

    function formatarDataHora(valor) {

        if (!valor) return "-";

        const data = new Date(valor);

        if (Number.isNaN(data.getTime())) {
            return "-";
        }

        return data.toLocaleString("pt-BR", {
            day: "2-digit",
            month: "2-digit",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit"
        });
    }

    function nomeNivel(nivel) {

        const niveis = {
            administrador: "Administrador",
            operador: "Operador",
            visualizador: "Visualizador"
        };

        return niveis[nivel] || nivel;
    }

    // =====================================================
    // MENSAGENS
    // =====================================================

    function mostrarMensagem(texto, tipo = "success") {

        mensagem.textContent = texto;
        mensagem.className = `admin-message ${tipo}`;
        mensagem.hidden = false;

        window.scrollTo({
            top: 0,
            behavior: "smooth"
        });

        if (tipo === "success") {
            setTimeout(() => {
                mensagem.hidden = true;
            }, 5000);
        }
    }

    // =====================================================
    // REQUISIÇÕES
    // =====================================================

    async function requisicao(url, opcoes = {}) {

        const resposta = await fetch(url, {
            credentials: "same-origin",
            ...opcoes,
            headers: {
                Accept: "application/json",
                ...(opcoes.headers || {})
            }
        });

        const tipo = resposta.headers.get("content-type") || "";

        let dados;

        if (tipo.includes("application/json")) {
            dados = await resposta.json();
        } else {
            dados = await resposta.text();
        }

        if (!resposta.ok) {

            let detalhe = "Não foi possível concluir a operação.";

            if (typeof dados === "object" && dados !== null) {
                detalhe = dados.detail || detalhe;
            } else if (typeof dados === "string" && dados) {
                detalhe = dados;
            }

            throw new Error(detalhe);
        }

        return dados;
    }

    // =====================================================
    // INDICADORES
    // =====================================================

    async function carregarEstatisticas() {

        const dados = await requisicao(
            "/admin/api/estatisticas"
        );

        $("statUsuarios").textContent =
            dados.total_usuarios;

        $("statOnline").textContent =
            dados.usuarios_online;

        $("statOffline").textContent =
            dados.usuarios_offline;

        $("statAtivos").textContent =
            dados.usuarios_ativos;

        $("statInativos").textContent =
            dados.usuarios_inativos;

        $("statAdministradores").textContent =
            dados.administradores;

        $("statOperadores").textContent =
            dados.operadores;

        $("statVisualizadores").textContent =
            dados.visualizadores;
    }

    // =====================================================
    // CRIAÇÃO DE ELEMENTOS
    // =====================================================

    function criarElemento(tag, classe, texto) {

        const elemento = document.createElement(tag);

        if (classe) {
            elemento.className = classe;
        }

        if (texto !== undefined && texto !== null) {
            elemento.textContent = String(texto);
        }

        return elemento;
    }

    // =====================================================
    // STATUS
    // =====================================================

    function obterStatus(usuario) {

        if (!usuario.is_active) {
            return {
                classe: "inactive",
                texto: "Inativo"
            };
        }

        if (usuario.registration_pending) {
            return {
                classe: "pending",
                texto: "Cadastro pendente"
            };
        }

        if (usuario.online) {
            return {
                classe: "online",
                texto: "Online"
            };
        }

        return {
            classe: "offline",
            texto: "Offline"
        };
    }

    // =====================================================
    // BOTÕES
    // =====================================================

    function criarBotao(texto, acao, classe = "") {

        const botao = criarElemento(
            "button",
            `admin-action-button ${classe}`,
            texto
        );

        botao.type = "button";
        botao.dataset.action = acao;

        return botao;
    }

    // =====================================================
    // RENDERIZAR USUÁRIOS
    // =====================================================

    function renderizarUsuarios() {

        const busca = filtroBusca.value
            .trim()
            .toLowerCase();

        const nivel = filtroNivel.value;
        const status = filtroStatus.value;

        const filtrados = usuarios.filter(usuario => {

            const texto = (
                usuario.nome + " " + usuario.email
            ).toLowerCase();

            let correspondeStatus = true;

            if (status === "online") {
                correspondeStatus =
                    usuario.online &&
                    usuario.is_active &&
                    !usuario.registration_pending;
            }

            if (status === "offline") {
                correspondeStatus =
                    !usuario.online &&
                    usuario.is_active &&
                    !usuario.registration_pending;
            }

            if (status === "inativo") {
                correspondeStatus = !usuario.is_active;
            }

            if (status === "pendente") {
                correspondeStatus = usuario.registration_pending;
            }

            return (
                (!busca || texto.includes(busca)) &&
                (!nivel || usuario.nivel === nivel) &&
                correspondeStatus
            );
        });

        listaUsuarios.replaceChildren();

        totalTabela.textContent =
            `${usuarios.length} usuários`;

        resultadoFiltro.textContent =
            `Exibindo ${filtrados.length} de ${usuarios.length} usuários`;

        if (!filtrados.length) {

            const tr = document.createElement("tr");

            const td = criarElemento(
                "td",
                "admin-empty",
                "Nenhum usuário encontrado."
            );

            td.colSpan = 6;

            tr.appendChild(td);
            listaUsuarios.appendChild(tr);

            return;
        }

        filtrados.forEach(usuario => {

            const tr = document.createElement("tr");

            // USUÁRIO

            const tdUsuario = document.createElement("td");

            const identificacao = criarElemento(
                "div",
                "admin-user-cell"
            );

            identificacao.appendChild(
                criarElemento("strong", "", usuario.nome)
            );

            identificacao.appendChild(
                criarElemento("span", "", usuario.email)
            );

            tdUsuario.appendChild(identificacao);

            // NÍVEL

            const tdNivel = document.createElement("td");

            const select = document.createElement("select");

            [
                ["administrador", "Administrador"],
                ["operador", "Operador"],
                ["visualizador", "Visualizador"]
            ].forEach(([valor, texto]) => {

                const option = document.createElement("option");

                option.value = valor;
                option.textContent = texto;

                select.appendChild(option);
            });

            select.value = usuario.nivel;

            select.disabled = usuario.id === usuarioAtualId;

            select.dataset.action = "nivel";
            select.dataset.id = usuario.id;

            tdNivel.appendChild(select);

            // STATUS

            const tdStatus = document.createElement("td");

            const situacao = obterStatus(usuario);

            tdStatus.appendChild(
                criarElemento(
                    "span",
                    `admin-status ${situacao.classe}`,
                    situacao.texto
                )
            );

            // ÚLTIMA ATIVIDADE

            const tdAtividade = criarElemento(
                "td",
                "",
                formatarDataHora(usuario.ultima_atividade)
            );

            // 2FA

            const td2FA = criarElemento(
                "td",
                "",
                usuario.totp_enabled
                    ? "Configurado"
                    : "Pendente"
            );

            // AÇÕES

            const tdAcoes = document.createElement("td");

            const acoes = criarElemento(
                "div",
                "admin-actions"
            );

            const btnDetalhes = criarBotao(
                "Detalhes",
                "detalhes"
            );

            btnDetalhes.dataset.id = usuario.id;

            const btnStatus = criarBotao(
                usuario.is_active ? "Desativar" : "Ativar",
                "status",
                usuario.is_active ? "danger" : ""
            );

            btnStatus.dataset.id = usuario.id;

            btnStatus.disabled =
                usuario.id === usuarioAtualId;

            const btnRevogar = criarBotao(
                "Revogar",
                "revogar",
                "danger"
            );

            btnRevogar.dataset.id = usuario.id;

            btnRevogar.disabled =
                usuario.id === usuarioAtualId ||
                !usuario.sessoes_ativas;

            acoes.append(
                btnDetalhes,
                btnStatus,
                btnRevogar
            );

            tdAcoes.appendChild(acoes);

            tr.append(
                tdUsuario,
                tdNivel,
                tdStatus,
                tdAtividade,
                td2FA,
                tdAcoes
            );

            listaUsuarios.appendChild(tr);
        });
    }

    // =====================================================
    // CARREGAR USUÁRIOS
    // =====================================================

    async function carregarUsuarios() {

        const dados = await requisicao(
            "/admin/api/usuarios"
        );

        usuarios = Array.isArray(dados.usuarios)
            ? dados.usuarios
            : [];

        renderizarUsuarios();
    }

    // =====================================================
    // ATUALIZAR PAINEL
    // =====================================================

    async function atualizarPainel() {

        btnAtualizar.disabled = true;
        btnAtualizar.textContent = "Atualizando...";

        try {

            await Promise.all([
                carregarEstatisticas(),
                carregarUsuarios()
            ]);

        } catch (erro) {

            console.error(
                "Erro ao atualizar painel administrativo:",
                erro
            );

            mostrarMensagem(erro.message, "error");

        } finally {

            btnAtualizar.disabled = false;
            btnAtualizar.textContent = "↻ Atualizar dados";
        }
    }

    // =====================================================
    // ALTERAR NÍVEL
    // =====================================================

    async function alterarNivel(id, nivel) {

        const usuario = usuarios.find(
            item => item.id === id
        );

        if (!usuario) return;

        if (usuario.nivel === nivel) return;

        if (!confirm(
            `Deseja alterar o nível de ${usuario.nome} para ${nomeNivel(nivel)}?`
        )) {

            renderizarUsuarios();
            return;
        }

        try {

            const dados = await requisicao(
                `/admin/api/usuarios/${id}/nivel`,
                {
                    method: "PATCH",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        nivel
                    })
                }
            );

            mostrarMensagem(dados.mensagem);

            await atualizarPainel();

        } catch (erro) {

            mostrarMensagem(erro.message, "error");

            await atualizarPainel();
        }
    }

    
    // =====================================================
    // ATIVAR / DESATIVAR USUÁRIO
    // =====================================================

    async function alterarStatus(id) {

        const usuario = usuarios.find(
            item => item.id === id
        );

        if (!usuario) return;

        const novoStatus = !usuario.is_active;

        const acao = novoStatus
            ? "ativar"
            : "desativar";

        if (!confirm(
            `Deseja ${acao} o usuário ${usuario.nome}?`
        )) {
            return;
        }

        try {

            const dados = await requisicao(
                `/admin/api/usuarios/${id}/status`,
                {
                    method: "PATCH",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        ativo: novoStatus
                    })
                }
            );

            mostrarMensagem(dados.mensagem);

            await atualizarPainel();

        } catch (erro) {

            mostrarMensagem(erro.message, "error");

            await atualizarPainel();
        }
    }

    // =====================================================
    // REVOGAR SESSÕES
    // =====================================================

    async function revogarSessoes(id) {

        const usuario = usuarios.find(
            item => item.id === id
        );

        if (!usuario) return;

        if (!confirm(
            `Deseja encerrar todas as sessões de ${usuario.nome}?`
        )) {
            return;
        }

        try {

            const dados = await requisicao(
                `/admin/api/usuarios/${id}/revogar-sessoes`,
                {
                    method: "POST"
                }
            );

            mostrarMensagem(
                `${dados.mensagem} (${dados.sessoes_revogadas} sessões).`
            );

            await atualizarPainel();

        } catch (erro) {

            mostrarMensagem(erro.message, "error");
        }
    }

    // =====================================================
    // DETALHES DO USUÁRIO
    // =====================================================

    async function abrirDetalhes(id) {

        modal.hidden = false;

        modalTitulo.textContent = "Carregando...";

        modalConteudo.textContent =
            "Consultando informações do usuário...";

        try {

            const usuario = await requisicao(
                `/admin/api/usuarios/${id}`
            );

            modalTitulo.textContent = usuario.nome;

            modalConteudo.replaceChildren();

            const grid = criarElemento(
                "div",
                "admin-detail-grid"
            );

            const campos = [
                ["E-mail", usuario.email],
                ["Nível", nomeNivel(usuario.nivel)],
                ["Status", obterStatus(usuario).texto],
                ["Último login", formatarDataHora(usuario.ultimo_login)],
                ["Último logout", formatarDataHora(usuario.ultimo_logout)],
                ["Última atividade", formatarDataHora(usuario.ultima_atividade)],
                ["Cadastro", formatarDataHora(usuario.created_at)],
                ["Autenticador 2FA", usuario.totp_enabled ? "Configurado" : "Pendente"],
                ["Cadastro pendente", usuario.registration_pending ? "Sim" : "Não"],
                ["Troca de senha obrigatória", usuario.must_change_password ? "Sim" : "Não"],
                ["Sessões online", usuario.sessoes_ativas]
            ];

            campos.forEach(([titulo, valor]) => {

                const item = criarElemento(
                    "div",
                    "admin-detail-item"
                );

                item.append(
                    criarElemento("span", "", titulo),
                    criarElemento("strong", "", valor ?? "-")
                );

                grid.appendChild(item);
            });

            modalConteudo.appendChild(grid);

            // HISTÓRICO DE SESSÕES

            const historico = criarElemento(
                "div",
                "admin-session-list"
            );

            historico.appendChild(
                criarElemento(
                    "h3",
                    "",
                    "Histórico de sessões"
                )
            );

            const sessoes = usuario.historico_sessoes || [];

            if (!sessoes.length) {

                historico.appendChild(
                    criarElemento(
                        "p",
                        "",
                        "Nenhuma sessão registrada."
                    )
                );

            } else {

                sessoes.forEach(sessao => {

                    const item = criarElemento(
                        "div",
                        "admin-session-item"
                    );

                    const informacao = criarElemento("div");

                    informacao.append(
                        criarElemento(
                            "strong",
                            "",
                            `Sessão #${sessao.id}`
                        ),
                        criarElemento(
                            "div",
                            "",
                            `Criada: ${formatarDataHora(sessao.created_at)}`
                        ),
                        criarElemento(
                            "div",
                            "",
                            `Última atividade: ${formatarDataHora(sessao.last_activity)}`
                        )
                    );

                    const situacao = sessao.revoked_at
                        ? "Revogada"
                        : sessao.online
                            ? "Online"
                            : "Expirada por inatividade";

                    item.append(
                        informacao,
                        criarElemento("strong", "", situacao)
                    );

                    historico.appendChild(item);
                });
            }

            modalConteudo.appendChild(historico);

        } catch (erro) {

            modalTitulo.textContent = "Erro";

            modalConteudo.textContent = erro.message;
        }
    }

    // =====================================================
    // EVENTOS DA TABELA
    // =====================================================

    listaUsuarios.addEventListener("click", evento => {

        const botao = evento.target.closest(
            "button[data-action]"
        );

        if (!botao) return;

        const id = Number(botao.dataset.id);

        const acao = botao.dataset.action;

        if (acao === "detalhes") {
            abrirDetalhes(id);
        }

        if (acao === "status") {
            alterarStatus(id);
        }

        if (acao === "revogar") {
            revogarSessoes(id);
        }
    });

    listaUsuarios.addEventListener("change", evento => {

        const select = evento.target.closest(
            'select[data-action="nivel"]'
        );

        if (!select) return;

        alterarNivel(
            Number(select.dataset.id),
            select.value
        );
    });

    // =====================================================
    // FILTROS
    // =====================================================

    filtroBusca.addEventListener(
        "input",
        renderizarUsuarios
    );

    filtroNivel.addEventListener(
        "change",
        renderizarUsuarios
    );

    filtroStatus.addEventListener(
        "change",
        renderizarUsuarios
    );

    // =====================================================
    // MODAL
    // =====================================================

    function fecharDetalhes() {
        modal.hidden = true;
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

    // =====================================================
    // ATUALIZAR PAINEL
    // =====================================================

    btnAtualizar.addEventListener(
        "click",
        atualizarPainel
    );

    // =====================================================
    // INICIALIZAÇÃO
    // =====================================================

    atualizarPainel();

});
