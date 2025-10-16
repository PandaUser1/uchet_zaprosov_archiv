// Путь: backend/app/static/app.js
// Этот файл управляет загрузкой данных, пагинацией, фильтрацией и импортом.

const API_BASE = "";
const PAGE_SIZE = 100; // показывать 100 записей на страницу
let allRequests = []; // все записи, загруженные с сервера
let filteredRequests = []; // результаты после фильтра и поиска
let currentPage = 1;

function qs(id) { return document.getElementById(id); }

async function fetchAllRequests() {
  // получаем все записи — используем большой limit
  const url = `/api/requests?limit=1000000`;
  try {
    const resp = await fetch(url);
    if (!resp.ok) throw new Error(`Ошибка загрузки: ${resp.status}`);
    const data = await resp.json();
    return data;
  } catch (err) {
    console.error("fetchAllRequests:", err);
    return [];
  }
}

function parseDateString(d) {
  if (!d) return null;
  // ожидается формат YYYY-MM-DD или ISO
  const dt = new Date(d);
  if (isNaN(dt.getTime())) return null;
  // normalize to local date (no time)
  return new Date(dt.getFullYear(), dt.getMonth(), dt.getDate());
}

function formatDate(d) {
  if (!d) return "";
  const dt = parseDateString(d);
  if (!dt) return "";
  const dd = String(dt.getDate()).padStart(2, "0");
  const mm = String(dt.getMonth() + 1).padStart(2, "0");
  const yyyy = dt.getFullYear();
  return `${dd}.${mm}.${yyyy}`;
}

function computeStatus(execDateStr) {
  const today = new Date();
  const todayNorm = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  if (!execDateStr) return { priority: 4, label: "Без срока", cls: "status-none" };
  const exec = parseDateString(execDateStr);
  if (!exec) return { priority: 4, label: "Без срока", cls: "status-none" };
  if (exec < todayNorm) return { priority: 1, label: "Просрочено", cls: "status-overdue" };
  if (exec.getTime() === todayNorm.getTime()) return { priority: 2, label: "Сегодня", cls: "status-today" };
  return { priority: 3, label: "В срок", cls: "status-ok" };
}

function sortByDeadlinePriority(arr) {
  // stable sort: priority ascending (1 = highest)
  arr.sort((a, b) => {
    const sa = computeStatus(a.exec_date);
    const sb = computeStatus(b.exec_date);
    if (sa.priority !== sb.priority) return sa.priority - sb.priority;
    // внутри одной приоритетной группы — по дате исполнения (ближе к старой дате выше)
    const da = parseDateString(a.exec_date) || new Date(8640000000000000);
    const db = parseDateString(b.exec_date) || new Date(8640000000000000);
    if (da.getTime() !== db.getTime()) return da - db;
    // fallback: по дате запроса (свежие выше)
    const ra = parseDateString(a.request_date) || new Date(0);
    const rb = parseDateString(b.request_date) || new Date(0);
    return rb - ra;
  });
}

function renderTablePage(pageNumber = 1) {
  const tbody = document.querySelector("#requests-table tbody");
  tbody.innerHTML = "";
  const start = (pageNumber - 1) * PAGE_SIZE;
  const pageItems = filteredRequests.slice(start, start + PAGE_SIZE);

  for (let i = 0; i < pageItems.length; i++) {
    const r = pageItems[i];
    const idx = start + i + 1;
    const tr = document.createElement("tr");

    // status
    const status = computeStatus(r.exec_date);

    tr.innerHTML = `
      <td>${idx}</td>
      <td>${formatDate(r.request_date)}</td>
      <td>${escapeHtml(r.fio || "")}</td>
      <td>${escapeHtml(r.short_title || "")}</td>
      <td>${escapeHtml(r.executor || "")}</td>
      <td>${r.ref_count ?? 0}</td>
      <td>${r.case_count ?? 0}</td>
      <td>${formatDate(r.exec_date)}</td>
      <td><span class="status-pill ${status.cls}">${status.label}</span></td>
      <td>${escapeHtml(r.category || "")}</td>
      <td>
        <button class="btn-action" data-id="${r.id}" data-action="view">Просмотр</button>
        <button class="btn-action" data-id="${r.id}" data-action="edit">Изменить</button>
      </td>
    `;
    tbody.appendChild(tr);
  }

  // обновляем навигацию
  const totalPages = Math.max(1, Math.ceil(filteredRequests.length / PAGE_SIZE));
  qs("page-info").textContent = `Страница ${currentPage} из ${totalPages} — Всего записей: ${filteredRequests.length}`;
  qs("btn-prev").disabled = currentPage <= 1;
  qs("btn-next").disabled = currentPage >= totalPages;
}

function escapeHtml(text) {
  if (!text) return "";
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function applyFiltersAndSort() {
  const q = qs("filter-q").value.trim().toLowerCase();
  const cat = qs("filter-category").value.trim();
  filteredRequests = allRequests.filter(r => {
    // category filter
    if (cat && String(r.category || "").trim() !== cat) return false;
    if (!q) return true;
    // search fields: fio, short_title, incoming_number
    const fio = (r.fio || "").toString().toLowerCase();
    const st = (r.short_title || "").toString().toLowerCase();
    const inc = (r.incoming_number || "").toString().toLowerCase();
    return fio.includes(q) || st.includes(q) || inc.includes(q);
  });

  // sort by deadline priority
  sortByDeadlinePriority(filteredRequests);
  // reset to page 1 when filters change
  currentPage = 1;
  renderTablePage(currentPage);
}

async function loadAndRender() {
  qs("import-result").textContent = "Загрузка...";
  allRequests = await fetchAllRequests();
  qs("import-result").textContent = "";
  applyFiltersAndSort();
}

async function doImportExcel() {
  qs("btn-import").disabled = true;
  qs("import-result").textContent = "Импортирую...";
  try {
    const resp = await fetch("/api/import_excel", { method: "POST" });
    const data = await resp.json();
    if (!resp.ok) {
      qs("import-result").textContent = `Импорт: ошибка ${resp.status}`;
    } else {
      // если ответ содержит total_imported и т.п.
      if (data.total_imported !== undefined) {
        qs("import-result").textContent = `Импорт: добавлено ${data.total_imported}, пропущено ${data.total_skipped}, ошибок ${data.total_errors}`;
      } else {
        // fallback: показать содержимое
        qs("import-result").textContent = JSON.stringify(data);
      }
      // после импорта обновляем таблицу (данные записаны в БД)
      await loadAndRender();
    }
  } catch (err) {
    console.error("doImportExcel:", err);
    qs("import-result").textContent = "Ошибка импорта (см. консоль)";
  } finally {
    qs("btn-import").disabled = false;
  }
}

function setupHandlers() {
  qs("btn-refresh").addEventListener("click", () => loadAndRender());
  qs("btn-filter").addEventListener("click", () => applyFiltersAndSort());
  qs("filter-q").addEventListener("keydown", (e) => { if (e.key === "Enter") applyFiltersAndSort(); });

  qs("btn-prev").addEventListener("click", () => {
    if (currentPage > 1) {
      currentPage--;
      renderTablePage(currentPage);
    }
  });

  qs("btn-next").addEventListener("click", () => {
    const totalPages = Math.max(1, Math.ceil(filteredRequests.length / PAGE_SIZE));
    if (currentPage < totalPages) {
      currentPage++;
      renderTablePage(currentPage);
    }
  });

  qs("btn-import").addEventListener("click", async () => {
    // при нажатии на импорт вызываем endpoint и обновляем таблицу
    await doImportExcel();
  });

  // кнопка добавить — переадресует на форму добавления
  qs("btn-add").addEventListener("click", () => {
    window.location.href = "/requests/add";
  });

  // делегирование для действий в таблице (просмотр/редактирование)
  document.querySelector("#requests-table tbody").addEventListener("click", (e) => {
    const btn = e.target.closest(".btn-action");
    if (!btn) return;
    const id = btn.getAttribute("data-id");
    const action = btn.getAttribute("data-action");
    if (action === "view") {
      window.location.href = `/requests/${id}`; // предполагаем маршрут (надо дополнить backend)
    } else if (action === "edit") {
      window.location.href = `/requests/${id}/edit`; // предполагаемый маршрут
    }
  });
}

// Инициализация после загрузки страницы
document.addEventListener("DOMContentLoaded", () => {
  // Подключаем элементы, если их нет — тихо выходим
  if (!qs("requests-table")) return;
  setupHandlers();
  loadAndRender();
});
