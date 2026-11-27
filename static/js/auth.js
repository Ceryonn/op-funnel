
/* =========================================
   OP-FUNNEL | AUTHENTICATION JS
   ========================================= */

document.addEventListener('DOMContentLoaded', () => {

    initializePasswordToggles();
    initializeLoginForm();
    initializeRegisterForm();
    initializeForgotPasswordForm();
    initializePasswordStrength();
    initializeSetup2FA();

});


/* API */

const API_BASE = '';

async function apiRequest(endpoint, options = {}) {

    const response = await fetch(`${API_BASE}${endpoint}`, {
        credentials: 'same-origin',
        ...options,
        headers: {
            'Content-Type': 'application/json',
            ...options.headers
        }
    });

    let data = {};

    try {
        data = await response.json();
    } catch {
        data = {};
    }

    if (!response.ok) {

        throw new Error(
            data.detail || 'Não foi possível concluir a solicitação.'
        );

    }

    return data;
}


/* PASSWORD VISIBILITY */

function initializePasswordToggles() {

    const buttons = document.querySelectorAll(
        '[data-toggle-password]'
    );

    buttons.forEach(button => {

        button.addEventListener('click', () => {

            const inputId = button.dataset.togglePassword;
            const input = document.getElementById(inputId);

            if (!input) return;

            const isPassword = input.type === 'password';

            input.type = isPassword ? 'text' : 'password';

            button.textContent = isPassword
                ? 'Ocultar'
                : 'Mostrar';

        });

    });

}


/* LOGIN */

function initializeLoginForm() {

    const form = document.getElementById('loginForm');

    if (!form) return;

    form.addEventListener('submit', async event => {

        event.preventDefault();

        const email = form.email.value.trim();
        const password = form.password.value;
        const code = form.code.value.trim();

        if (!email || !password || !code) {

            showAuthMessage(
                'Preencha o e-mail, a senha e o código autenticador.',
                'error'
            );

            return;

        }

        if (!/^\d{6}$/.test(code)) {

            showAuthMessage(
                'O código autenticador deve conter seis números.',
                'error'
            );

            return;

        }

        const submitButton = form.querySelector(
            'button[type="submit"]'
        );

        setButtonLoading(submitButton, true);

        try {

            await apiRequest('/auth/login', {

                method: 'POST',

                body: JSON.stringify({
                    email,
                    password,
                    code
                })

            });

            showAuthMessage(
                'Login realizado com sucesso! Redirecionando...',
                'success'
            );

            window.location.assign('/home');

        } catch (error) {

            showAuthMessage(
                error.message,
                'error'
            );

        } finally {

            setButtonLoading(submitButton, false);

        }

    });

}


/* REGISTER - INTEGRAÇÃO PENDENTE */

function initializeRegisterForm() {

    const form = document.getElementById('registerForm');

    if (!form) return;

    form.addEventListener('submit', async event => {

        event.preventDefault();

        const nome = (
            form.elements.nome ||
            form.elements.name
        )?.value.trim();

        const email = form.email.value.trim();
        const password = form.password.value;

        const confirmPassword = form.confirmPassword.value;

        if (!nome || !email || !password || !confirmPassword) {

            showAuthMessage(
                'Preencha todos os campos.',
                'error'
            );

            return;

        }

        if (password.length < 8) {

            showAuthMessage(
                'A senha precisa ter pelo menos 8 caracteres.',
                'error'
            );

            return;

        }

        if (password !== confirmPassword) {

            showAuthMessage(
                'As senhas informadas não coincidem.',
                'error'
            );

            return;

        }

        const submitButton = form.querySelector(
            'button[type="submit"]'
        );

        setButtonLoading(submitButton, true);

        try {

            await apiRequest('/auth/register', {

                method: 'POST',

                body: JSON.stringify({
                    nome,
                    email,
                    password
                })

            });

            window.location.assign('/setup-2fa');

        } catch (error) {

            showAuthMessage(error.message, 'error');

        } finally {

            setButtonLoading(submitButton, false);

        }

    });

}


/* FORGOT PASSWORD - AINDA SEM ENDPOINT */

function initializeForgotPasswordForm() {

    const form = document.getElementById(
        'forgotPasswordForm'
    );

    if (!form) return;

    form.addEventListener('submit', event => {

        event.preventDefault();

        showAuthMessage(
            'A recuperação de senha ainda não está disponível.',
            'error'
        );

    });

}


/* PASSWORD STRENGTH */

function initializePasswordStrength() {

    const passwordInput = document.getElementById('password');

    const indicators = document.querySelectorAll(
        '.password-strength span'
    );

    if (!passwordInput || !indicators.length) return;

    passwordInput.addEventListener('input', () => {

        const password = passwordInput.value;

        let strength = 0;

        if (password.length >= 8) strength++;
        if (/[A-Z]/.test(password)) strength++;
        if (/[0-9]/.test(password)) strength++;
        if (/[^A-Za-z0-9]/.test(password)) strength++;

        indicators.forEach((indicator, index) => {

            indicator.classList.toggle(
                'active',
                index < strength
            );

        });

    });

}


/* BUTTON LOADING */

function setButtonLoading(button, loading) {

    if (!button) return;

    if (loading) {

        button.dataset.originalText = button.innerHTML;
        button.disabled = true;
        button.textContent = 'Aguarde...';

    } else {

        button.disabled = false;

        if (button.dataset.originalText) {
            button.innerHTML = button.dataset.originalText;
            delete button.dataset.originalText;
        }

    }

}


/* AUTH FEEDBACK */

function showAuthMessage(message, type = 'success') {

    const container = document.getElementById('authMessage');

    if (!container) return;

    container.textContent = message;

    container.className = `auth-message show ${type}`;

}



/* =========================================
   CONFIGURAÇÃO DO AUTENTICADOR 2FA
   ========================================= */

async function initializeSetup2FA() {

    const form = document.getElementById('setup2FAForm');

    if (!form) return;

    const loading = document.getElementById('setupLoading');
    const content = document.getElementById('setupContent');
    const qrImage = document.getElementById('setupQRCode');
    const emailElement = document.getElementById('setupEmail');
    const codeInput = document.getElementById('setupCode');

    try {

        const data = await apiRequest('/auth/setup-2fa', {
            method: 'GET'
        });

        qrImage.src = data.qr_code;
        emailElement.textContent = data.email;

        loading.hidden = true;
        content.hidden = false;

    } catch (error) {

        loading.hidden = true;

        showAuthMessage(
            error.message,
            'error'
        );

        return;
    }


    // Aceitar somente números

    codeInput.addEventListener('input', () => {

        codeInput.value = codeInput.value
            .replace(/\D/g, '')
            .slice(0, 6);

    });


    // CONFIRMAR CÓDIGO

    form.addEventListener('submit', async event => {

        event.preventDefault();

        const code = codeInput.value.trim();

        if (!/^\d{6}$/.test(code)) {

            showAuthMessage(
                'Digite um código válido de seis números.',
                'error'
            );

            return;

        }

        const button = form.querySelector(
            'button[type="submit"]'
        );

        setButtonLoading(button, true);

        try {

            await apiRequest('/auth/verify-2fa', {

                method: 'POST',

                body: JSON.stringify({
                    code: code
                })

            });

            showAuthMessage(
                'Autenticador configurado com sucesso! Redirecionando para o login...',
                'success'
            );

            setTimeout(() => {
                window.location.assign('/');
            }, 1500);

        } catch (error) {

            showAuthMessage(
                error.message,
                'error'
            );

        } finally {

            setButtonLoading(button, false);

        }

    });

}
