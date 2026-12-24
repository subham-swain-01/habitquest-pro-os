(function (global) {
  const DB_NAME = "HabitQuestProOS_DB";
  const DB_VERSION = 1;

  function openDB() {
    return new Promise((resolve, reject) => {
      if (!("indexedDB" in global)) {
        return reject(new Error("IndexedDB not supported"));
      }
      const req = indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = (e) => {
        const db = e.target.result;
        if (!db.objectStoreNames.contains("routines")) {
          const store = db.createObjectStore("routines", { keyPath: "id" });
          store.createIndex("category", "category", { unique: false });
        }
        if (!db.objectStoreNames.contains("audit")) {
          db.createObjectStore("audit", { keyPath: "id" });
        }
        if (!db.objectStoreNames.contains("meta")) {
          db.createObjectStore("meta", { keyPath: "key" });
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }

  async function saveDashboardSnapshot(userId, dashboard) {
    try {
      const db = await openDB();
      const tx = db.transaction(["routines", "audit", "meta"], "readwrite");
      const rStore = tx.objectStore("routines");
      const aStore = tx.objectStore("audit");
      const mStore = tx.objectStore("meta");

      rStore.clear();
      for (const r of dashboard.routines || []) {
        rStore.put(r);
      }

      aStore.clear();
      for (const a of dashboard.audit || []) {
        aStore.put(a);
      }

      mStore.put({
        key: `snapshot_${userId}`,
        userId,
        dashboard,
        updatedAt: new Date().toISOString(),
      });

      return await new Promise((resolve, reject) => {
        tx.oncomplete = () => resolve(true);
        tx.onerror = () => reject(tx.error);
      });
    } catch (err) {
      console.warn("IndexedDB save skipped:", err);
      return false;
    }
  }

  async function loadDashboardSnapshot(userId) {
    try {
      const db = await openDB();
      const tx = db.transaction("meta", "readonly");
      const req = tx.objectStore("meta").get(`snapshot_${userId}`);
      return await new Promise((resolve) => {
        req.onsuccess = () => resolve(req.result ? req.result.dashboard : null);
        req.onerror = () => resolve(null);
      });
    } catch {
      return null;
    }
  }

  async function getStats() {
    try {
      const db = await openDB();
      const tx = db.transaction("routines", "readonly");
      const req = tx.objectStore("routines").count();
      const count = await new Promise((resolve) => {
        req.onsuccess = () => resolve(req.result || 0);
        req.onerror = () => resolve(0);
      });
      return { supported: true, routineCount: count };
    } catch {
      return { supported: false, routineCount: 0 };
    }
  }

  async function clearWorkspace() {
    try {
      const db = await openDB();
      const tx = db.transaction(["routines", "audit", "meta"], "readwrite");
      tx.objectStore("routines").clear();
      tx.objectStore("audit").clear();
      tx.objectStore("meta").clear();
    } catch {
      // ignore
    }
  }

  global.HQStorage = {
    saveDashboardSnapshot,
    loadDashboardSnapshot,
    getStats,
    clearWorkspace,
  };
})(window);
