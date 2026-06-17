// Triângulo Entretenimento — Interatividade

// ─── Menu mobile ─────────────────────────────────────────

function abrirMenu() {
    document.getElementById('sidebar').classList.add('open');
    document.getElementById('sidebar-overlay').classList.add('visible');
    document.body.style.overflow = 'hidden';
}

function fecharMenu() {
    document.getElementById('sidebar').classList.remove('open');
    document.getElementById('sidebar-overlay').classList.remove('visible');
    document.body.style.overflow = '';
}

document.addEventListener('DOMContentLoaded', function () {
    // Toggle menu mobile
    const menuBtn = document.getElementById('menu-toggle');
    if (menuBtn) {
        menuBtn.addEventListener('click', abrirMenu);
    }

    // Fechar menu ao clicar em um link da sidebar (mobile)
    const sidebarLinks = document.querySelectorAll('.sidebar-link');
    sidebarLinks.forEach(link => {
        link.addEventListener('click', function () {
            if (window.innerWidth < 1024) {
                fecharMenu();
            }
        });
    });

    // Fechar menu ao redimensionar para desktop
    window.addEventListener('resize', function () {
        if (window.innerWidth >= 1024) {
            fecharMenu();
        }
    });

    // ─── Feedback visual em formulários ──────────────────

    const forms = document.querySelectorAll('form:not(.excluir-form)');
    forms.forEach(form => {
        form.addEventListener('submit', function () {
            const btn = this.querySelector('button[type="submit"]');
            if (btn) {
                btn.disabled = true;
                btn.innerHTML = `
                    <svg class="inline w-4 h-4 animate-spin -ml-1 mr-1" fill="none" viewBox="0 0 24 24">
                        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                    Salvando...
                `;
            }
        });
    });

    // ─── Confirmar exclusão ──────────────────────────────

    const deleteForms = document.querySelectorAll('.excluir-form');
    deleteForms.forEach(form => {
        form.addEventListener('submit', function (e) {
            const nome = this.closest('article')?.querySelector('h3')?.textContent || 'este evento';
            if (!confirm(`Tem certeza que deseja excluir "${nome}"?`)) {
                e.preventDefault();
            }
        });
    });
});
