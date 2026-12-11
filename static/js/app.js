document.addEventListener("DOMContentLoaded", () => {
    // 1. Mostrar u ocultar contraseña en formularios de acceso y registro
    document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const targetId = btn.getAttribute("data-toggle-password");
            const input = document.getElementById(targetId);
            if (!input) return;
            const icon = btn.querySelector("i");
            if (input.type === "password") {
                input.type = "text";
                if (icon) {
                    icon.classList.remove("bi-eye");
                    icon.classList.add("bi-eye-slash");
                }
            } else {
                input.type = "password";
                if (icon) {
                    icon.classList.remove("bi-eye-slash");
                    icon.classList.add("bi-eye");
                }
            }
        });
    });

    // 2. Sidebar móvil en dashboards
    const sidebar = document.getElementById("dashboardSidebar");
    const backdrop = document.getElementById("sidebarBackdrop");
    const toggleBtn = document.getElementById("sidebarToggleBtn");

    function closeSidebar() {
        if (sidebar) sidebar.classList.remove("show");
        if (backdrop) backdrop.classList.remove("show");
    }

    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener("click", () => {
            sidebar.classList.toggle("show");
            if (backdrop) backdrop.classList.toggle("show");
        });
    }
    if (backdrop) {
        backdrop.addEventListener("click", closeSidebar);
    }

    // 3. Previsualización de fotografía principal al publicar/editar objeto
    const photoInput = document.getElementById("id_photo");
    const previewContainer = document.getElementById("photoPreviewContainer");
    const previewImg = document.getElementById("photoPreviewImg");
    if (photoInput && previewContainer && previewImg) {
        photoInput.addEventListener("change", (event) => {
            const file = event.target.files && event.target.files[0];
            if (!file) return;
            const reader = new FileReader();
            reader.onload = (e) => {
                previewImg.src = e.target.result;
                previewContainer.classList.remove("d-none");
            };
            reader.readAsDataURL(file);
        });
    }

    // 4. Acceso rápido por rol en la pantalla de inicio de sesión
    const loginForm = document.getElementById("loginForm");
    const userInput = document.getElementById("id_username_or_email");
    const passInput = document.getElementById("id_login_password");

    if (loginForm && userInput && passInput) {
        document.querySelectorAll("[data-fill-user]").forEach((btn) => {
            btn.addEventListener("click", () => {
                userInput.value = btn.getAttribute("data-fill-user") || "";
                passInput.value = btn.getAttribute("data-fill-pass") || "";
                userInput.focus();
            });
        });

        document.querySelectorAll("[data-quick-login-user]").forEach((btn) => {
            btn.addEventListener("click", () => {
                userInput.value = btn.getAttribute("data-quick-login-user") || "";
                passInput.value = btn.getAttribute("data-quick-login-pass") || "";
                loginForm.submit();
            });
        });
    }
});
