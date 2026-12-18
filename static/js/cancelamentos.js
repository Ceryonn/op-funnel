
/* =========================================
   OP-FUNNEL | CANCELAMENTOS
   ========================================= */

document.addEventListener('DOMContentLoaded', () => {

    inicializarCancelamentos();

});

const API_CANCELAMENTOS = '/cancelamentos';

let cancelamentos = [];
let cancelamentoSelecionado = null;


/* =========================================
   INICIALIZAÇÃO
   ========================================= */

function inicializarCancelamentos() {

    document
        .getElementById('btn-atualizar')
        .addEventListener('click', carregarCancelamentos);

    document
        .getElementById('filtro-busca')
        .addEventListener('input', aplicarFiltros);

    document
        .getElementById('filtro-data-inicial')
        .addEventListener('change', aplicarFiltros);

    document
        .getElementById('filtro-data-final')
        .addEventListener('change', aplicarFiltros);

    document
        .getElementById('filtro-status')
        .addEventListener('change', aplicarFiltros);

    document
        .getElementById('btn-limpar-filtros')
        .addEventListener('click', limparFiltros);

    document
        .getElementById('fechar-modal')
        .addEventListener('click', fecharModal);

    document
        .getElementById('fechar-modal-footer')
        .addEventListener('click', fecharModal);

    document
        .getElementById('modal-cancelamento')
        .addEventListener('click', event => {

            if (event.target.id === 'modal-cancelamento') {
                fecharModal();
            }

        });

    document.addEventListener('keydown', event => {

        if (event.key === 'Escape') {
            fecharModal();
        }

    });

    carregarCancelamentos();

}



async function carregarCancelamentos() {

    const tbody = document.getElementById('cancelamentos-tbody');

    tbody.innerHTML = `
        <tr>
            <td colspan="8" class="text-center">
                Carregando cancelamentos...
            </td>
        </tr>
    `;

    try {

        const response = await fetch(API_CANCELAMENTOS, {
            method: 'GET',
            headers: {
                'Accept': 'application/json'
            },
            credentials: 'same-origin'
        });

        if (!response.ok) {
            throw new Error(
                `Erro HTTP ${response.status} ao consultar cancelamentos.`
            );
        }

        const resultado = await response.json();

        cancelamentos = resultado.operacoes || [];

        atualizarMetricas(cancelamentos);

        aplicarFiltros();

    } catch (error) {

        console.error(error);

        tbody.innerHTML = `
            <tr>
                <td colspan="8" class="text-center">
                    Não foi possível carregar os cancelamentos.
                </td>
            </tr>
        `;

        showNotification(
            'Erro ao carregar cancelamentos.',
            'error'
        );

    }

}


/* =========================================
   MÉTRICAS
   ========================================= */

function atualizarMetricas(lista) {

    const total = lista.length;

    const recentes = lista.filter(item => {

        const data = converterData(item.criado_em || item.data_cancelamento);

        if (!data) return false;

        const limite = new Date();
        limite.setDate(limite.getDate() - 30);

        return data >= limite;

    }).length;

    const reativados = lista.filter(item =>
        item.cancelado === false ||
        item.status === 'reativada' ||
        item.reativado === true
    ).length;

    document.getElementById('metric-total').textContent = total;

    document.getElementById('metric-recentes').textContent = recentes;

    document.getElementById('metric-reativados').textContent = reativados;

}


/* =========================================
   FILTROS
   ========================================= */

function aplicarFiltros() {

    const busca = document
        .getElementById('filtro-busca')
        .value
        .trim()
        .toLowerCase();

    const dataInicial = document
        .getElementById('filtro-data-inicial')
        .value;

    const dataFinal = document
        .getElementById('filtro-data-final')
        .value;

    const status = document
        .getElementById('filtro-status')
        .value;

    const filtrados = cancelamentos.filter(item => {

        const texto = [
            item.identificador,
            item.chave,
            item.empresa,
            item.operacao_id,
            item.cessao
        ].join(' ').toLowerCase();

        const correspondeBusca = !busca || texto.includes(busca);

        const data = converterData(
            item.criado_em || item.data_cancelamento
        );

        let correspondeData = true;

        if (dataInicial) {
            correspondeData = correspondeData &&
                data && data >= new Date(`${dataInicial}T00:00:00`);
        }

        if (dataFinal) {
            correspondeData = correspondeData &&
                data && data <= new Date(`${dataFinal}T23:59:59`);
        }

        const reativado =
            item.cancelado === false ||
            item.status === 'reativada' ||
            item.reativado === true;

        let correspondeStatus = true;

        if (status === 'cancelada') {
            correspondeStatus = !reativado;
        }

        if (status === 'reativada') {
            correspondeStatus = reativado;
        }

        return (
            correspondeBusca &&
            correspondeData &&
            correspondeStatus
        );

    });

    renderizarTabela(filtrados);

}


/* =========================================
   RENDERIZAR TABELA
   ========================================= */

function renderizarTabela(lista) {

    const tbody = document.getElementById('cancelamentos-tbody');

    const vazio = document.getElementById('cancelamentos-vazio');

    document.getElementById('total-resultados').textContent =
        `${lista.length} registro(s) encontrado(s)`;

    tbody.innerHTML = '';

    vazio.classList.toggle('hidden', lista.length > 0);

    if (!lista.length) {
        return;
    }

    lista.forEach(item => {

        const reativado =
            item.cancelado === false ||
            item.status === 'reativada' ||
            item.reativado === true;

        const tr = document.createElement('tr');

        const valores = [
            item.identificador || item.operacao_id || '-',
            item.empresa || '-',
            item.operacao_id || '-',
            item.cessao || '-',
            formatarData(item.criado_em || item.data_cancelamento),
            item.usuario_nome || item.cancelado_por_nome || '-'
        ];

        valores.forEach((valor, index) => {

            const td = document.createElement('td');

            if (index === 0) {
                const strong = document.createElement('strong');
                strong.className = 'cancelamento-identificador';
                strong.textContent = valor;
                td.appendChild(strong);
            } else {
                td.textContent = valor;
            }

            tr.appendChild(td);

        });

        const tdStatus = document.createElement('td');

        const badge = document.createElement('span');

        badge.className = `status-pill ${
            reativado ? 'status-reativada' : 'status-cancelada'
        }`;

        badge.textContent = reativado ? 'Reimportada' : 'Cancelada';

        tdStatus.appendChild(badge);
        tr.appendChild(tdStatus);

        const tdAcao = document.createElement('td');

        const botao = document.createElement('button');

        botao.type = 'button';
        botao.className = 'btn btn-secondary btn-detalhes';
        botao.textContent = 'Detalhes';

        botao.addEventListener('click', () => {
            abrirDetalhes(item.id);
        });

        tdAcao.appendChild(botao);
        tr.appendChild(tdAcao);

        tbody.appendChild(tr);

    });

}


/* =========================================
   DETALHES DO CANCELAMENTO
   ========================================= */

async function abrirDetalhes(id) {

    const modal = document.getElementById('modal-cancelamento');

    const loading = document.getElementById('modal-loading');

    const conteudo = document.getElementById('modal-conteudo');

    modal.classList.remove('hidden');

    loading.classList.remove('hidden');

    conteudo.classList.add('hidden');

    try {

        const response = await fetch(
            `${API_CANCELAMENTOS}/${encodeURIComponent(id)}`,
            {
                method: 'GET',
                headers: {
                    'Accept': 'application/json'
                },
                credentials: 'same-origin'
            }
        );

        if (!response.ok) {
            throw new Error('Não foi possível consultar os detalhes.');
        }

        const resultado = await response.json();

        const item = resultado.cancelamento || resultado;

        cancelamentoSelecionado = item;

        preencherDetalhes(item);

        loading.classList.add('hidden');

        conteudo.classList.remove('hidden');

    } catch (error) {

        console.error(error);

        fecharModal();

        showNotification(
            'Erro ao carregar detalhes do cancelamento.',
            'error'
        );

    }

}


/* =========================================
   PREENCHER DETALHES
   ========================================= */

function preencherDetalhes(item) {

    definirTexto('detalhe-identificador',
        item.identificador || item.operacao_id);

    definirTexto('detalhe-chave', item.chave);

    definirTexto('detalhe-empresa', item.empresa);

    definirTexto('detalhe-operacao', item.operacao_id);

    definirTexto('detalhe-cessao', item.cessao);

    definirTexto('detalhe-data-cessao', item.data_cessao);

    const reativado =
        item.cancelado === false ||
        item.status === 'reativada' ||
        item.reativado === true;

    definirTexto(
        'detalhe-status',
        reativado ? 'Reimportada' : 'Cancelada'
    );

    renderizarEventos(item.eventos || item.historico || []);

}


/* =========================================
   HISTÓRICO DE EVENTOS
   ========================================= */

function renderizarEventos(eventos) {

    const container = document.getElementById('detalhe-eventos');

    container.innerHTML = '';

    if (!eventos.length) {

        const vazio = document.createElement('p');

        vazio.className = 'text-muted';
        vazio.textContent = 'Nenhum evento encontrado.';

        container.appendChild(vazio);

        return;
    }

    eventos.forEach(evento => {

        const tipo = String(evento.evento || '').toLowerCase();

        const reativacao = tipo === 'reativacao';

        const card = document.createElement('div');

        card.className = `event-item ${
            reativacao ? 'reativacao' : ''
        }`;

        const titulo = document.createElement('strong');

        titulo.textContent = reativacao
            ? '↻ Reimportação'
            : '⊘ Cancelamento';

        const motivo = document.createElement('p');

        motivo.textContent = evento.motivo || 'Sem motivo informado.';

        const responsavel = document.createElement('small');

        responsavel.textContent =
            `Responsável: ${evento.usuario_nome || '-'}`;

        const data = document.createElement('small');

        data.textContent =
            `Data: ${formatarData(evento.criado_em)}`;

        card.appendChild(titulo);
        card.appendChild(motivo);
        card.appendChild(responsavel);
        card.appendChild(data);

        container.appendChild(card);

    });

}


/* =========================================
   UTILITÁRIOS
   ========================================= */

function definirTexto(id, valor) {

    document.getElementById(id).textContent = valor || '-';

}


function converterData(valor) {

    if (!valor) return null;

    const data = new Date(
        String(valor).includes('T')
            ? valor
            : String(valor).replace(' ', 'T')
    );

    return Number.isNaN(data.getTime()) ? null : data;

}


function formatarData(valor) {

    const data = converterData(valor);

    if (!data) return '-';

    return data.toLocaleString('pt-BR');

}


function limparFiltros() {

    document.getElementById('filtro-busca').value = '';

    document.getElementById('filtro-data-inicial').value = '';

    document.getElementById('filtro-data-final').value = '';

    document.getElementById('filtro-status').value = '';

    aplicarFiltros();

}


function fecharModal() {

    document
    .getElementById('modal-cancelamento')
    .classList.add('hidden');

    cancelamentoSelecionado = null;
}