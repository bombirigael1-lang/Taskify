/**
 * Gestion de l'authentification frontend (connexion, inscription, session et déconnexion).
 */
(function (global) {
  "use strict";

  const { authApi, clearToken, getToken, setToken } = global.MyTasksApi;
  const { iconSvg, setButtonLoading } = global.MyTasksUtils;

  function showAuthAlert(message) {
    const alertBox = document.getElementById("auth-alert");
    if (!alertBox) return;
    alertBox.innerHTML = `${iconSvg("alert-circle", "icon icon-sm")}<span>${global.MyTasksUtils.escapeHtml(message)}</span>`;
    alertBox.classList.remove("hidden");
  }

  function clearAuthAlert() {
    const alertBox = document.getElementById("auth-alert");
    if (!alertBox) return;
    alertBox.classList.add("hidden");
    alertBox.textContent = "";
  }

  function setFieldError(form, fieldName, message) {
    const errorEl = form.querySelector(`[data-error-for="${fieldName}"]`);
    const inputEl = form.querySelector(`[name="${fieldName}"]`);
    if (errorEl) errorEl.textContent = message || "";
    if (inputEl) inputEl.classList.toggle("is-invalid", Boolean(message));
  }

  function bindPasswordToggles() {
    document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const input = document.getElementById(btn.dataset.togglePassword);
        if (!input) return;
        const willShow = input.type === "password";
        input.type = willShow ? "text" : "password";
        btn.setAttribute("aria-label", willShow ? "Masquer le mot de passe" : "Afficher le mot de passe");
        btn.innerHTML = iconSvg(willShow ? "eye-off" : "eye", "icon icon-sm");
      });
    });
  }

  function validateEmail(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
  }

  function handleLoginPage() {
    const form = document.getElementById("login-form");
    if (!form) return;

    const params = new URLSearchParams(global.location.search);
    if (params.get("expired") === "1") {
      showAuthAlert("Votre session a expiré. Veuillez vous reconnecter.");
    }

    if (getToken()) {
      authApi
        .me()
        .then(() => {
          global.location.href = "index.html";
        })
        .catch(() => clearToken());
    }

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      clearAuthAlert();

      const email = form.email.value.trim();
      const password = form.password.value;
      let hasError = false;

      setFieldError(form, "email", "");
      setFieldError(form, "password", "");

      if (!validateEmail(email)) {
        setFieldError(form, "email", "Veuillez saisir une adresse e-mail valide.");
        hasError = true;
      }
      if (!password) {
        setFieldError(form, "password", "Veuillez saisir votre mot de passe.");
        hasError = true;
      }
      if (hasError) return;

      const submitBtn = document.getElementById("login-submit-btn");
      setButtonLoading(submitBtn, true, "Se connecter", "Connexion...");
      try {
        const data = await authApi.login({ email, password });
        setToken(data.access_token);
        global.location.href = "index.html";
      } catch (err) {
        showAuthAlert(err.message);
      } finally {
        setButtonLoading(submitBtn, false, "Se connecter");
      }
    });
  }

  function handleRegisterPage() {
    const form = document.getElementById("register-form");
    if (!form) return;

    if (getToken()) {
      authApi
        .me()
        .then(() => {
          global.location.href = "index.html";
        })
        .catch(() => clearToken());
    }

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      clearAuthAlert();

      const fullName = form.full_name.value.trim();
      const email = form.email.value.trim();
      const password = form.password.value;
      const confirmPassword = form.confirm_password.value;
      let hasError = false;

      ["full_name", "email", "password", "confirm_password"].forEach((f) => setFieldError(form, f, ""));

      if (fullName.length < 2) {
        setFieldError(form, "full_name", "Le nom doit contenir au moins 2 caractères.");
        hasError = true;
      }
      if (!validateEmail(email)) {
        setFieldError(form, "email", "Veuillez saisir une adresse e-mail valide.");
        hasError = true;
      }
      if (password.length < 8 || !/[A-Z]/.test(password) || !/[a-z]/.test(password) || !/\d/.test(password)) {
        setFieldError(form, "password", "8 caractères min., avec majuscule, minuscule et chiffre.");
        hasError = true;
      }
      if (password !== confirmPassword) {
        setFieldError(form, "confirm_password", "Les mots de passe ne correspondent pas.");
        hasError = true;
      }
      if (hasError) return;

      const submitBtn = document.getElementById("register-submit-btn");
      setButtonLoading(submitBtn, true, "Créer mon compte", "Création...");
      try {
        const data = await authApi.register({ full_name: fullName, email, password });
        setToken(data.access_token);
        global.location.href = "index.html";
      } catch (err) {
        showAuthAlert(err.message);
      } finally {
        setButtonLoading(submitBtn, false, "Créer mon compte");
      }
    });
  }

  async function checkOptionalAuth() {
    const token = getToken();
    if (!token) {
      return null;
    }
    try {
      return await authApi.me({ redirectOn401: false });
    } catch (_err) {
      clearToken();
      return null;
    }
  }

  async function requireAuth() {
    const user = await checkOptionalAuth();
    if (!user) {
      global.location.href = "login.html";
      return null;
    }
    return user;
  }

  async function logoutUser() {
    global.__MYTASKS_LOGGING_OUT = true;
    try {
      if (getToken()) {
        await authApi.logout();
      }
    } catch (_err) {
      // On déconnecte toujours localement même si le jeton était déjà expiré.
    } finally {
      clearToken();
      global.location.href = "index.html";
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const page = document.body.dataset.page;
    if (page === "login" || page === "register") {
      bindPasswordToggles();
    }
    if (page === "login") handleLoginPage();
    if (page === "register") handleRegisterPage();
  });

  global.MyTasksAuth = {
    checkOptionalAuth,
    logoutUser,
    requireAuth,
  };
})(window);
