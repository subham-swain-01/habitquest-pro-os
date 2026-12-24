(function (global) {
  let timerId = null;
  const firedKeys = new Set();

  function getPermission() {
    if (!("Notification" in global)) return "unsupported";
    return Notification.permission;
  }

  async function requestPermission() {
    if (!("Notification" in global)) return "unsupported";
    return await Notification.requestPermission();
  }

  function send(title, body) {
    if ("Notification" in global && Notification.permission === "granted") {
      new Notification(title, { body });
      return true;
    }
    return false;
  }

  function startScheduler(getStateFn, onInAppNotify) {
    stopScheduler();
    timerId = setInterval(() => {
      const state = getStateFn();
      if (!state.user || !state.user.notifications_enabled || !state.dashboard) return;
      const now = new Date();
      const hh = String(now.getHours()).padStart(2, "0");
      const mm = String(now.getMinutes()).padStart(2, "0");
      const currentHM = `${hh}:${mm}`;
      const todayKey = now.toISOString().slice(0, 10);

      for (const r of state.dashboard.routines || []) {
        if (r.completed_today) continue;
        const targetTime = r.reminder_time || state.user.default_reminder_time || "20:00";
        const fireKey = `${todayKey}_${r.id}_${targetTime}`;
        if (targetTime === currentHM && !firedKeys.has(fireKey)) {
          firedKeys.add(fireKey);
          const sent = send("HabitQuest Reminder", `Time for: ${r.title} (${r.category})`);
          if (!sent && typeof onInAppNotify === "function") {
            onInAppNotify(`Reminder: ${r.title}`);
          }
        }
      }
    }, 30000);
  }

  function stopScheduler() {
    if (timerId) {
      clearInterval(timerId);
      timerId = null;
    }
  }

  global.HQNotify = {
    getPermission,
    requestPermission,
    send,
    startScheduler,
    stopScheduler,
  };
})(window);
