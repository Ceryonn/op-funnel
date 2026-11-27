
/* =========================================
   OP-FUNNEL | GLOBAL JAVASCRIPT
   ========================================= */

document.addEventListener('DOMContentLoaded', () => {

    console.log('OP-Funnel initialized.');

    initializeGlobalComponents();

});


/**
 * Inicialização de componentes globais.
 */
function initializeGlobalComponents() {

    initializeTooltips();

}


/**
 * Tooltips globais.
 * Elementos com data-tooltip recebem uma dica.
 */
function initializeTooltips() {

    const elements = document.querySelectorAll('[data-tooltip]');

    elements.forEach(element => {

        element.setAttribute(
            'title',
            element.dataset.tooltip
        );

    });

}


/**
 * Formata valores monetários brasileiros.
 */
function formatCurrency(value) {

    return new Intl.NumberFormat('pt-BR', {
        style: 'currency',
        currency: 'BRL'
    }).format(value);

}


/**
 * Formata datas brasileiras.
 */
function formatDate(date) {

    return new Intl.DateTimeFormat('pt-BR').format(
        new Date(date)
    );

}


/**
 * Exibe notificações simples.
 */
function showNotification(message, type = 'info') {

    const notification = document.createElement('div');

    notification.className = `app-notification ${type}`;
    notification.textContent = message;

    document.body.appendChild(notification);

    requestAnimationFrame(() => {
        notification.classList.add('show');
    });

    setTimeout(() => {

        notification.classList.remove('show');

        setTimeout(() => notification.remove(), 300);

    }, 3500);

}
