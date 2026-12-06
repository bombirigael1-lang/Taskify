/**
 * Orchestrateur principal de l'application MyTasks (navigation, profil, préférences, recherche).
 */
(function (global) {
  "use strict";

  const { authApi } = global.MyTasksApi;
  const { checkOptionalAuth, logoutUser } = global.MyTasksAuth;
  const {
    bindDashboardEvents,
    checkAndNotifyOverdue,
    loadDashboard,
    renderCalendar,
    renderNotifications,
    setOverdueNotificationsEnabled,
  } = global.MyTasksDashboard;
  const {
    bindTaskEvents,
    getAllTasks,
    loadCategories,
    loadTasks,
    openTaskModal,
    setFilterSearch,
    setOnDataMutated,
  } = global.MyTasksManager;
  const { bindModalDismissals, debounce, getInitials, setButtonLoading, showToast } = global.MyTasksUtils;

  const VALID_VIEWS = ["dashboard", "tasks", "calendar", "categories", "settings"];
  let currentUser = null;

  function applyUserToUi(user) {
    currentUser = user;
    document.body.classList.toggle("compact-mode", Boolean(user.compact_mode));

    const initials = getInitials(user.full_name);
    const avatarEl = document.getElementById("topbar-user-avatar");
    const nameEl = document.getElementById("topbar-user-name");
    const ddNameEl = document.getElementById("dropdown-user-name");
    const ddEmailEl = document.getElementById("dropdown-user-email");

    if (avatarEl) avatarEl.textContent = initials;
    if (nameEl) nameEl.textContent = user.full_name;
    if (ddNameEl) ddNameEl.textContent = user.full_name;
    if (ddEmailEl) ddEmailEl.textContent = user.email;

    const fullNameInput = document.getElementById("settings-full-name");
    const emailInput = document.getElementById("settings-email");
    const compactToggle = document.getElementById("pref-compact-mode");
    const showCompletedToggle = document.getElementById("pref-show-completed");
    const overdueToggle = document.getElementById("pref-overdue-notifications");
    const overdueStatus = document.getElementById("pref-overdue-status");

    if (fullNameInput) fullNameInput.value = user.full_name;
    if (emailInput) emailInput.value = user.email;
    if (compactToggle) compactToggle.checked = Boolean(user.compact_mode);
    if (showCompletedToggle) showCompletedToggle.checked = Boolean(user.show_completed_in_dashboard);
    if (overdueToggle) overdueToggle.checked = Boolean(user.overdue_notifications);
    setOverdueNotificationsEnabled(Boolean(user.overdue_notifications));

    if (overdueStatus && "Notification" in global && global.Notification.permission === "denied") {
      overdueStatus.textContent =
        "Alertes intégrées actives. Les notifications bureau sont bloquées dans les réglages du navigateur.";
    }
  }

  function closeSidebar() {
    document.getElementById("sidebar")?.classList.remove("is-open");
    document.getElementById("sidebar-backdrop")?.classList.remove("is-open");
  }

  function switchView(viewName, updateHash = true) {
    const targetView = VALID_VIEWS.includes(viewName) ? viewName : "dashboard";

    document.querySelectorAll(".app-view").forEach((section) => {
      section.classList.toggle("hidden", section.id !== `view-${targetView}`);
    });

    document.querySelectorAll(".nav-item[data-view]").forEach((navBtn) => {
      navBtn.classList.toggle("active", navBtn.dataset.view === targetView);
    });

    if (updateHash) {
      global.location.hash = targetView;
    }

    if (targetView === "calendar") {
      renderCalendar();
    } else if (targetView === "dashboard") {
      loadDashboard();
    }

    closeSidebar();
  }

  function bindNavigationAndMenus() {
    document.querySelectorAll(".nav-item[data-view]").forEach((btn) => {
      btn.addEventListener("click", () => switchView(btn.dataset.view));
    });

    document.querySelector('[data-nav="dashboard"]')?.addEventListener("click", (event) => {
      event.preventDefault();
      switchView("dashboard");
    });

    document.querySelectorAll('[data-action="new-task"]').forEach((btn) => {
      btn.addEventListener("click", () => openTaskModal());
    });
    document.getElementById("topbar-new-task-btn")?.addEventListener("click", () => openTaskModal());

    document.querySelectorAll('[data-action="go-tasks"]').forEach((btn) => {
      btn.addEventListener("click", () => switchView("tasks"));
    });
    document.querySelector('[data-action="go-settings"]')?.addEventListener("click", () => {
      document.getElementById("user-dropdown")?.classList.add("hidden");
      switchView("settings");
    });

    document.getElementById("mobile-menu-btn")?.addEventListener("click", () => {
      document.getElementById("sidebar")?.classList.add("is-open");
      document.getElementById("sidebar-backdrop")?.classList.add("is-open");
    });
    document.getElementById("sidebar-close-btn")?.addEventListener("click", closeSidebar);
    document.getElementById("sidebar-backdrop")?.addEventListener("click", closeSidebar);

    const userBtn = document.getElementById("user-menu-btn");
    const userDropdown = document.getElementById("user-dropdown");
    const notifBtn = document.getElementById("notifications-btn");
    const notifDropdown = document.getElementById("notifications-dropdown");

    userBtn?.addEventListener("click", (event) => {
      event.stopPropagation();
      notifDropdown?.classList.add("hidden");
      const isHidden = userDropdown?.classList.toggle("hidden");
      userBtn.setAttribute("aria-expanded", String(!isHidden));
    });

    notifBtn?.addEventListener("click", (event) => {
      event.stopPropagation();
      userDropdown?.classList.add("hidden");
      const isHidden = notifDropdown?.classList.toggle("hidden");
      notifBtn.setAttribute("aria-expanded", String(!isHidden));
    });

    document.addEventListener("click", (event) => {
      if (!event.target.closest(".dropdown-wrap")) {
        userDropdown?.classList.add("hidden");
        notifDropdown?.classList.add("hidden");
        userBtn?.setAttribute("aria-expanded", "false");
        notifBtn?.setAttribute("aria-expanded", "false");
      }
    });

    document.getElementById("sidebar-logout-btn")?.addEventListener("click", logoutUser);
    document.getElementById("settings-logout-btn")?.addEventListener("click", logoutUser);
    document.querySelector('[data-action="logout"]')?.addEventListener("click", logoutUser);
  }

  function bindGlobalSearch() {
    const searchInput = document.getElementById("global-search-input");
    if (!searchInput) return;

    const runSearch = debounce(async (query) => {
      setFilterSearch(query);
      if (query.trim() && document.getElementById("view-tasks")?.classList.contains("hidden")) {
        switchView("tasks");
      }
      try {
        await loadTasks();
      } catch (err) {
        showToast(err.message, "error");
      }
    }, 280);

    searchInput.addEventListener("input", (event) => runSearch(event.target.value));
  }

  function bindSettings() {
    const profileForm = document.getElementById("settings-profile-form");
    profileForm?.addEventListener("submit", async (event) => {
      event.preventDefault();
      const fullName = document.getElementById("settings-full-name").value.trim();
      const email = document.getElementById("settings-email").value.trim();
      if (fullName.length < 2) {
        showToast("Le nom complet doit contenir au moins 2 caractères.", "error");
        return;
      }

      const saveBtn = document.getElementById("settings-save-btn");
      setButtonLoading(saveBtn, true, "Enregistrer les modifications", "Enregistrement...");
      try {
        const updated = await authApi.updateMe({ full_name: fullName, email });
        applyUserToUi(updated);
        showToast("Profil mis à jour.", "success");
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        setButtonLoading(saveBtn, false, "Enregistrer les modifications");
      }
    });

    document.getElementById("pref-compact-mode")?.addEventListener("change", async (event) => {
      try {
        const updated = await authApi.updateMe({ compact_mode: event.target.checked });
        applyUserToUi(updated);
        showToast("Préférence d'affichage mise à jour.", "success");
      } catch (err) {
        event.target.checked = Boolean(currentUser?.compact_mode);
        showToast(err.message, "error");
      }
    });

    document.getElementById("pref-show-completed")?.addEventListener("change", async (event) => {
      try {
        const updated = await authApi.updateMe({
          show_completed_in_dashboard: event.target.checked,
        });
        applyUserToUi(updated);
        await loadDashboard();
        showToast("Préférence du tableau de bord enregistrée.", "success");
      } catch (err) {
        event.target.checked = Boolean(currentUser?.show_completed_in_dashboard);
        showToast(err.message, "error");
      }
    });

    async function enableOverdueNotifications(enabled) {
      if (enabled && "Notification" in global && global.Notification.permission === "default") {
        await global.Notification.requestPermission();
      }
      const updated = await authApi.updateMe({ overdue_notifications: enabled });
      applyUserToUi(updated);
      renderNotifications(getAllTasks());
      if (enabled) {
        checkAndNotifyOverdue(getAllTasks(), true);
        showToast("Notifications de retard activées.", "success");
      } else {
        showToast("Notifications de retard désactivées.", "info");
      }
    }

    document.getElementById("pref-overdue-notifications")?.addEventListener("change", async (event) => {
      try {
        await enableOverdueNotifications(event.target.checked);
      } catch (err) {
        event.target.checked = Boolean(currentUser?.overdue_notifications);
        showToast(err.message, "error");
      }
    });

    document.getElementById("enable-browser-notif-btn")?.addEventListener("click", async () => {
      try {
        await enableOverdueNotifications(true);
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  function bindLandingPreviewTabs() {
    const tabs = document.querySelectorAll("[data-preview-tab]");
    tabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        const target = tab.dataset.previewTab;
        tabs.forEach((t) => {
          const active = t === tab;
          t.classList.toggle("active", active);
          t.setAttribute("aria-selected", String(active));
        });
        document.querySelectorAll(".preview-pane").forEach((pane) => {
          pane.classList.toggle("hidden", pane.id !== `preview-pane-${target}`);
        });
      });
    });
  }

  async function initApp() {
    if (document.body.dataset.page !== "app") return;

    bindLandingPreviewTabs();
    const landingView = document.getElementById("landing-view");
    const appShell = document.getElementById("app-shell");

    const user = await checkOptionalAuth();
    document.documentElement.classList.remove("has-session-pending");

    if (!user) {
      landingView?.classList.remove("hidden");
      appShell?.classList.add("hidden");
      return;
    }

    landingView?.classList.add("hidden");
    appShell?.classList.remove("hidden");

    applyUserToUi(user);
    bindModalDismissals();
    bindNavigationAndMenus();
    bindTaskEvents();
    bindDashboardEvents();
    bindGlobalSearch();
    bindSettings();

    setOnDataMutated(async () => {
      await loadDashboard();
      renderCalendar();
      checkAndNotifyOverdue(getAllTasks());
    });

    try {
      await Promise.all([loadCategories(), loadTasks()]);
      await loadDashboard();
      renderCalendar();
      checkAndNotifyOverdue(getAllTasks());
    } catch (err) {
      showToast(err.message, "error");
    }

    global.setInterval(async () => {
      if (!global.MyTasksApi.getToken()) return;
      try {
        await loadTasks();
        await loadDashboard();
        renderCalendar();
        checkAndNotifyOverdue(getAllTasks());
      } catch (_err) {
        // Ignoré lors de la vérification périodique silencieuse.
      }
    }, 5 * 60 * 1000);

    const initialHash = global.location.hash.replace("#", "");
    switchView(initialHash || "dashboard", false);

    global.addEventListener("hashchange", () => {
      const hashView = global.location.hash.replace("#", "");
      if (VALID_VIEWS.includes(hashView)) {
        switchView(hashView, false);
      }
    });
  }

  document.addEventListener("DOMContentLoaded", initApp);
})(window);
