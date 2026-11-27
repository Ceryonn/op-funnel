
document.addEventListener("DOMContentLoaded", () => {

    // =========================================
    // NAVEGAÇÃO LATERAL
    // =========================================

    const navItems = document.querySelectorAll(".nav-item");

    const currentPath = window.location.pathname.replace(/\/$/, "") || "/";

    navItems.forEach((item) => {

        const itemPath = new URL(item.href).pathname.replace(/\/$/, "") || "/";

        item.classList.remove("active");

        if (itemPath === currentPath) {
            item.classList.add("active");
        }

    });


    // =========================================
    // SIDEBAR
    // =========================================

    const sidebar = document.querySelector(".sidebar");

    if (!sidebar) {
        return;
    }

    console.log("OP-Funnel Home carregada.");

});
