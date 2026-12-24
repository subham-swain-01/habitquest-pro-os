(function () {
  const state = {
    user: null,
    dashboard: null,
    activeCategory: "ALL",
    chartRange: 7,
    authMode: "login",
    openMenuId: null,
  };

  const $ = (id) => document.getElementById(id);

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  let toastTimer = null;
  function showToast(msg) {
    const el = $("toast");
    $("toastMessage").textContent = msg;
    el.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.add("hidden"), 2600);
  }

  function setTodayHeader() {
    const now = new Date();
    const formatted = now.toLocaleDateString("en-US", {
      weekday: "long",
      month: "short",
      day: "numeric",
    });
    $("todayDateLabel").textContent = formatted;
  }

  function applyTheme(theme) {
    const t = theme === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", t);
    localStorage.setItem("hq_theme", t);
    $("themeIconSun").classList.toggle("hidden", t === "light");
    $("themeIconMoon").classList.toggle("hidden", t === "dark");
  }

  function openModal(id) {
    $(id).classList.remove("hidden");
  }

  function closeModal(id) {
    $(id).classList.add("hidden");
  }

  function setSyncStatus(text) {
    $("syncStatusText").textContent = text;
  }

  // ---------- AUTH ----------
  function setAuthMode(mode) {
    state.authMode = mode;
    const isSignup = mode === "signup";
    $("tabLogin").classList.toggle("active", !isSignup);
    $("tabSignup").classList.toggle("active", isSignup);
    $("nameFieldGroup").classList.toggle("hidden", !isSignup);
    $("authName").required = isSignup;
    $("authTitle").textContent = isSignup ? "Create your workspace" : "Sign in to HabitQuest";
    $("authSubmitBtn").textContent = isSignup ? "Create account" : "Log in";
    $("authError").classList.add("hidden");
  }

  function showAuthGate() {
    $("authGate").classList.remove("hidden");
    $("workspaceMain").classList.add("hidden");
    $("userInitials").textContent = "?";
    $("newRoutineTopBtn").classList.add("hidden");
    $("openBackupTopBtn").classList.add("hidden");
    $("notifyBtn").classList.add("hidden");
    HQNotify.stopScheduler();
  }

  function showWorkspace() {
    $("authGate").classList.add("hidden");
    $("workspaceMain").classList.remove("hidden");
    $("newRoutineTopBtn").classList.remove("hidden");
    $("openBackupTopBtn").classList.remove("hidden");
    $("notifyBtn").classList.remove("hidden");

    const parts = (state.user.name || "U").trim().split(/\s+/);
    const initials = parts.map((p) => p[0]).join("").slice(0, 2).toUpperCase();
    $("userInitials").textContent = initials;
    $("acctName").textContent = state.user.name;
    $("acctEmail").textContent = state.user.email;
    $("notifyDot").classList.toggle("hidden", !state.user.notifications_enabled);

    if (state.user.theme) applyTheme(state.user.theme);
    HQNotify.startScheduler(() => state, (msg) => showToast(msg));
  }

  // ---------- DASHBOARD DATA ----------
  async function loadDashboard() {
    try {
      const data = await HQApi.getDashboard();
      state.dashboard = data;
      await HQStorage.saveDashboardSnapshot(state.user.id, data);
      setSyncStatus("SAVED LOCALLY");
      renderDashboard();
    } catch (err) {
      if (err.status === 401) {
        HQApi.setToken("");
        state.user = null;
        showAuthGate();
        return;
      }
      // Offline fallback to IndexedDB
      const cached = await HQStorage.loadDashboardSnapshot(state.user.id);
      if (cached) {
        state.dashboard = cached;
        setSyncStatus("OFFLINE · IDB");
        renderDashboard();
        showToast("Loaded from IndexedDB offline cache");
      } else {
        showToast(err.message || "Failed to load workspace");
      }
    }
  }

  // ---------- RENDERERS ----------
  function renderDashboard() {
    const d = state.dashboard;
    if (!d) return;

    const hasRoutines = d.routines && d.routines.length > 0;
    $("emptyState").classList.toggle("hidden", hasRoutines);
    $("dashboardGrid").classList.toggle("hidden", !hasRoutines);

    if (!hasRoutines) return;

    $("todayCountBadge").textContent = `${d.summary.completed_today}/${d.summary.total_routines}`;
    $("statRate7d").textContent = `${d.summary.rate_7d}%`;
    $("statRate30d").textContent = `${d.summary.rate_30d}%`;
    $("statBestDaily").textContent = `${d.summary.best_daily_streak}d`;
    $("statBestWeekly").textContent = `${d.summary.best_weekly_streak}w`;

    renderRoutineList();
    renderHeatmap();
    renderVelocityChart();
    renderAuditList();
  }

  function renderRoutineList() {
    const listEl = $("routineList");
    const routines = state.dashboard.routines || [];
    const filtered =
      state.activeCategory === "ALL"
        ? routines
        : routines.filter((r) => r.category.toUpperCase() === state.activeCategory);

    if (filtered.length === 0) {
      listEl.innerHTML = `<div style="padding:24px 8px;color:var(--text-muted);font-size:13px;">No routines in this category yet.</div>`;
      return;
    }

    listEl.innerHTML = filtered
      .map((r) => {
        const checkedClass = r.completed_today ? "checked" : "";
        const doneClass = r.completed_today ? "is-done" : "";
        const weeklyPill = r.weekly_streak > 0 ? `<span class="weekly-streak-pill" title="Weekly target streak">${r.weekly_streak}w</span>` : "";
        const reminderTag = r.reminder_time ? ` · ${escapeHtml(r.reminder_time)}` : "";
        const menuHidden = state.openMenuId === r.id ? "" : "hidden";

        return `
          <div class="routine-row ${doneClass}" data-id="${r.id}">
            <div class="routine-left">
              <button class="check-box ${checkedClass}" data-action="toggle" data-id="${r.id}" aria-label="Toggle check-in">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">
                  <polyline points="20 6 9 17 4 12"></polyline>
                </svg>
              </button>
              <div class="routine-info">
                <div class="routine-title">${escapeHtml(r.title)}</div>
                <div class="routine-meta">
                  <span class="cat-label cat-${escapeHtml(r.category)}">${escapeHtml(r.category)}</span>
                  <span>· ${r.target_days_per_week}D / WEEK${reminderTag}</span>
                </div>
              </div>
            </div>
            <div class="routine-right">
              ${weeklyPill}
              <span class="streak-badge" title="Daily streak: ${r.daily_streak}d | Weekly streak: ${r.weekly_streak}w">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
                  <path d="M12 2c1 4 5 6 5 11a5 5 0 0 1-10 0c0-2 1-4 2-5 0 2 1.5 3 2.5 3 .5-2 0-5 .5-9z"></path>
                </svg>
                ${r.daily_streak}d
              </span>
              <button class="menu-btn" data-action="menu" data-id="${r.id}" aria-label="Routine options">···</button>
              <div class="row-menu ${menuHidden}">
                <button type="button" data-action="edit" data-id="${r.id}">Edit routine</button>
                <button type="button" class="danger" data-action="delete" data-id="${r.id}">Delete</button>
              </div>
            </div>
          </div>
        `;
      })
      .join("");
  }

  function renderHeatmap() {
    const grid = $("heatmapGrid");
    const cells = state.dashboard.matrix_30d || [];
    grid.innerHTML = cells
      .map(
        (c) => `
        <div class="heat-cell lv-${c.level}"
             title="${escapeHtml(c.date)} (${escapeHtml(c.label)}): ${c.count}/${c.total} completed (${c.ratio}%)">
        </div>`
      )
      .join("");
  }

  function renderVelocityChart() {
    const container = $("velocityChart");
    const data = state.chartRange === 30 ? state.dashboard.matrix_30d : state.dashboard.velocity_7d;
    $("velocityTitle").textContent = state.chartRange === 30 ? "30-day progress" : "Weekly velocity";
    $("velocitySubtitle").textContent =
      state.chartRange === 30 ? "Daily completion volume over the last 30 days." : "Completed actions, day by day.";

    const maxVal = Math.max(4, ...data.map((d) => d.count));
    const yTicks = [maxVal, Math.round(maxVal * 0.75), Math.round(maxVal * 0.5), Math.round(maxVal * 0.25), 0];

    const barsHtml = data
      .map((d, idx) => {
        const pct = maxVal > 0 ? Math.round((d.count / maxVal) * 100) : 0;
        const showLabel = state.chartRange === 7 ? d.weekday : idx % 5 === 0 || idx === data.length - 1 ? d.label.split(" ")[1] : "";
        return `
          <div class="chart-col" title="${escapeHtml(d.date)}: ${d.count}/${d.total} completed (${d.ratio}%)">
            <div class="bar-track">
              <div class="bar-fill ${d.count === 0 ? "zero" : ""}" style="height: ${pct}%"></div>
            </div>
            <span class="bar-label">${escapeHtml(showLabel)}</span>
          </div>
        `;
      })
      .join("");

    container.innerHTML = `
      <div class="chart-y-axis">${yTicks.map((t) => `<span>${t}</span>`).join("")}</div>
      <div class="chart-bars">${barsHtml}</div>
    `;
  }

  function renderAuditList() {
    const el = $("auditList");
    const items = state.dashboard.audit || [];
    if (items.length === 0) {
      el.innerHTML = `<div style="color:var(--text-muted);font-size:13px;">No check-ins logged yet. Mark a routine to record signal.</div>`;
      return;
    }
    el.innerHTML = items
      .map(
        (a) => `
        <div class="audit-item">
          <div class="audit-badge">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
          </div>
          <div>
            <div class="audit-title">${escapeHtml(a.title)}</div>
            <div class="audit-meta">${escapeHtml(a.checkin_date)} &nbsp;·&nbsp; ${escapeHtml(a.category.toUpperCase())}</div>
          </div>
        </div>
      `
      )
      .join("");
  }

  // ---------- ROUTINE MODAL ----------
  function openRoutineModal(routine = null) {
    $("routineIdInput").value = routine ? routine.id : "";
    $("routineTitleInput").value = routine ? routine.title : "";
    $("routineCategoryInput").value = routine ? routine.category : "Focus";
    $("routineTargetInput").value = routine ? String(routine.target_days_per_week) : "5";
    $("routineReminderInput").value = routine ? routine.reminder_time || "" : "";
    $("routineNotesInput").value = routine ? routine.notes || "" : "";
    $("routineModalTitle").textContent = routine ? "Edit routine" : "New routine";
    $("saveRoutineBtn").textContent = routine ? "Update routine" : "Save routine";
    openModal("routineModal");
    setTimeout(() => $("routineTitleInput").focus(), 50);
  }

  // ---------- EVENT BINDINGS ----------
  function bindEvents() {
    // Auth tabs & submit
    $("tabLogin").addEventListener("click", () => setAuthMode("login"));
    $("tabSignup").addEventListener("click", () => setAuthMode("signup"));

    $("authForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      $("authError").classList.add("hidden");
      const email = $("authEmail").value.trim();
      const password = $("authPassword").value;
      const name = $("authName").value.trim();
      try {
        const res =
          state.authMode === "signup"
            ? await HQApi.signup({ name, email, password })
            : await HQApi.login({ email, password });
        HQApi.setToken(res.token);
        state.user = res.user;
        showWorkspace();
        await loadDashboard();
        showToast(state.authMode === "signup" ? "Workspace created" : "Signed in");
      } catch (err) {
        $("authError").textContent = err.message;
        $("authError").classList.remove("hidden");
      }
    });

    // Logout
    $("logoutBtn").addEventListener("click", async () => {
      try {
        await HQApi.logout();
      } catch {
        // ignore
      }
      HQApi.setToken("");
      await HQStorage.clearWorkspace();
      state.user = null;
      state.dashboard = null;
      closeModal("accountModal");
      showAuthGate();
      showToast("Logged out");
    });

    // Theme toggle
    $("themeToggleBtn").addEventListener("click", async () => {
      const current = document.documentElement.getAttribute("data-theme") || "dark";
      const next = current === "dark" ? "light" : "dark";
      applyTheme(next);
      if (state.user) {
        state.user.theme = next;
        try {
          await HQApi.updateSettings({ theme: next });
        } catch {
          // persisted in localStorage
        }
      }
    });

    // Open routine modals
    ["newRoutineTopBtn", "heroAddBtn", "emptyStartBtn", "cardAddBtn"].forEach((id) => {
      $(id).addEventListener("click", () => openRoutineModal(null));
    });

    // Load sample routines
    $("loadSamplesBtn").addEventListener("click", async () => {
      try {
        await HQApi.loadSamples();
        await loadDashboard();
        showToast("Sample routines loaded");
      } catch (err) {
        showToast(err.message);
      }
    });

    // Save routine
    $("routineForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const id = $("routineIdInput").value;
      const payload = {
        title: $("routineTitleInput").value.trim(),
        category: $("routineCategoryInput").value,
        target_days_per_week: parseInt($("routineTargetInput").value, 10),
        reminder_time: $("routineReminderInput").value,
        notes: $("routineNotesInput").value.trim(),
      };
      try {
        if (id) {
          await HQApi.updateRoutine(id, payload);
          showToast("Routine updated");
        } else {
          await HQApi.createRoutine(payload);
          showToast("Routine created");
        }
        closeModal("routineModal");
        await loadDashboard();
      } catch (err) {
        showToast(err.message);
      }
    });

    // Category filter bar
    $("categoryBar").addEventListener("click", (e) => {
      const btn = e.target.closest(".cat-pill");
      if (!btn) return;
      state.activeCategory = btn.dataset.category;
      document.querySelectorAll(".cat-pill").forEach((el) => el.classList.toggle("active", el === btn));
      renderRoutineList();
    });

    // Velocity chart 7D / 30D toggle
    document.querySelectorAll(".range-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.chartRange = parseInt(btn.dataset.range, 10);
        document.querySelectorAll(".range-btn").forEach((b) => b.classList.toggle("active", b === btn));
        renderVelocityChart();
      });
    });

    // Routine list interactions (check-in toggle, menu, edit, delete)
    $("routineList").addEventListener("click", async (e) => {
      const btn = e.target.closest("[data-action]");
      if (!btn) return;
      const action = btn.dataset.action;
      const id = parseInt(btn.dataset.id, 10);

      if (action === "toggle") {
        try {
          const res = await HQApi.toggleCheckin(id);
          await loadDashboard();
          showToast(res.checked ? "Check-in logged" : "Check-in removed");
        } catch (err) {
          showToast(err.message);
        }
      } else if (action === "menu") {
        e.stopPropagation();
        state.openMenuId = state.openMenuId === id ? null : id;
        renderRoutineList();
      } else if (action === "edit") {
        state.openMenuId = null;
        const r = state.dashboard.routines.find((x) => x.id === id);
        if (r) openRoutineModal(r);
      } else if (action === "delete") {
        state.openMenuId = null;
        if (confirm("Delete this routine and its check-in history?")) {
          try {
            await HQApi.deleteRoutine(id);
            await loadDashboard();
            showToast("Routine deleted");
          } catch (err) {
            showToast(err.message);
          }
        }
      }
    });

    document.addEventListener("click", () => {
      if (state.openMenuId !== null) {
        state.openMenuId = null;
        renderRoutineList();
      }
    });

    // Backup modal
    async function openBackup() {
      const stats = await HQStorage.getStats();
      $("idbStatusLabel").textContent = stats.supported ? "Synced" : "Unavailable";
      $("idbCountLabel").textContent = String(stats.routineCount);
      openModal("backupModal");
    }
    $("openBackupTopBtn").addEventListener("click", openBackup);
    $("heroBackupBtn").addEventListener("click", openBackup);

    $("exportJsonBtn").addEventListener("click", () => {
      window.location.href = "/api/v1/backup/export?format=json";
      showToast("Exported JSON backup");
    });

    $("exportCsvBtn").addEventListener("click", () => {
      window.location.href = "/api/v1/backup/export?format=csv";
      showToast("Exported CSV backup");
    });

    $("importBackupBtn").addEventListener("click", async () => {
      const file = $("importFileInput").files[0];
      if (!file) {
        showToast("Select a .json or .csv file first");
        return;
      }
      const replaceExisting = $("replaceExistingCheckbox").checked;
      try {
        if (file.name.toLowerCase().endsWith(".json")) {
          const text = await file.text();
          const parsed = JSON.parse(text);
          const routines = Array.isArray(parsed) ? parsed : parsed.routines || [];
          const res = await HQApi.importJson({ routines, replace_existing: replaceExisting });
          showToast(`Imported ${res.imported_routines} routines & ${res.imported_checkins} check-ins`);
        } else {
          const res = await HQApi.importCsv(file, replaceExisting);
          showToast(`Imported ${res.imported_routines} routines & ${res.imported_checkins} check-ins`);
        }
        $("importFileInput").value = "";
        closeModal("backupModal");
        await loadDashboard();
      } catch (err) {
        showToast(err.message || "Import failed");
      }
    });

    // Notifications modal
    $("notifyBtn").addEventListener("click", async () => {
      $("notifPermLabel").textContent = HQNotify.getPermission();
      $("notifEnabledToggle").checked = Boolean(state.user && state.user.notifications_enabled);
      $("emailNotifEnabledToggle").checked = Boolean(state.user && state.user.email_reminders_enabled);
      $("defaultReminderInput").value = (state.user && state.user.default_reminder_time) || "20:00";
      $("smtpStatusLabel").textContent = "Checking...";
      openModal("notifyModal");
      try {
        const st = await HQApi.notificationStatus();
        $("smtpStatusLabel").textContent = st.smtp_configured ? "Configured" : "Not configured";
        $("smtpStatusLabel").style.color = st.smtp_configured ? "var(--accent)" : "var(--amber)";
      } catch {
        $("smtpStatusLabel").textContent = "Unavailable";
      }
    });

    $("testEmailBtn").addEventListener("click", async () => {
      try {
        const res = await HQApi.sendTestEmail();
        showToast(res.message || "Test email sent");
      } catch (err) {
        showToast(err.message || "Failed to send test email");
      }
    });

    $("requestPermBtn").addEventListener("click", async () => {
      const perm = await HQNotify.requestPermission();
      $("notifPermLabel").textContent = perm;
      showToast(`Notification permission: ${perm}`);
    });

    $("testNotifBtn").addEventListener("click", () => {
      const sent = HQNotify.send("HabitQuest PRO // OS", "Daily reminders are active.");
      if (!sent) showToast("In-app test alert (grant browser permission for OS notifications)");
    });

    $("saveNotifBtn").addEventListener("click", async () => {
      const enabled = $("notifEnabledToggle").checked;
      const emailEnabled = $("emailNotifEnabledToggle").checked;
      const defaultTime = $("defaultReminderInput").value || "20:00";
      try {
        const res = await HQApi.updateSettings({
          notifications_enabled: enabled,
          email_reminders_enabled: emailEnabled,
          default_reminder_time: defaultTime,
        });
        state.user = res.user;
        $("notifyDot").classList.toggle("hidden", !state.user.notifications_enabled);
        closeModal("notifyModal");
        showToast("Reminder preferences saved");
      } catch (err) {
        showToast(err.message);
      }
    });

    // Account modal
    $("userMenuBtn").addEventListener("click", () => {
      if (state.user) openModal("accountModal");
    });

    // Modal close buttons
    document.querySelectorAll("[data-close]").forEach((btn) => {
      btn.addEventListener("click", () => closeModal(btn.dataset.close));
    });
    document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
      backdrop.addEventListener("click", (e) => {
        if (e.target === backdrop) backdrop.classList.add("hidden");
      });
    });
  }

  // ---------- INIT ----------
  async function init() {
    setTodayHeader();
    applyTheme(localStorage.getItem("hq_theme") || "dark");
    bindEvents();

    try {
      const res = await HQApi.me();
      state.user = res.user;
      showWorkspace();
      await loadDashboard();
    } catch {
      showAuthGate();
    }
  }

  init();
})();
