/**
 * Tableau de bord statistiques, alertes d'échéance et vue Calendrier.
 */
(function (global) {
  "use strict";

  const { statsApi } = global.MyTasksApi;
  const { escapeHtml, formatDate, formatDateTime, getPriorityLabel, iconSvg, showToast } =
    global.MyTasksUtils;

  const OVERDUE_SIG_KEY = "mytasks_last_overdue_sig";

  const calendarState = {
    year: new Date().getFullYear(),
    month: new Date().getMonth(),
  };

  let overdueNotificationsEnabled = true;

  function setOverdueNotificationsEnabled(enabled) {
    overdueNotificationsEnabled = Boolean(enabled);
  }

  function sendBrowserOverdueNotification(overdueTasks) {
    if (!("Notification" in global) || global.Notification.permission !== "granted") {
      return;
    }
    const count = overdueTasks.length;
    const body =
      count === 1
        ? `Tâche en retard : ${overdueTasks[0].title} (échéance le ${formatDate(overdueTasks[0].due_date)})`
        : `${count} tâches ont dépassé leur échéance, dont « ${overdueTasks[0].title} ».`;

    const notif = new global.Notification("MyTasks — Rappel d'échéance", {
      body,
      icon: "assets/logo.svg",
      tag: "mytasks-overdue-alert",
    });
    notif.onclick = () => {
      global.focus();
      if (count === 1) {
        global.MyTasksManager.openTaskModal(overdueTasks[0]);
      } else {
        const tasksNav = document.querySelector('.nav-item[data-view="tasks"]');
        tasksNav?.click();
      }
      notif.close();
    };
  }

  function checkAndNotifyOverdue(tasks, forceNotify = false) {
    if (!overdueNotificationsEnabled || !Array.isArray(tasks)) return;

    const overdueTasks = tasks.filter((t) => t.status !== "done" && t.is_overdue);
    if (overdueTasks.length === 0) {
      global.sessionStorage.removeItem(OVERDUE_SIG_KEY);
      return;
    }

    const signature = overdueTasks
      .map((t) => `${t.id}:${t.due_date || ""}`)
      .sort()
      .join(",");

    const previousSignature = global.sessionStorage.getItem(OVERDUE_SIG_KEY);
    if (!forceNotify && previousSignature === signature) {
      return;
    }

    global.sessionStorage.setItem(OVERDUE_SIG_KEY, signature);

    const toastMessage =
      overdueTasks.length === 1
        ? `Tâche en retard : « ${overdueTasks[0].title} » (${formatDate(overdueTasks[0].due_date)}).`
        : `Vous avez ${overdueTasks.length} tâches en retard. Consultez la cloche d'alertes.`;

    showToast(toastMessage, "warning");
    sendBrowserOverdueNotification(overdueTasks);
  }

  function renderMiniTaskList(containerId, tasks, emptyMessage, showUpdated = false) {
    const container = document.getElementById(containerId);
    if (!container) return;

    if (!tasks || tasks.length === 0) {
      container.innerHTML = `<div class="mini-item"><span class="mini-item-sub">${escapeHtml(emptyMessage)}</span></div>`;
      return;
    }

    container.innerHTML = tasks
      .map((task) => {
        const subText = showUpdated
          ? `Mis à jour le ${formatDateTime(task.updated_at)}`
          : task.due_date
          ? `Échéance : ${formatDate(task.due_date)}${task.is_overdue ? " — En retard" : ""}`
          : "Sans date limite";

        return `
          <div class="mini-item">
            <div class="mini-item-main">
              <div class="mini-item-title">${escapeHtml(task.title)}</div>
              <div class="mini-item-sub">${escapeHtml(subText)}</div>
            </div>
            <div style="display:flex;align-items:center;gap:8px;flex-shrink:0;">
              <span class="badge badge-priority-${escapeHtml(task.priority)}">${escapeHtml(
          getPriorityLabel(task.priority)
        )}</span>
              <button type="button" class="btn-icon" data-quick-edit="${task.id}" aria-label="Ouvrir la tâche">
                ${iconSvg("edit", "icon icon-sm")}
              </button>
            </div>
          </div>
        `;
      })
      .join("");
  }

  function renderNotifications(tasks) {
    const listEl = document.getElementById("notifications-list");
    const badgeEl = document.getElementById("notification-badge");
    const enableBtn = document.getElementById("enable-browser-notif-btn");
    if (!listEl || !badgeEl) return;

    if (enableBtn) {
      const canAsk = "Notification" in global && global.Notification.permission === "default";
      enableBtn.classList.toggle("hidden", !canAsk);
    }

    const todayStr = new Date().toISOString().slice(0, 10);
    const alerts = tasks
      .filter((t) => t.status !== "done" && (t.is_overdue || t.due_date === todayStr))
      .sort((a, b) => Number(b.is_overdue) - Number(a.is_overdue));

    const hasOverdue = alerts.some((t) => t.is_overdue);
    badgeEl.classList.toggle("hidden", alerts.length === 0);
    badgeEl.classList.toggle("is-overdue", hasOverdue);
    badgeEl.textContent = alerts.length > 9 ? "9+" : String(alerts.length);

    if (alerts.length === 0) {
      listEl.innerHTML =
        '<div class="mini-item"><span class="mini-item-sub">Aucune tâche en retard ou prévue aujourd\'hui.</span></div>';
      return;
    }

    listEl.innerHTML = alerts
      .slice(0, 6)
      .map(
        (task) => `
        <button type="button" class="mini-item ${task.is_overdue ? "is-overdue-alert" : ""}" style="width:100%;text-align:left;" data-quick-edit="${task.id}">
          <div class="mini-item-main">
            <div class="mini-item-title">${escapeHtml(task.title)}</div>
            <div class="mini-item-sub">${
              task.is_overdue ? "En retard" : "Échéance aujourd'hui"
            } (${escapeHtml(formatDate(task.due_date))})</div>
          </div>
          <span class="badge ${task.is_overdue ? "badge-due overdue" : "badge-priority-medium"}">${
          task.is_overdue ? "Retard" : "Aujourd'hui"
        }</span>
        </button>
      `
      )
      .join("");
  }

  async function loadDashboard() {
    try {
      const stats = await statsApi.dashboard();
      document.getElementById("stat-total").textContent = String(stats.total_tasks);
      document.getElementById("stat-completed").textContent = String(stats.completed_tasks);
      document.getElementById("stat-in-progress").textContent = String(stats.in_progress_tasks);
      document.getElementById("stat-overdue").textContent = String(stats.overdue_tasks);

      const pct = Math.min(100, Math.max(0, stats.completion_percentage));
      document.getElementById("stat-progress-percent").textContent = `${pct} %`;
      document.getElementById("stat-progress-fill").style.width = `${pct}%`;
      document.getElementById("stat-progress-bar-wrap")?.setAttribute("aria-valuenow", String(pct));

      renderMiniTaskList(
        "dashboard-priority-list",
        stats.priority_tasks,
        "Aucune tâche active prioritaire pour le moment."
      );
      renderMiniTaskList(
        "dashboard-recent-list",
        stats.recent_tasks,
        "Aucune activité récente enregistrée.",
        true
      );
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  function formatIsoDate(year, monthIndex, day) {
    const mm = String(monthIndex + 1).padStart(2, "0");
    const dd = String(day).padStart(2, "0");
    return `${year}-${mm}-${dd}`;
  }

  function renderCalendar() {
    const grid = document.getElementById("calendar-grid");
    const label = document.getElementById("calendar-month-label");
    if (!grid || !label) return;

    const { year, month } = calendarState;
    const monthDate = new Date(year, month, 1);
    label.textContent = new Intl.DateTimeFormat("fr-FR", {
      month: "long",
      year: "numeric",
    }).format(monthDate);

    const tasksByDate = new Map();
    const allTasks = global.MyTasksManager.getAllTasks();
    allTasks.forEach((task) => {
      if (!task.due_date) return;
      if (!tasksByDate.has(task.due_date)) tasksByDate.set(task.due_date, []);
      tasksByDate.get(task.due_date).push(task);
    });

    const firstDayJs = monthDate.getDay();
    const startOffset = (firstDayJs + 6) % 7; // Lundi = 0
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const prevMonthDays = new Date(year, month, 0).getDate();
    const totalCells = Math.ceil((startOffset + daysInMonth) / 7) * 7;

    const today = new Date();
    const todayIso = formatIsoDate(today.getFullYear(), today.getMonth(), today.getDate());

    const cellsHtml = [];
    for (let i = 0; i < totalCells; i += 1) {
      let cellYear = year;
      let cellMonth = month;
      let dayNum;
      let isOutside = false;

      if (i < startOffset) {
        dayNum = prevMonthDays - startOffset + i + 1;
        cellMonth = month - 1;
        if (cellMonth < 0) {
          cellMonth = 11;
          cellYear -= 1;
        }
        isOutside = true;
      } else if (i >= startOffset + daysInMonth) {
        dayNum = i - (startOffset + daysInMonth) + 1;
        cellMonth = month + 1;
        if (cellMonth > 11) {
          cellMonth = 0;
          cellYear += 1;
        }
        isOutside = true;
      } else {
        dayNum = i - startOffset + 1;
      }

      const iso = formatIsoDate(cellYear, cellMonth, dayNum);
      const isToday = iso === todayIso;
      const dayTasks = tasksByDate.get(iso) || [];

      const pills = dayTasks
        .slice(0, 3)
        .map((t) => {
          const statusClass = t.status === "done" ? "completed" : t.is_overdue ? "overdue" : "";
          return `<button type="button" class="calendar-task-pill ${statusClass}" data-quick-edit="${t.id}" title="${escapeHtml(
            t.title
          )}">${escapeHtml(t.title)}</button>`;
        })
        .join("");

      const overflowHint =
        dayTasks.length > 3 ? `<span class="mini-item-sub">+${dayTasks.length - 3} autre(s)</span>` : "";

      cellsHtml.push(`
        <div class="calendar-day ${isOutside ? "is-outside" : ""} ${isToday ? "is-today" : ""}">
          <div class="calendar-day-num">
            <span>${dayNum}</span>
            <button type="button" class="btn-icon" style="width:22px;height:22px;" data-calendar-add="${iso}" aria-label="Ajouter une tâche le ${iso}" title="Ajouter une tâche">
              ${iconSvg("plus", "icon icon-sm")}
            </button>
          </div>
          <div class="calendar-day-tasks">
            ${pills}
            ${overflowHint}
          </div>
        </div>
      `);
    }

    grid.innerHTML = cellsHtml.join("");
    renderNotifications(allTasks);
  }

  function bindDashboardEvents() {
    document.getElementById("calendar-prev-btn")?.addEventListener("click", () => {
      calendarState.month -= 1;
      if (calendarState.month < 0) {
        calendarState.month = 11;
        calendarState.year -= 1;
      }
      renderCalendar();
    });

    document.getElementById("calendar-next-btn")?.addEventListener("click", () => {
      calendarState.month += 1;
      if (calendarState.month > 11) {
        calendarState.month = 0;
        calendarState.year += 1;
      }
      renderCalendar();
    });

    document.getElementById("calendar-today-btn")?.addEventListener("click", () => {
      const now = new Date();
      calendarState.year = now.getFullYear();
      calendarState.month = now.getMonth();
      renderCalendar();
    });

    document.addEventListener("click", (event) => {
      const editTrigger = event.target.closest("[data-quick-edit]");
      if (editTrigger) {
        const task = global.MyTasksManager.findTaskById(Number(editTrigger.dataset.quickEdit));
        if (task) {
          document.getElementById("notifications-dropdown")?.classList.add("hidden");
          global.MyTasksManager.openTaskModal(task);
        }
        return;
      }

      const addCalendarTrigger = event.target.closest("[data-calendar-add]");
      if (addCalendarTrigger) {
        global.MyTasksManager.openTaskModal(null, addCalendarTrigger.dataset.calendarAdd);
      }
    });
  }

  global.MyTasksDashboard = {
    bindDashboardEvents,
    checkAndNotifyOverdue,
    loadDashboard,
    renderCalendar,
    renderNotifications,
    setOverdueNotificationsEnabled,
  };
})(window);
