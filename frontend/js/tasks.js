/**
 * Gestion CRUD des tâches et catégories côté frontend.
 */
(function (global) {
  "use strict";

  const { categoriesApi, tasksApi } = global.MyTasksApi;
  const {
    closeModal,
    escapeHtml,
    formatDate,
    getPriorityLabel,
    getStatusLabel,
    iconSvg,
    openModal,
    setButtonLoading,
    showToast,
  } = global.MyTasksUtils;

  const state = {
    tasks: [],
    allTasksForCalendar: [],
    categories: [],
    filters: {
      search: "",
      category_id: "",
      priority: "",
      status: "",
      sort: "created_desc",
    },
    pendingDelete: null,
    onDataMutated: null,
  };

  function setOnDataMutated(callback) {
    state.onDataMutated = callback;
  }

  async function notifyMutation() {
    if (typeof state.onDataMutated === "function") {
      await state.onDataMutated();
    }
  }

  function populateCategorySelects() {
    const filterSelect = document.getElementById("filter-category");
    const modalSelect = document.getElementById("task-category-input");

    if (filterSelect) {
      const currentVal = filterSelect.value;
      filterSelect.innerHTML = '<option value="">Toutes les catégories</option>';
      state.categories.forEach((cat) => {
        const opt = document.createElement("option");
        opt.value = String(cat.id);
        opt.textContent = cat.name;
        filterSelect.appendChild(opt);
      });
      filterSelect.value = currentVal;
    }

    if (modalSelect) {
      const currentVal = modalSelect.value;
      modalSelect.innerHTML = '<option value="">Aucune catégorie</option>';
      state.categories.forEach((cat) => {
        const opt = document.createElement("option");
        opt.value = String(cat.id);
        opt.textContent = cat.name;
        modalSelect.appendChild(opt);
      });
      modalSelect.value = currentVal;
    }
  }

  async function loadCategories() {
    state.categories = await categoriesApi.list();
    populateCategorySelects();
    renderCategoriesView();
    return state.categories;
  }

  async function loadAllTasksForCalendar() {
    state.allTasksForCalendar = await tasksApi.list({ sort: "due_asc" });
    updatePendingBadge();
    return state.allTasksForCalendar;
  }

  async function loadTasks() {
    const loadingEl = document.getElementById("tasks-loading");
    const emptyEl = document.getElementById("tasks-empty");
    const listEl = document.getElementById("tasks-list");

    if (loadingEl) loadingEl.classList.remove("hidden");
    if (emptyEl) emptyEl.classList.add("hidden");
    if (listEl) listEl.innerHTML = "";

    try {
      state.tasks = await tasksApi.list(state.filters);
      renderTasksList();
      await loadAllTasksForCalendar();
      return state.tasks;
    } finally {
      if (loadingEl) loadingEl.classList.add("hidden");
    }
  }

  function updatePendingBadge() {
    const badge = document.getElementById("sidebar-pending-count");
    if (!badge) return;
    const pendingCount = state.allTasksForCalendar.filter((t) => t.status !== "done").length;
    badge.textContent = String(pendingCount);
  }

  function renderTasksList() {
    const emptyEl = document.getElementById("tasks-empty");
    const listEl = document.getElementById("tasks-list");
    if (!listEl || !emptyEl) return;

    if (state.tasks.length === 0) {
      listEl.innerHTML = "";
      emptyEl.classList.remove("hidden");
      return;
    }

    emptyEl.classList.add("hidden");
    listEl.innerHTML = state.tasks
      .map((task) => {
        const isDone = task.status === "done";
        const catBadge = task.category
          ? `<span class="badge badge-category"><span class="badge-dot" style="background-color:${escapeHtml(
              task.category.color
            )}"></span>${escapeHtml(task.category.name)}</span>`
          : "";

        const dueBadge = task.due_date
          ? `<span class="badge badge-due ${task.is_overdue ? "overdue" : ""}">${iconSvg(
              "clock",
              "icon icon-sm"
            )}<span>${escapeHtml(formatDate(task.due_date))}${task.is_overdue ? " (En retard)" : ""}</span></span>`
          : "";

        const descHtml = task.description
          ? `<p class="task-description">${escapeHtml(task.description)}</p>`
          : "";

        return `
          <article class="task-item ${isDone ? "is-completed" : ""}" data-task-id="${task.id}">
            <button
              type="button"
              class="task-check-btn ${isDone ? "checked" : ""}"
              data-task-toggle="${task.id}"
              aria-label="${isDone ? "Réouvrir la tâche" : "Marquer comme terminée"}"
              title="${isDone ? "Réouvrir la tâche" : "Marquer comme terminée"}"
            >
              ${iconSvg("check", "icon icon-sm")}
            </button>

            <div class="task-body">
              <div class="task-top-row">
                <h3 class="task-title">${escapeHtml(task.title)}</h3>
                <span class="badge badge-priority-${escapeHtml(task.priority)}">
                  ${iconSvg("priority", "icon icon-sm")}
                  <span>${escapeHtml(getPriorityLabel(task.priority))}</span>
                </span>
              </div>
              ${descHtml}
              <div class="task-meta">
                <span class="badge badge-category">${escapeHtml(getStatusLabel(task.status))}</span>
                ${catBadge}
                ${dueBadge}
              </div>
            </div>

            <div class="task-actions">
              <button type="button" class="btn-icon" data-task-edit="${task.id}" aria-label="Modifier la tâche" title="Modifier">
                ${iconSvg("edit", "icon icon-sm")}
              </button>
              <button type="button" class="btn-icon danger" data-task-delete="${task.id}" aria-label="Supprimer la tâche" title="Supprimer">
                ${iconSvg("delete", "icon icon-sm")}
              </button>
            </div>
          </article>
        `;
      })
      .join("");
  }

  function renderCategoriesView() {
    const grid = document.getElementById("categories-grid");
    if (!grid) return;

    if (state.categories.length === 0) {
      grid.innerHTML = `
        <div class="empty-state">
          <h2 class="empty-state-title">Aucune catégorie</h2>
          <p class="empty-state-desc">Ajoutez votre première catégorie pour organiser vos tâches.</p>
        </div>
      `;
      return;
    }

    grid.innerHTML = state.categories
      .map(
        (cat) => `
        <article class="category-card" data-category-id="${cat.id}">
          <div class="category-card-info">
            <span class="category-swatch" style="background-color:${escapeHtml(cat.color)}"></span>
            <div style="min-width:0">
              <div class="category-name">${escapeHtml(cat.name)}</div>
              <div class="category-count">${cat.task_count} tâche${cat.task_count > 1 ? "s" : ""}</div>
            </div>
          </div>
          <div class="task-actions">
            <button type="button" class="btn-icon" data-category-edit="${cat.id}" aria-label="Modifier la catégorie" title="Modifier">
              ${iconSvg("edit", "icon icon-sm")}
            </button>
            <button type="button" class="btn-icon danger" data-category-delete="${cat.id}" aria-label="Supprimer la catégorie" title="Supprimer">
              ${iconSvg("delete", "icon icon-sm")}
            </button>
          </div>
        </article>
      `
      )
      .join("");
  }

  function openTaskModal(task = null, prefillDate = "") {
    const form = document.getElementById("task-form");
    const titleHeading = document.getElementById("task-modal-title");
    const errorEl = document.querySelector('[data-task-error="title"]');
    if (!form || !titleHeading) return;

    if (errorEl) errorEl.textContent = "";
    form.reset();

    if (task) {
      titleHeading.textContent = "Modifier la tâche";
      document.getElementById("task-id-input").value = String(task.id);
      document.getElementById("task-title-input").value = task.title;
      document.getElementById("task-desc-input").value = task.description || "";
      document.getElementById("task-due-input").value = task.due_date || "";
      document.getElementById("task-priority-input").value = task.priority;
      document.getElementById("task-category-input").value = task.category_id ? String(task.category_id) : "";
      document.getElementById("task-status-input").value = task.status;
    } else {
      titleHeading.textContent = "Nouvelle tâche";
      document.getElementById("task-id-input").value = "";
      document.getElementById("task-priority-input").value = "medium";
      document.getElementById("task-status-input").value = "todo";
      document.getElementById("task-due-input").value = prefillDate || "";
    }

    openModal("task-modal");
    window.setTimeout(() => document.getElementById("task-title-input")?.focus(), 40);
  }

  function openCategoryModal(category = null) {
    const form = document.getElementById("category-form");
    const titleHeading = document.getElementById("category-modal-title");
    const errorEl = document.querySelector('[data-category-error="name"]');
    const colorInput = document.getElementById("category-color-input");
    const colorHex = document.getElementById("category-color-hex");
    if (!form || !titleHeading) return;

    if (errorEl) errorEl.textContent = "";
    form.reset();

    if (category) {
      titleHeading.textContent = "Modifier la catégorie";
      document.getElementById("category-id-input").value = String(category.id);
      document.getElementById("category-name-input").value = category.name;
      colorInput.value = category.color;
      colorHex.textContent = category.color;
    } else {
      titleHeading.textContent = "Nouvelle catégorie";
      document.getElementById("category-id-input").value = "";
      colorInput.value = "#6366F1";
      colorHex.textContent = "#6366F1";
    }

    openModal("category-modal");
    window.setTimeout(() => document.getElementById("category-name-input")?.focus(), 40);
  }

  function requestDeleteConfirmation(type, id, label) {
    state.pendingDelete = { type, id };
    const messageEl = document.getElementById("confirm-modal-message");
    if (messageEl) {
      messageEl.textContent =
        type === "task"
          ? `Voulez-vous vraiment supprimer la tâche « ${label} » ? Cette action est irréversible.`
          : `Voulez-vous vraiment supprimer la catégorie « ${label} » ? Les tâches associées seront conservées sans catégorie.`;
    }
    openModal("confirm-modal");
  }

  async function toggleTaskStatus(taskId) {
    const task =
      state.tasks.find((t) => t.id === taskId) ||
      state.allTasksForCalendar.find((t) => t.id === taskId);
    if (!task) return;

    const nextStatus = task.status === "done" ? "todo" : "done";
    try {
      await tasksApi.patch(taskId, { status: nextStatus });
      showToast(nextStatus === "done" ? "Tâche marquée comme terminée." : "Tâche réouverte.", "success");
      await Promise.all([loadTasks(), loadCategories()]);
      await notifyMutation();
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  function bindTaskEvents() {
    const taskForm = document.getElementById("task-form");
    if (taskForm) {
      taskForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const errorEl = document.querySelector('[data-task-error="title"]');
        const title = document.getElementById("task-title-input").value.trim();
        if (!title) {
          if (errorEl) errorEl.textContent = "Le titre de la tâche est obligatoire.";
          return;
        }
        if (errorEl) errorEl.textContent = "";

        const taskId = document.getElementById("task-id-input").value;
        const categoryVal = document.getElementById("task-category-input").value;
        const payload = {
          title,
          description: document.getElementById("task-desc-input").value.trim() || null,
          due_date: document.getElementById("task-due-input").value || null,
          priority: document.getElementById("task-priority-input").value,
          category_id: categoryVal ? Number(categoryVal) : null,
          status: document.getElementById("task-status-input").value,
        };

        const submitBtn = document.getElementById("task-submit-btn");
        setButtonLoading(submitBtn, true, "Enregistrer", "Enregistrement...");
        try {
          if (taskId) {
            await tasksApi.update(Number(taskId), payload);
            showToast("Tâche mise à jour.", "success");
          } else {
            await tasksApi.create(payload);
            showToast("Tâche créée.", "success");
          }
          closeModal("task-modal");
          await Promise.all([loadTasks(), loadCategories()]);
          await notifyMutation();
        } catch (err) {
          showToast(err.message, "error");
        } finally {
          setButtonLoading(submitBtn, false, "Enregistrer");
        }
      });
    }

    const categoryForm = document.getElementById("category-form");
    if (categoryForm) {
      const colorInput = document.getElementById("category-color-input");
      const colorHex = document.getElementById("category-color-hex");
      colorInput?.addEventListener("input", () => {
        if (colorHex) colorHex.textContent = colorInput.value.toUpperCase();
      });

      categoryForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const errorEl = document.querySelector('[data-category-error="name"]');
        const name = document.getElementById("category-name-input").value.trim();
        if (!name) {
          if (errorEl) errorEl.textContent = "Le nom de la catégorie est requis.";
          return;
        }
        if (errorEl) errorEl.textContent = "";

        const catId = document.getElementById("category-id-input").value;
        const payload = {
          name,
          color: colorInput.value.toUpperCase(),
        };

        const submitBtn = document.getElementById("category-submit-btn");
        setButtonLoading(submitBtn, true, "Enregistrer", "Enregistrement...");
        try {
          if (catId) {
            await categoriesApi.update(Number(catId), payload);
            showToast("Catégorie mise à jour.", "success");
          } else {
            await categoriesApi.create(payload);
            showToast("Catégorie créée.", "success");
          }
          closeModal("category-modal");
          await Promise.all([loadCategories(), loadTasks()]);
          await notifyMutation();
        } catch (err) {
          showToast(err.message, "error");
        } finally {
          setButtonLoading(submitBtn, false, "Enregistrer");
        }
      });
    }

    const confirmDeleteBtn = document.getElementById("confirm-delete-btn");
    if (confirmDeleteBtn) {
      confirmDeleteBtn.addEventListener("click", async () => {
        if (!state.pendingDelete) return;
        const { type, id } = state.pendingDelete;
        setButtonLoading(confirmDeleteBtn, true, "Supprimer", "Suppression...");
        try {
          if (type === "task") {
            await tasksApi.remove(id);
            showToast("Tâche supprimée.", "success");
          } else {
            await categoriesApi.remove(id);
            showToast("Catégorie supprimée.", "success");
          }
          closeModal("confirm-modal");
          state.pendingDelete = null;
          await Promise.all([loadCategories(), loadTasks()]);
          await notifyMutation();
        } catch (err) {
          showToast(err.message, "error");
        } finally {
          setButtonLoading(confirmDeleteBtn, false, "Supprimer");
        }
      });
    }

    document.getElementById("tasks-list")?.addEventListener("click", (event) => {
      const toggleBtn = event.target.closest("[data-task-toggle]");
      if (toggleBtn) {
        toggleTaskStatus(Number(toggleBtn.dataset.taskToggle));
        return;
      }

      const editBtn = event.target.closest("[data-task-edit]");
      if (editBtn) {
        const task = state.tasks.find((t) => t.id === Number(editBtn.dataset.taskEdit));
        if (task) openTaskModal(task);
        return;
      }

      const deleteBtn = event.target.closest("[data-task-delete]");
      if (deleteBtn) {
        const task = state.tasks.find((t) => t.id === Number(deleteBtn.dataset.taskDelete));
        if (task) requestDeleteConfirmation("task", task.id, task.title);
      }
    });

    document.getElementById("categories-grid")?.addEventListener("click", (event) => {
      const editBtn = event.target.closest("[data-category-edit]");
      if (editBtn) {
        const cat = state.categories.find((c) => c.id === Number(editBtn.dataset.categoryEdit));
        if (cat) openCategoryModal(cat);
        return;
      }

      const deleteBtn = event.target.closest("[data-category-delete]");
      if (deleteBtn) {
        const cat = state.categories.find((c) => c.id === Number(deleteBtn.dataset.categoryDelete));
        if (cat) requestDeleteConfirmation("category", cat.id, cat.name);
      }
    });

    document.getElementById("new-category-btn")?.addEventListener("click", () => openCategoryModal());

    [
      ["filter-category", "category_id"],
      ["filter-priority", "priority"],
      ["filter-status", "status"],
      ["sort-tasks", "sort"],
    ].forEach(([elId, filterKey]) => {
      document.getElementById(elId)?.addEventListener("change", (event) => {
        state.filters[filterKey] = event.target.value;
        loadTasks().catch((err) => showToast(err.message, "error"));
      });
    });
  }

  function findTaskById(taskId) {
    return (
      state.allTasksForCalendar.find((t) => t.id === taskId) ||
      state.tasks.find((t) => t.id === taskId) ||
      null
    );
  }

  global.MyTasksManager = {
    bindTaskEvents,
    findTaskById,
    getAllTasks: () => state.allTasksForCalendar,
    loadCategories,
    loadTasks,
    openTaskModal,
    setFilterSearch: (value) => {
      state.filters.search = value;
    },
    setOnDataMutated,
    toggleTaskStatus,
  };
})(window);
