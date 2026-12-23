/* Logika SPA AirportFlow Web UI */
(function () {
  let currentUser = null;
  let currentTab = "dashboard";

  const PRIORITY_LABELS = { 1: "NISKI", 2: "SREDNI", 3: "WYSOKI", 4: "KRYTYCZNY" };

  function esc(v) {
    return String(v ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));
  }

  function fmtDt(v) {
    if (!v) return "—";
    return String(v).replace("T", " ").slice(0, 16);
  }

  function toLocalInput(dt) {
    const pad = (n) => String(n).padStart(2, "0");
    return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}T${pad(dt.getHours())}:${pad(dt.getMinutes())}`;
  }

  function toLocalInputFromIso(v) {
    if (!v) return "";
    return String(v).replace(" ", "T").slice(0, 16);
  }

  function badgeClass(status) {
    const s = String(status || "").toUpperCase();
    if (["AKTYWNY", "AKTYWNA", "AKTYWNE", "WOLNE", "DOSTEPNY", "ZAKONCZONE", "ZAKONCZONY", "WYLADOWAL", "POTWIERDZONA", "INFO", "HEALTHY", "OK", "NISKI"].includes(s)) return "badge-ok";
    if (["BOARDING", "ODPRAWA", "W_LOCIE", "W_TRAKCIE", "PRZYPISANE", "PLANOWANY", "ZAPLANOWANY", "ZAPLANOWANA", "W_UZYCIU", "NOWE", "ODLOT", "PRZYLOT", "TRANZYT"].includes(s)) return "badge-info";
    if (["OPOZNIONY", "KONSERWACJA", "SERWIS", "WARNING", "WYSOKI", "SREDNI", "OCZEKUJACA", "WSTRZYMANE", "ZAMKNIETY"].includes(s)) return "badge-warn";
    if (["ODWOLANY", "AWARIA", "WYLACZONY", "WYLACZONA", "WYLACZONE", "ERROR", "KRYTYCZNY", "ANULOWANA", "ANULOWANE", "ANULOWANY", "NIECZYNNY"].includes(s)) return "badge-danger";
    return "badge-neutral";
  }

  function badge(status) {
    return `<span class="badge ${badgeClass(status)}">${esc(status)}</span>`;
  }

  function priorityLabel(p, label) {
    if (label) return label;
    return PRIORITY_LABELS[Number(p)] || String(p ?? "SREDNI");
  }

  function toast(message, type = "info") {
    const wrap = document.getElementById("toast-container");
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.textContent = message;
    wrap.appendChild(el);
    setTimeout(() => el.remove(), 5000);
  }

  function openDialog(title, html) {
    document.getElementById("dialog-title").textContent = title;
    document.getElementById("dialog-body").innerHTML = html;
    document.getElementById("app-dialog").showModal();
  }

  function hasRole(...roles) {
    return currentUser && roles.includes(currentUser.nazwa_roli);
  }

  function updateSidebar() {
    document.getElementById("sidebar-user-name").textContent = `${currentUser.imie} ${currentUser.nazwisko}`;
    document.getElementById("sidebar-user-email").textContent = currentUser.email;
    document.getElementById("sidebar-user-role").textContent = currentUser.nazwa_roli;
    document.getElementById("api-docs-link").href = `${API.baseUrl}/docs`;

    document.querySelectorAll(".nav-item").forEach((btn) => {
      const req = btn.getAttribute("data-roles");
      if (req) {
        const ok = req.split(",").includes(currentUser.nazwa_roli);
        btn.classList.toggle("hidden", !ok);
      }
    });
  }

  function setHeader(title, subtitle) {
    document.getElementById("page-title").textContent = title;
    document.getElementById("page-subtitle").textContent = subtitle;
  }

  function showApp() {
    document.getElementById("login-view").classList.add("hidden");
    document.getElementById("app-view").classList.remove("hidden");
    updateSidebar();
    const defaultTab = currentUser.nazwa_roli === "WORKER" ? "tasks" : "dashboard";
    switchTab(defaultTab);
  }

  function showLogin() {
    document.getElementById("app-view").classList.add("hidden");
    document.getElementById("login-view").classList.remove("hidden");
  }

  async function switchTab(tab) {
    currentTab = tab;
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
    const container = document.getElementById("tab-content");
    container.innerHTML = `<div class="panel">Ladowanie danych...</div>`;
    try {
      if (tab === "dashboard") await renderDashboard(container);
      else if (tab === "flights") await renderFlights(container);
      else if (tab === "infra") await renderInfra(container);
      else if (tab === "allocations") await renderAllocations(container);
      else if (tab === "tasks") await renderTasks(container);
      else if (tab === "personnel") await renderPersonnel(container);
      else if (tab === "resources") await renderResources(container);
      else if (tab === "audit") await renderAudit(container);
      else if (tab === "admin") await renderAdmin(container);
    } catch (err) {
      container.innerHTML = `<div class="panel" style="border-color:#ef4444;color:#fca5a5;">Blad: ${esc(err.message)}</div>`;
      toast(err.message, "error");
    }
  }

  /* ================= DASHBOARD ================= */
  async function renderDashboard(el) {
    setHeader("Dashboard operacyjny i KPI", "Dane operacyjne MVP agregowane na zywo ze wszystkich mikroserwisow");
    if (currentUser.nazwa_roli === "WORKER") {
      el.innerHTML = `<div class="panel">Jako pracownik operacyjny przejdz do zakladki <strong>Zadania operacyjne</strong> lub <strong>Personel i zmiany</strong>.</div>`;
      return;
    }
    const [d, cluster] = await Promise.all([
      API.request("/api/v1/reports/dashboard"),
      API.request("/api/v1/health/cluster"),
    ]);

    const servicesHtml = Object.entries(cluster.services || {}).map(([name, info]) => {
      const ok = info.status === "healthy";
      return `<div class="health-chip"><span>${esc(name)}</span><span><span class="dot ${ok ? "" : "bad"}"></span> ${ok ? "OK" : "OFF"}</span></div>`;
    }).join("");

    const airlineRows = (d.statystyki_linii || []).map((a) => `
      <tr>
        <td><strong>${esc(a.linia_kod)}</strong> · ${esc(a.linia_nazwa)}</td>
        <td>${a.liczba_lotow}</td>
        <td>${a.udzial_procent}%</td>
        <td>${a.srednie_opoznienie_min} min</td>
        <td>${a.punktualnosc_otp_proc}%</td>
      </tr>
    `).join("");

    const priorityEntries = Object.entries(d.zadania_wg_priorytetu || {}).map(([key, value]) => {
      const lbl = PRIORITY_LABELS[Number(key)] || String(key);
      const color = lbl === "KRYTYCZNY" ? "#ef4444" : lbl === "WYSOKI" ? "#f59e0b" : lbl === "SREDNI" ? "#38bdf8" : "#22c55e";
      return { label: lbl, value, color };
    });

    el.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">Loty lacznie / aktywne</div>
          <div class="kpi-value">${d.loty_lacznie} <span style="font-size:16px;color:#38bdf8">/ ${d.loty_aktywne}</span></div>
          <div class="kpi-sub">Opoznione: ${d.loty_opoznione}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Punktualnosc (OTP)</div>
          <div class="kpi-value" style="color:${d.punktualnosc_otp_proc >= 80 ? "#86efac" : "#fcd34d"}">${d.punktualnosc_otp_proc}%</div>
          <div class="kpi-sub">Aktywne przydzialy infra: ${d.przydzialy_aktywne}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Zadania operacyjne</div>
          <div class="kpi-value">${d.zadania_lacznie}</div>
          <div class="kpi-sub">Zmiany aktywne: ${d.zmiany_aktywne} · Przypisania: ${d.przypisania_lacznie}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Pasy / Bramki / Stanowiska</div>
          <div class="kpi-value">${d.pasy_aktywne}/${d.pasy_lacznie} <span style="font-size:15px;color:#38bdf8">pasy</span></div>
          <div class="kpi-sub">Bramki: ${d.bramki_dostepne}/${d.bramki_lacznie} · Stanowiska: ${d.stanowiska_wolne}/${d.stanowiska_lacznie}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Sprzet naziemny (GSE)</div>
          <div class="kpi-value">${d.zasoby_dostepne}/${d.zasoby_lacznie}</div>
          <div class="kpi-sub">Aktywne rezerwacje: ${d.rezerwacje_aktywne}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Audyt i czas agregacji</div>
          <div class="kpi-value">${d.zdarzenia_audytowe_lacznie}</div>
          <div class="kpi-sub">Ostrzezenia/bledy: ${d.ostrzezenia_i_bledy} · ${d.czas_agregacji_ms} ms</div>
        </div>
      </div>

      <div class="grid-2">
        <div class="panel">
          <div class="panel-header"><h3>Loty wedlug statusu</h3></div>
          <div id="chart-flights"></div>
        </div>
        <div class="panel">
          <div class="panel-header"><h3>Zadania wedlug priorytetu</h3></div>
          <div id="chart-task-priorities"></div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header"><h3>Statystyki linii lotniczych</h3></div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Linia lotnicza</th><th>Liczba lotow</th><th>Udzial (%)</th><th>Sr. opoznienie</th><th>Punktualnosc (OTP)</th></tr></thead>
            <tbody>${airlineRows || `<tr><td colspan="5" style="color:#93a4bf">Brak danych statystycznych.</td></tr>`}</tbody>
          </table>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <h3>Status klastra mikroserwisow (${badge(cluster.cluster_status)})</h3>
        </div>
        <div class="health-grid">${servicesHtml}</div>
      </div>
    `;

    Charts.renderBarChart(
      "chart-flights",
      Object.entries(d.loty_wg_statusu || {}).map(([label, value]) => ({
        label,
        value,
        color: label === "OPOZNIONY" ? "#f59e0b" : label === "ODWOLANY" ? "#ef4444" : "#38bdf8",
      }))
    );
    Charts.renderBarChart("chart-task-priorities", priorityEntries);
  }

  /* ================= FLIGHTS ================= */
  async function renderFlights(el) {
    setHeader("Loty i flota", "Rejestr lotow, linii lotniczych, samolotow oraz historia zmian statusow (FR-05..FR-07)");
    const [flights, airlines, aircraft, airports] = await Promise.all([
      API.request("/api/v1/flights"),
      API.request("/api/v1/airlines"),
      API.request("/api/v1/aircraft"),
      API.request("/api/v1/airports"),
    ]);

    const canWrite = hasRole("ADMIN", "MANAGER", "OPERATOR");
    const airportMap = Object.fromEntries(airports.map((a) => [a.id_lotniska, a.kod_iata]));
    const airlineMap = Object.fromEntries(airlines.map((a) => [a.id_linii, `${a.kod_iata} — ${a.nazwa}`]));

    const rows = flights.map((f) => {
      const route = `${airportMap[f.id_lotniska_wylotu] || "#" + f.id_lotniska_wylotu} → ${airportMap[f.id_lotniska_przylotu] || "#" + f.id_lotniska_przylotu}`;
      return `
      <tr>
        <td><strong>${esc(f.numer_lotu)}</strong><div style="font-size:11px;color:#93a4bf">ID ${f.id_lotu} · ${esc(f.kierunek_operacji)} · ${esc(route)}</div></td>
        <td>${esc(f.linia_nazwa)} (${esc(f.linia_kod)})</td>
        <td>${esc(f.samolot_reg)}<div style="font-size:11px;color:#93a4bf">${esc(f.samolot_model)} (kat. ${esc(f.samolot_kategoria_icao)}, ${f.liczba_miejsc} m.)</div></td>
        <td>
          <div>Plan: ${fmtDt(f.planowany_wylot)} → ${fmtDt(f.planowany_przylot)}</div>
          <div style="font-size:11px;color:#93a4bf">Rzecz.: ${fmtDt(f.rzeczywisty_wylot)} → ${fmtDt(f.rzeczywisty_przylot)}</div>
        </td>
        <td>${badge(f.status)}</td>
        <td>${f.minuty_opoznienia > 0 ? `<span style="color:#fcd34d">+${f.minuty_opoznienia} min ${esc(f.kod_opoznienia || "")}</span>` : `0 min ${esc(f.kod_opoznienia || "")}`}</td>
        <td>
          <div class="actions-row">
            <button class="btn btn-secondary btn-sm" data-hist="${f.id_lotu}" data-num="${esc(f.numer_lotu)}">Historia</button>
            ${canWrite ? `<button class="btn btn-secondary btn-sm" data-fedit="${f.id_lotu}">Edytuj</button>` : ""}
            ${canWrite ? `<button class="btn btn-primary btn-sm" data-fstatus="${f.id_lotu}" data-num="${esc(f.numer_lotu)}" data-cur="${esc(f.status)}">Status</button>` : ""}
          </div>
        </td>
      </tr>`;
    }).join("");

    const airlineRows = airlines.map((a) => `
      <tr>
        <td>${a.id_linii}</td>
        <td><strong>${esc(a.kod_iata)}</strong></td>
        <td>${esc(a.nazwa)}</td>
        <td>${esc(a.kraj)}</td>
      </tr>
    `).join("");

    const aircraftRows = aircraft.map((ac) => `
      <tr>
        <td>${ac.id_samolotu}</td>
        <td><strong>${esc(ac.nr_rejestracyjny)}</strong></td>
        <td>${esc(airlineMap[ac.id_linii] || "Linia #" + ac.id_linii)}</td>
        <td>${esc(ac.model)}</td>
        <td>${esc(ac.kategoria_icao)}</td>
        <td>${ac.liczba_miejsc}</td>
        <td>${badge(ac.status)}</td>
      </tr>
    `).join("");

    el.innerHTML = `
      <div class="panel">
        <div class="panel-header">
          <h3>Harmonogram lotow (${flights.length})</h3>
          <div class="actions-row">
            ${canWrite ? `<button id="btn-export-csv" class="btn btn-secondary btn-sm">Eksport CSV</button>` : ""}
            ${canWrite ? `<button id="btn-new-flight" class="btn btn-primary btn-sm">+ Nowy lot</button>` : ""}
          </div>
        </div>
        <div class="field" style="max-width:340px;">
          <input id="flight-search" placeholder="Szukaj po numerze lotu, linii, trasie lub rejestracji..." />
        </div>
        <div class="table-wrap">
          <table id="flights-table">
            <thead><tr><th>Lot / Trasa</th><th>Linia</th><th>Samolot</th><th>Czasy (plan / rzecz.)</th><th>Status</th><th>Opoznienie</th><th>Akcje</th></tr></thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
      </div>

      <div class="grid-2">
        <div class="panel">
          <div class="panel-header">
            <h3>Linie lotnicze (${airlines.length})</h3>
            ${canWrite ? `<button id="btn-new-airline" class="btn btn-primary btn-sm">+ Nowa linia</button>` : ""}
          </div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>ID</th><th>IATA</th><th>Nazwa</th><th>Kraj</th></tr></thead>
              <tbody>${airlineRows}</tbody>
            </table>
          </div>
        </div>

        <div class="panel">
          <div class="panel-header">
            <h3>Samoloty (${aircraft.length})</h3>
            ${canWrite ? `<button id="btn-new-aircraft" class="btn btn-primary btn-sm">+ Nowy samolot</button>` : ""}
          </div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>ID</th><th>Rejestracja</th><th>Linia</th><th>Model</th><th>ICAO</th><th>Miejsca</th><th>Status</th></tr></thead>
              <tbody>${aircraftRows}</tbody>
            </table>
          </div>
        </div>
      </div>
    `;

    el.querySelector("#flight-search").addEventListener("input", (e) => {
      const q = e.target.value.toLowerCase();
      el.querySelectorAll("#flights-table tbody tr").forEach((tr) => {
        tr.style.display = tr.textContent.toLowerCase().includes(q) ? "" : "none";
      });
    });

    const expBtn = el.querySelector("#btn-export-csv");
    if (expBtn) {
      expBtn.addEventListener("click", async () => {
        const resp = await API.request("/api/v1/reports/flights/export.csv", { rawResponse: true });
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "airportflow_raport_lotow.csv";
        a.click();
        URL.revokeObjectURL(url);
      });
    }

    el.querySelectorAll("[data-hist]").forEach((b) => {
      b.addEventListener("click", async () => {
        const hist = await API.request(`/api/v1/flights/${b.dataset.hist}/history`);
        const body = hist.map((h) => `
          <tr>
            <td>${fmtDt(h.czas_zdarzenia)}</td>
            <td>${esc(h.typ_zdarzenia)}</td>
            <td>${esc(h.stara_wartosc || "—")} → <strong>${esc(h.nowa_wartosc || "—")}</strong></td>
            <td>${esc(h.powod || "")}</td>
          </tr>
        `).join("");
        openDialog(
          `Historia zdarzen lotu ${b.dataset.num}`,
          `<div class="table-wrap"><table><thead><tr><th>Czas zdarzenia</th><th>Typ</th><th>Zmiana</th><th>Powod</th></tr></thead><tbody>${body || `<tr><td colspan="4" style="color:#93a4bf">Brak zdarzen.</td></tr>`}</tbody></table></div>`
        );
      });
    });

    el.querySelectorAll("[data-fedit]").forEach((b) => {
      b.addEventListener("click", () => {
        const f = flights.find((item) => String(item.id_lotu) === b.dataset.fedit);
        if (!f) return;
        openDialog(
          `Edycja lotu ${f.numer_lotu}`,
          `<form id="fedit-form">
            <div class="form-grid">
              <div class="field"><label>Numer lotu</label><input name="numer_lotu" required value="${esc(f.numer_lotu)}" /></div>
              <div class="field"><label>Linia lotnicza</label><select name="id_linii">${airlines.map((a) => `<option value="${a.id_linii}" ${a.id_linii === f.id_linii ? "selected" : ""}>${esc(a.kod_iata)} - ${esc(a.nazwa)}</option>`).join("")}</select></div>
              <div class="field"><label>Samolot</label><select name="id_samolotu">${aircraft.map((a) => `<option value="${a.id_samolotu}" ${a.id_samolotu === f.id_samolotu ? "selected" : ""}>${esc(a.nr_rejestracyjny)} (${esc(a.model)})</option>`).join("")}</select></div>
              <div class="field"><label>Lotnisko wylotu</label><select name="id_lotniska_wylotu">${airports.map((a) => `<option value="${a.id_lotniska}" ${a.id_lotniska === f.id_lotniska_wylotu ? "selected" : ""}>${esc(a.kod_iata)} - ${esc(a.nazwa)}</option>`).join("")}</select></div>
              <div class="field"><label>Lotnisko przylotu</label><select name="id_lotniska_przylotu">${airports.map((a) => `<option value="${a.id_lotniska}" ${a.id_lotniska === f.id_lotniska_przylotu ? "selected" : ""}>${esc(a.kod_iata)} - ${esc(a.nazwa)}</option>`).join("")}</select></div>
              <div class="field"><label>Planowany wylot</label><input name="planowany_wylot" type="datetime-local" required value="${toLocalInputFromIso(f.planowany_wylot)}" /></div>
              <div class="field"><label>Planowany przylot</label><input name="planowany_przylot" type="datetime-local" required value="${toLocalInputFromIso(f.planowany_przylot)}" /></div>
            </div>
            <button class="btn btn-primary" type="submit">Zapisz zmiany</button>
          </form>`
        );
        document.getElementById("fedit-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await API.request(`/api/v1/flights/${f.id_lotu}`, {
              method: "PATCH",
              body: {
                numer_lotu: fd.get("numer_lotu"),
                id_linii: Number(fd.get("id_linii")),
                id_samolotu: Number(fd.get("id_samolotu")),
                id_lotniska_wylotu: Number(fd.get("id_lotniska_wylotu")),
                id_lotniska_przylotu: Number(fd.get("id_lotniska_przylotu")),
                planowany_wylot: fd.get("planowany_wylot"),
                planowany_przylot: fd.get("planowany_przylot"),
              },
            });
            document.getElementById("app-dialog").close();
            toast(`Zaktualizowano lot ${f.numer_lotu}.`, "success");
            await renderFlights(el);
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
    });

    el.querySelectorAll("[data-fstatus]").forEach((b) => {
      b.addEventListener("click", () => {
        const f = flights.find((item) => String(item.id_lotu) === b.dataset.fstatus) || {};
        openDialog(
          `Zmiana statusu lotu ${b.dataset.num}`,
          `<form id="fstatus-form">
            <div class="field"><label>Nowy status</label>
              <select name="status">
                ${["ZAPLANOWANY","ODPRAWA","BOARDING","OPOZNIONY","W_LOCIE","WYLADOWAL","ZAKONCZONY","ODWOLANY"].map((s) => `<option ${s === b.dataset.cur ? "selected" : ""}>${s}</option>`).join("")}
              </select>
            </div>
            <div class="form-grid">
              <div class="field"><label>Rzeczywisty wylot</label><input name="rzeczywisty_wylot" type="datetime-local" value="${toLocalInputFromIso(f.rzeczywisty_wylot)}" /></div>
              <div class="field"><label>Rzeczywisty przylot</label><input name="rzeczywisty_przylot" type="datetime-local" value="${toLocalInputFromIso(f.rzeczywisty_przylot)}" /></div>
              <div class="field"><label>Kod opozn. (np. WX, TECH, ATC)</label><input name="kod_opoznienia" value="${esc(f.kod_opoznienia || "")}" /></div>
            </div>
            <div class="field"><label>Powod zmiany</label><input name="powod" value="Aktualizacja operacyjna" /></div>
            <button class="btn btn-primary" type="submit">Zapisz zmiane</button>
          </form>`
        );
        document.getElementById("fstatus-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await API.request(`/api/v1/flights/${b.dataset.fstatus}/status`, {
              method: "POST",
              body: {
                status: fd.get("status"),
                kod_opoznienia: fd.get("kod_opoznienia") || null,
                rzeczywisty_wylot: fd.get("rzeczywisty_wylot") || null,
                rzeczywisty_przylot: fd.get("rzeczywisty_przylot") || null,
                powod: fd.get("powod"),
              },
            });
            document.getElementById("app-dialog").close();
            toast("Zaktualizowano status lotu i zapisano zdarzenie w historii.", "success");
            await renderFlights(el);
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
    });

    const newBtn = el.querySelector("#btn-new-flight");
    if (newBtn) {
      newBtn.addEventListener("click", () => {
        const now = new Date();
        const dep = new Date(now.getTime() + 2 * 3600000);
        const arr = new Date(now.getTime() + 4 * 3600000);
        const defaultArr = airports.length > 1 ? airports[1].id_lotniska : (airports[0] ? airports[0].id_lotniska : 1);
        openDialog(
          "Dodaj nowy lot",
          `<form id="new-flight-form">
            <div class="form-grid">
              <div class="field"><label>Numer lotu</label><input name="numer_lotu" required placeholder="np. LO555" /></div>
              <div class="field"><label>Linia lotnicza</label><select name="id_linii">${airlines.map((a) => `<option value="${a.id_linii}">${esc(a.kod_iata)} - ${esc(a.nazwa)}</option>`).join("")}</select></div>
              <div class="field"><label>Samolot</label><select name="id_samolotu">${aircraft.map((a) => `<option value="${a.id_samolotu}">${esc(a.nr_rejestracyjny)} (${esc(a.model)}, kat. ${esc(a.kategoria_icao)})</option>`).join("")}</select></div>
              <div class="field"><label>Lotnisko wylotu</label><select name="id_lotniska_wylotu">${airports.map((a) => `<option value="${a.id_lotniska}">${esc(a.kod_iata)} - ${esc(a.nazwa)}</option>`).join("")}</select></div>
              <div class="field"><label>Lotnisko przylotu</label><select name="id_lotniska_przylotu">${airports.map((a) => `<option value="${a.id_lotniska}" ${a.id_lotniska === defaultArr ? "selected" : ""}>${esc(a.kod_iata)} - ${esc(a.nazwa)}</option>`).join("")}</select></div>
              <div class="field"><label>Planowany wylot</label><input name="planowany_wylot" type="datetime-local" required value="${toLocalInput(dep)}" /></div>
              <div class="field"><label>Planowany przylot</label><input name="planowany_przylot" type="datetime-local" required value="${toLocalInput(arr)}" /></div>
            </div>
            <button class="btn btn-primary" type="submit">Utworz lot</button>
          </form>`
        );
        document.getElementById("new-flight-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await API.request("/api/v1/flights", {
              method: "POST",
              body: {
                numer_lotu: fd.get("numer_lotu"),
                id_linii: Number(fd.get("id_linii")),
                id_samolotu: Number(fd.get("id_samolotu")),
                id_lotniska_wylotu: Number(fd.get("id_lotniska_wylotu")),
                id_lotniska_przylotu: Number(fd.get("id_lotniska_przylotu")),
                planowany_wylot: fd.get("planowany_wylot"),
                planowany_przylot: fd.get("planowany_przylot"),
              },
            });
            document.getElementById("app-dialog").close();
            toast("Utworzono nowy lot.", "success");
            await renderFlights(el);
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
    }

    const newAirlineBtn = el.querySelector("#btn-new-airline");
    if (newAirlineBtn) {
      newAirlineBtn.addEventListener("click", () => {
        openDialog(
          "Dodaj nowa linie lotnicza",
          `<form id="new-airline-form">
            <div class="form-grid">
              <div class="field"><label>Kod IATA (2-3 znaki)</label><input name="kod_iata" required maxlength="3" placeholder="np. LO" /></div>
              <div class="field"><label>Nazwa</label><input name="nazwa" required placeholder="np. LOT Polish Airlines" /></div>
              <div class="field"><label>Kraj</label><input name="kraj" required placeholder="np. Polska" /></div>
            </div>
            <button class="btn btn-primary" type="submit">Utworz linie</button>
          </form>`
        );
        document.getElementById("new-airline-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await API.request("/api/v1/airlines", {
              method: "POST",
              body: {
                kod_iata: String(fd.get("kod_iata")).toUpperCase(),
                nazwa: fd.get("nazwa"),
                kraj: fd.get("kraj"),
              },
            });
            document.getElementById("app-dialog").close();
            toast("Dodano linie lotnicza.", "success");
            await renderFlights(el);
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
    }

    const newAircraftBtn = el.querySelector("#btn-new-aircraft");
    if (newAircraftBtn) {
      newAircraftBtn.addEventListener("click", () => {
        openDialog(
          "Dodaj nowy samolot",
          `<form id="new-aircraft-form">
            <div class="form-grid">
              <div class="field"><label>Linia lotnicza</label><select name="id_linii">${airlines.map((a) => `<option value="${a.id_linii}">${esc(a.kod_iata)} - ${esc(a.nazwa)}</option>`).join("")}</select></div>
              <div class="field"><label>Nr rejestracyjny</label><input name="nr_rejestracyjny" required placeholder="np. SP-LVA" /></div>
              <div class="field"><label>Model</label><input name="model" required placeholder="np. Boeing 737 MAX 8" /></div>
              <div class="field"><label>Kategoria ICAO</label><select name="kategoria_icao">${["A","B","C","D","E","F"].map((c) => `<option ${c === "C" ? "selected" : ""}>${c}</option>`).join("")}</select></div>
              <div class="field"><label>Liczba miejsc</label><input name="liczba_miejsc" type="number" min="1" required value="180" /></div>
              <div class="field"><label>Status</label><select name="status"><option selected>AKTYWNY</option><option>SERWIS</option><option>WYLACZONY</option></select></div>
            </div>
            <button class="btn btn-primary" type="submit">Utworz samolot</button>
          </form>`
        );
        document.getElementById("new-aircraft-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await API.request("/api/v1/aircraft", {
              method: "POST",
              body: {
                id_linii: Number(fd.get("id_linii")),
                nr_rejestracyjny: String(fd.get("nr_rejestracyjny")).toUpperCase(),
                model: fd.get("model"),
                kategoria_icao: fd.get("kategoria_icao"),
                liczba_miejsc: Number(fd.get("liczba_miejsc")),
                status: fd.get("status"),
              },
            });
            document.getElementById("app-dialog").close();
            toast("Dodano samolot.", "success");
            await renderFlights(el);
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
    }
  }

  /* ================= INFRASTRUCTURE ================= */
  async function renderInfra(el) {
    setHeader("Infrastruktura lotniska", "Lotniska, pasy startowe, stanowiska postojowe oraz bramki (FR-08)");
    const [airports, runways, stands, gates] = await Promise.all([
      API.request("/api/v1/airports"),
      API.request("/api/v1/runways"),
      API.request("/api/v1/stands"),
      API.request("/api/v1/gates"),
    ]);
    const canAirport = hasRole("ADMIN", "MANAGER");
    const canStatus = hasRole("ADMIN", "MANAGER", "OPERATOR");
    const standMap = Object.fromEntries(stands.map((s) => [s.id_stanowiska, s.numer_stanowiska]));

    el.innerHTML = `
      <div class="panel">
        <div class="panel-header">
          <h3>Lotniska (${airports.length})</h3>
          ${canAirport ? `<button id="btn-new-airport" class="btn btn-primary btn-sm">+ Nowe lotnisko</button>` : ""}
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>ID</th><th>IATA</th><th>ICAO</th><th>Nazwa</th><th>Miasto / Kraj</th><th>Strefa czasowa</th><th>Status</th></tr></thead>
            <tbody>${airports.map((a) => `
              <tr>
                <td>${a.id_lotniska}</td>
                <td><strong>${esc(a.kod_iata)}</strong></td>
                <td>${esc(a.kod_icao)}</td>
                <td>${esc(a.nazwa)}</td>
                <td>${esc(a.miasto)}, ${esc(a.kraj)}</td>
                <td>${esc(a.strefa_czasowa)}</td>
                <td>${badge(a.status)}</td>
              </tr>`).join("")}
            </tbody>
          </table>
        </div>
      </div>

      <div class="grid-2">
        <div class="panel">
          <div class="panel-header"><h3>Pasy startowe (${runways.length})</h3></div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Oznaczenie</th><th>Dlugosc (m)</th><th>Status</th>${canStatus ? "<th>Akcje</th>" : ""}</tr></thead>
              <tbody>${runways.map((r) => `
                <tr>
                  <td><strong>${esc(r.oznaczenie)}</strong></td>
                  <td>${r.dlugosc_m} m</td>
                  <td>${badge(r.status)}</td>
                  ${canStatus ? `<td><button class="btn btn-secondary btn-sm" data-infra-kind="runways" data-infra-id="${r.id_pasa}" data-infra-label="Pas ${esc(r.oznaczenie)}" data-infra-cur="${esc(r.status)}">Status</button></td>` : ""}
                </tr>`).join("")}
              </tbody>
            </table>
          </div>
        </div>

        <div class="panel">
          <div class="panel-header"><h3>Bramki (${gates.length})</h3></div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Terminal / Nr bramki</th><th>Stanowisko</th><th>Status</th>${canStatus ? "<th>Akcje</th>" : ""}</tr></thead>
              <tbody>${gates.map((g) => `
                <tr>
                  <td><strong>${esc(g.terminal)} · ${esc(g.numer_bramki)}</strong></td>
                  <td>${g.id_stanowiska ? esc(standMap[g.id_stanowiska] || "S" + g.id_stanowiska) : "Bus/Remote"}</td>
                  <td>${badge(g.status)}</td>
                  ${canStatus ? `<td><button class="btn btn-secondary btn-sm" data-infra-kind="gates" data-infra-id="${g.id_bramki}" data-infra-label="Bramka ${esc(g.numer_bramki)}" data-infra-cur="${esc(g.status)}">Status</button></td>` : ""}
                </tr>`).join("")}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header"><h3>Stanowiska postojowe (${stands.length})</h3></div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>ID</th><th>Numer stanowiska</th><th>Max kat. ICAO</th><th>Rekaw</th><th>Status</th>${canStatus ? "<th>Akcje</th>" : ""}</tr></thead>
            <tbody>${stands.map((s) => `
              <tr>
                <td>${s.id_stanowiska}</td>
                <td><strong>${esc(s.numer_stanowiska)}</strong></td>
                <td>${esc(s.max_kategoria_icao)}</td>
                <td>${s.czy_rekaw ? "Tak" : "Nie"}</td>
                <td>${badge(s.status)}</td>
                ${canStatus ? `<td><button class="btn btn-secondary btn-sm" data-infra-kind="stands" data-infra-id="${s.id_stanowiska}" data-infra-label="Stanowisko ${esc(s.numer_stanowiska)}" data-infra-cur="${esc(s.status)}">Status</button></td>` : ""}
              </tr>`).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;

    el.querySelectorAll("[data-infra-kind]").forEach((b) => {
      b.addEventListener("click", () => {
        const kind = b.dataset.infraKind;
        const id = b.dataset.infraId;
        const label = b.dataset.infraLabel;
        const cur = b.dataset.infraCur;
        const statuses = kind === "stands"
          ? ["WOLNE", "ZAJETE", "KONSERWACJA", "WYLACZONE"]
          : kind === "gates"
            ? ["AKTYWNA", "BOARDING", "ZAMKNIETA", "KONSERWACJA", "WYLACZONA"]
            : ["AKTYWNY", "KONSERWACJA", "ZAMKNIETY", "WYLACZONY"];
        openDialog(
          `Zmiana statusu: ${label}`,
          `<form id="infra-status-form">
            <div class="field"><label>Nowy status</label>
              <select name="status">${statuses.map((s) => `<option ${s === cur ? "selected" : ""}>${s}</option>`).join("")}</select>
            </div>
            <button class="btn btn-primary" type="submit">Zapisz status</button>
          </form>`
        );
        document.getElementById("infra-status-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await API.request(`/api/v1/${kind}/${id}/status`, {
              method: "PATCH",
              body: { status: fd.get("status") },
            });
            document.getElementById("app-dialog").close();
            toast(`Zaktualizowano status: ${label}.`, "success");
            await renderInfra(el);
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
    });

    const newAirportBtn = el.querySelector("#btn-new-airport");
    if (newAirportBtn) {
      newAirportBtn.addEventListener("click", () => {
        openDialog(
          "Dodaj nowe lotnisko",
          `<form id="new-airport-form">
            <div class="form-grid">
              <div class="field"><label>Kod IATA (3 znaki)</label><input name="kod_iata" required minlength="3" maxlength="3" placeholder="np. KRK" /></div>
              <div class="field"><label>Kod ICAO (4 znaki)</label><input name="kod_icao" required minlength="4" maxlength="4" placeholder="np. EPKK" /></div>
              <div class="field"><label>Nazwa</label><input name="nazwa" required placeholder="np. Krakow-Balice" /></div>
              <div class="field"><label>Miasto</label><input name="miasto" required placeholder="np. Krakow" /></div>
              <div class="field"><label>Kraj</label><input name="kraj" required placeholder="np. Polska" /></div>
              <div class="field"><label>Strefa czasowa</label><input name="strefa_czasowa" required value="Europe/Warsaw" /></div>
              <div class="field"><label>Status</label><select name="status"><option selected>AKTYWNE</option><option>KONSERWACJA</option><option>WYLACZONE</option></select></div>
            </div>
            <button class="btn btn-primary" type="submit">Utworz lotnisko</button>
          </form>`
        );
        document.getElementById("new-airport-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await API.request("/api/v1/airports", {
              method: "POST",
              body: {
                kod_iata: String(fd.get("kod_iata")).toUpperCase(),
                kod_icao: String(fd.get("kod_icao")).toUpperCase(),
                nazwa: fd.get("nazwa"),
                miasto: fd.get("miasto"),
                kraj: fd.get("kraj"),
                strefa_czasowa: fd.get("strefa_czasowa"),
                status: fd.get("status"),
              },
            });
            document.getElementById("app-dialog").close();
            toast("Dodano nowe lotnisko.", "success");
            await renderInfra(el);
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
    }
  }

  /* ================= ALLOCATIONS ================= */
  async function renderAllocations(el) {
    setHeader("Przydzialy infrastruktury", "Automatyczna kontrola konfliktow czasowych i kategorii ICAO (FR-09, FR-10, R-03)");
    const [allocs, flights, runways, stands, gates] = await Promise.all([
      API.request("/api/v1/allocations"),
      API.request("/api/v1/flights"),
      API.request("/api/v1/runways"),
      API.request("/api/v1/stands"),
      API.request("/api/v1/gates"),
    ]);
    const flightMap = Object.fromEntries(flights.map((f) => [f.id_lotu, f.numer_lotu]));
    const runwayMap = Object.fromEntries(runways.map((r) => [r.id_pasa, r.oznaczenie]));
    const standMap = Object.fromEntries(stands.map((s) => [s.id_stanowiska, s.numer_stanowiska]));
    const gateMap = Object.fromEntries(gates.map((g) => [g.id_bramki, g.numer_bramki]));
    const canWrite = hasRole("ADMIN", "MANAGER", "OPERATOR");

    const rows = allocs.map((a) => `
      <tr>
        <td>#${a.id_przydzialu}</td>
        <td><strong>${esc(flightMap[a.id_lotu] || "Lot #" + a.id_lotu)}</strong> (${esc(a.typ_operacji)})</td>
        <td>Pas: ${a.id_pasa ? esc(runwayMap[a.id_pasa] || a.id_pasa) : "—"} | Stan: ${a.id_stanowiska ? esc(standMap[a.id_stanowiska] || a.id_stanowiska) : "—"} | Bramka: ${a.id_bramki ? esc(gateMap[a.id_bramki] || a.id_bramki) : "—"}</td>
        <td>${fmtDt(a.czas_od)} → ${fmtDt(a.czas_do)}</td>
        <td>${badge(a.status)}</td>
        ${canWrite ? `<td><button class="btn btn-secondary btn-sm" data-aedit="${a.id_przydzialu}">Edytuj / Status</button></td>` : ""}
      </tr>
    `).join("");

    el.innerHTML = `
      ${canWrite ? `
      <div class="panel">
        <div class="panel-header"><h3>Nowy przydzial (z walidacja konfliktow 409 Conflict)</h3></div>
        <form id="alloc-form" class="form-grid">
          <div class="field"><label>Lot</label><select name="id_lotu">${flights.map((f) => `<option value="${f.id_lotu}">${esc(f.numer_lotu)} (${esc(f.samolot_kategoria_icao)})</option>`).join("")}</select></div>
          <div class="field"><label>Typ operacji</label><select name="typ_operacji"><option>ODLOT</option><option>PRZYLOT</option></select></div>
          <div class="field"><label>Pas startowy</label><select name="id_pasa"><option value="">— brak —</option>${runways.map((r) => `<option value="${r.id_pasa}">${esc(r.oznaczenie)} (${esc(r.status)})</option>`).join("")}</select></div>
          <div class="field"><label>Stanowisko</label><select name="id_stanowiska"><option value="">— brak —</option>${stands.map((s) => `<option value="${s.id_stanowiska}">${esc(s.numer_stanowiska)} max ${esc(s.max_kategoria_icao)} (${esc(s.status)})</option>`).join("")}</select></div>
          <div class="field"><label>Bramka</label><select name="id_bramki"><option value="">— brak —</option>${gates.map((g) => `<option value="${g.id_bramki}">${esc(g.numer_bramki)} (${esc(g.status)})</option>`).join("")}</select></div>
          <div class="field"><label>Od</label><input name="czas_od" type="datetime-local" required value="${toLocalInput(new Date())}" /></div>
          <div class="field"><label>Do</label><input name="czas_do" type="datetime-local" required value="${toLocalInput(new Date(Date.now() + 3600000))}" /></div>
          <div class="field" style="display:flex;align-items:flex-end;"><button type="submit" class="btn btn-primary" style="width:100%;">Przydziel</button></div>
        </form>
      </div>` : ""}
      <div class="panel">
        <div class="panel-header"><h3>Aktywne i planowane przydzialy (${allocs.length})</h3></div>
        <div class="table-wrap">
          <table><thead><tr><th>ID</th><th>Lot</th><th>Zasoby</th><th>Okno czasowe</th><th>Status</th>${canWrite ? "<th>Akcje</th>" : ""}</tr></thead><tbody>${rows}</tbody></table>
        </div>
      </div>
    `;

    el.querySelectorAll("[data-aedit]").forEach((b) => {
      b.addEventListener("click", () => {
        const a = allocs.find((item) => String(item.id_przydzialu) === b.dataset.aedit);
        if (!a) return;
        openDialog(
          `Edycja przydzialu #${a.id_przydzialu}`,
          `<form id="aedit-form">
            <div class="form-grid">
              <div class="field"><label>Typ operacji</label><select name="typ_operacji"><option ${a.typ_operacji === "ODLOT" ? "selected" : ""}>ODLOT</option><option ${a.typ_operacji === "PRZYLOT" ? "selected" : ""}>PRZYLOT</option></select></div>
              <div class="field"><label>Status</label><select name="status">${["AKTYWNY","ZAPLANOWANY","ZAKONCZONY","ANULOWANY"].map((s) => `<option ${s === a.status ? "selected" : ""}>${s}</option>`).join("")}</select></div>
              <div class="field"><label>Pas startowy</label><select name="id_pasa"><option value="">— brak —</option>${runways.map((r) => `<option value="${r.id_pasa}" ${r.id_pasa === a.id_pasa ? "selected" : ""}>${esc(r.oznaczenie)}</option>`).join("")}</select></div>
              <div class="field"><label>Stanowisko</label><select name="id_stanowiska"><option value="">— brak —</option>${stands.map((s) => `<option value="${s.id_stanowiska}" ${s.id_stanowiska === a.id_stanowiska ? "selected" : ""}>${esc(s.numer_stanowiska)}</option>`).join("")}</select></div>
              <div class="field"><label>Bramka</label><select name="id_bramki"><option value="">— brak —</option>${gates.map((g) => `<option value="${g.id_bramki}" ${g.id_bramki === a.id_bramki ? "selected" : ""}>${esc(g.numer_bramki)}</option>`).join("")}</select></div>
              <div class="field"><label>Od</label><input name="czas_od" type="datetime-local" required value="${toLocalInputFromIso(a.czas_od)}" /></div>
              <div class="field"><label>Do</label><input name="czas_do" type="datetime-local" required value="${toLocalInputFromIso(a.czas_do)}" /></div>
            </div>
            <div class="actions-row">
              <button class="btn btn-primary" type="submit">Zapisz zmiany</button>
              <button class="btn btn-secondary" type="button" id="btn-alloc-finish">Zakoncz</button>
              <button class="btn btn-danger" type="button" id="btn-alloc-cancel">Anuluj</button>
            </div>
          </form>`
        );
        async function patchAlloc(body) {
          try {
            await API.request(`/api/v1/allocations/${a.id_przydzialu}`, { method: "PATCH", body });
            document.getElementById("app-dialog").close();
            toast(`Zaktualizowano przydzial #${a.id_przydzialu}.`, "success");
            await renderAllocations(el);
          } catch (err) {
            toast(err.message, err.status === 409 ? "warning" : "error");
          }
        }
        document.getElementById("aedit-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          await patchAlloc({
            typ_operacji: fd.get("typ_operacji"),
            status: fd.get("status"),
            id_pasa: fd.get("id_pasa") ? Number(fd.get("id_pasa")) : null,
            id_stanowiska: fd.get("id_stanowiska") ? Number(fd.get("id_stanowiska")) : null,
            id_bramki: fd.get("id_bramki") ? Number(fd.get("id_bramki")) : null,
            czas_od: fd.get("czas_od"),
            czas_do: fd.get("czas_do"),
          });
        });
        document.getElementById("btn-alloc-finish").addEventListener("click", () => patchAlloc({ status: "ZAKONCZONY" }));
        document.getElementById("btn-alloc-cancel").addEventListener("click", () => patchAlloc({ status: "ANULOWANY" }));
      });
    });

    const form = el.querySelector("#alloc-form");
    if (form) {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          await API.request("/api/v1/allocations", {
            method: "POST",
            body: {
              id_lotu: Number(fd.get("id_lotu")),
              typ_operacji: fd.get("typ_operacji"),
              id_pasa: fd.get("id_pasa") ? Number(fd.get("id_pasa")) : null,
              id_stanowiska: fd.get("id_stanowiska") ? Number(fd.get("id_stanowiska")) : null,
              id_bramki: fd.get("id_bramki") ? Number(fd.get("id_bramki")) : null,
              czas_od: fd.get("czas_od"),
              czas_do: fd.get("czas_do"),
            },
          });
          toast("Przydzial zostal zapisany bez konfliktow.", "success");
          await renderAllocations(el);
        } catch (err) {
          toast(err.message, err.status === 409 ? "warning" : "error");
        }
      });
    }
  }

  /* ================= TASKS ================= */
  async function renderTasks(el) {
    setHeader("Zadania operacyjne", "Zarzadzanie i aktualizacja realizacji zadan (FR-11, FR-13, FR-14)");
    const tasks = await API.request("/api/v1/tasks");
    const canEdit = hasRole("ADMIN", "MANAGER", "PLANNER", "OPERATOR");

    const rows = tasks.map((t) => {
      const pLbl = priorityLabel(t.priorytet, t.priorytet_etykieta);
      return `
      <tr>
        <td>#${t.id_zadania}</td>
        <td><strong>${esc(t.typ_zadania)}</strong><div style="font-size:11px;color:#93a4bf">Lotnisko #${t.id_lotniska} ${t.id_lotu ? "· Lot #" + t.id_lotu : "· Ogolnolotniskowe"}</div></td>
        <td>${badge(pLbl)}</td>
        <td>
          <div>Plan: ${fmtDt(t.planowany_start)} → ${fmtDt(t.planowany_koniec)}</div>
          <div style="font-size:11px;color:#93a4bf">Rzecz.: ${fmtDt(t.rzeczywisty_start)} → ${fmtDt(t.rzeczywisty_koniec)}</div>
        </td>
        <td>${badge(t.status)}</td>
        <td>
          <div class="actions-row">
            ${canEdit ? `<button class="btn btn-secondary btn-sm" data-tedit="${t.id_zadania}">Edytuj</button>` : ""}
            ${t.status !== "W_TRAKCIE" && t.status !== "ZAKONCZONE" ? `<button class="btn btn-secondary btn-sm" data-tstat="${t.id_zadania}" data-val="W_TRAKCIE">Start</button>` : ""}
            ${t.status !== "ZAKONCZONE" ? `<button class="btn btn-primary btn-sm" data-tstat="${t.id_zadania}" data-val="ZAKONCZONE">Zakoncz</button>` : ""}
          </div>
        </td>
      </tr>`;
    }).join("");

    el.innerHTML = `
      ${canEdit ? `
      <div class="panel">
        <div class="panel-header"><h3>Nowe zadanie operacyjne</h3></div>
        <form id="task-form" class="form-grid">
          <div class="field"><label>Typ zadania</label><input name="typ_zadania" required value="OBSLUGA_NAZIEMNA" placeholder="np. TANKOWANIE" /></div>
          <div class="field"><label>Priorytet</label><select name="priorytet"><option value="1">1 — NISKI</option><option value="2" selected>2 — SREDNI</option><option value="3">3 — WYSOKI</option><option value="4">4 — KRYTYCZNY</option></select></div>
          <div class="field"><label>ID lotu (opcjonalnie)</label><input name="id_lotu" type="number" min="1" /></div>
          <div class="field"><label>ID lotniska</label><input name="id_lotniska" type="number" min="1" required value="1" /></div>
          <div class="field"><label>Planowany start</label><input name="planowany_start" type="datetime-local" required value="${toLocalInput(new Date())}" /></div>
          <div class="field"><label>Planowany koniec</label><input name="planowany_koniec" type="datetime-local" required value="${toLocalInput(new Date(Date.now() + 3600000))}" /></div>
          <div class="field" style="display:flex;align-items:flex-end;"><button class="btn btn-primary" type="submit" style="width:100%;">Utworz zadanie</button></div>
        </form>
      </div>` : ""}
      <div class="panel">
        <div class="panel-header"><h3>Lista zadan (${tasks.length})</h3></div>
        <div class="table-wrap">
          <table><thead><tr><th>ID</th><th>Typ zadania</th><th>Priorytet</th><th>Czasy (plan / rzecz.)</th><th>Status</th><th>Akcje</th></tr></thead><tbody>${rows}</tbody></table>
        </div>
      </div>
    `;

    el.querySelectorAll("[data-tedit]").forEach((b) => {
      b.addEventListener("click", () => {
        const t = tasks.find((item) => String(item.id_zadania) === b.dataset.tedit);
        if (!t) return;
        openDialog(
          `Edytuj zadanie #${t.id_zadania}`,
          `<form id="tedit-form">
            <div class="form-grid">
              <div class="field"><label>Typ zadania</label><input name="typ_zadania" required value="${esc(t.typ_zadania)}" /></div>
              <div class="field"><label>Priorytet</label><select name="priorytet">
                <option value="1" ${Number(t.priorytet) === 1 ? "selected" : ""}>1 — NISKI</option>
                <option value="2" ${Number(t.priorytet) === 2 ? "selected" : ""}>2 — SREDNI</option>
                <option value="3" ${Number(t.priorytet) === 3 ? "selected" : ""}>3 — WYSOKI</option>
                <option value="4" ${Number(t.priorytet) === 4 ? "selected" : ""}>4 — KRYTYCZNY</option>
              </select></div>
              <div class="field"><label>ID lotu (opcjonalnie)</label><input name="id_lotu" type="number" min="1" value="${t.id_lotu || ""}" /></div>
              <div class="field"><label>ID lotniska</label><input name="id_lotniska" type="number" min="1" required value="${t.id_lotniska}" /></div>
              <div class="field"><label>Status</label><select name="status">${["NOWE","PRZYPISANE","W_TRAKCIE","WSTRZYMANE","ZAKONCZONE","ANULOWANE"].map((s) => `<option ${s === t.status ? "selected" : ""}>${s}</option>`).join("")}</select></div>
              <div class="field"><label>Planowany start</label><input name="planowany_start" type="datetime-local" required value="${toLocalInputFromIso(t.planowany_start)}" /></div>
              <div class="field"><label>Planowany koniec</label><input name="planowany_koniec" type="datetime-local" required value="${toLocalInputFromIso(t.planowany_koniec)}" /></div>
              <div class="field"><label>Rzeczywisty start</label><input name="rzeczywisty_start" type="datetime-local" value="${toLocalInputFromIso(t.rzeczywisty_start)}" /></div>
              <div class="field"><label>Rzeczywisty koniec</label><input name="rzeczywisty_koniec" type="datetime-local" value="${toLocalInputFromIso(t.rzeczywisty_koniec)}" /></div>
            </div>
            <button class="btn btn-primary" type="submit">Zapisz zmiany</button>
          </form>`
        );
        document.getElementById("tedit-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await API.request(`/api/v1/tasks/${t.id_zadania}`, {
              method: "PATCH",
              body: {
                typ_zadania: fd.get("typ_zadania"),
                priorytet: Number(fd.get("priorytet")),
                id_lotu: fd.get("id_lotu") ? Number(fd.get("id_lotu")) : null,
                id_lotniska: Number(fd.get("id_lotniska")),
                status: fd.get("status"),
                planowany_start: fd.get("planowany_start"),
                planowany_koniec: fd.get("planowany_koniec"),
                rzeczywisty_start: fd.get("rzeczywisty_start") || null,
                rzeczywisty_koniec: fd.get("rzeczywisty_koniec") || null,
              },
            });
            document.getElementById("app-dialog").close();
            toast(`Zaktualizowano zadanie #${t.id_zadania}.`, "success");
            await renderTasks(el);
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
    });

    el.querySelectorAll("[data-tstat]").forEach((b) => {
      b.addEventListener("click", async () => {
        try {
          await API.request(`/api/v1/tasks/${b.dataset.tstat}/status`, {
            method: "POST",
            body: { status: b.dataset.val },
          });
          toast(`Zmieniono status zadania #${b.dataset.tstat} na ${b.dataset.val}.`, "success");
          await renderTasks(el);
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });

    const form = el.querySelector("#task-form");
    if (form) {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          await API.request("/api/v1/tasks", {
            method: "POST",
            body: {
              typ_zadania: fd.get("typ_zadania"),
              priorytet: Number(fd.get("priorytet")),
              id_lotu: fd.get("id_lotu") ? Number(fd.get("id_lotu")) : null,
              id_lotniska: Number(fd.get("id_lotniska") || 1),
              planowany_start: fd.get("planowany_start"),
              planowany_koniec: fd.get("planowany_koniec"),
            },
          });
          toast("Utworzono nowe zadanie.", "success");
          await renderTasks(el);
        } catch (err) {
          toast(err.message, "error");
        }
      });
    }
  }

  /* ================= PERSONNEL ================= */
  async function renderPersonnel(el) {
    setHeader("Personel i zmiany robocze", "Grafiki zmian oraz przypisania pracownikow do zadan N:M (FR-12)");
    const canWrite = hasRole("ADMIN", "MANAGER", "PLANNER");
    const [shifts, assignments] = await Promise.all([
      API.request("/api/v1/shifts"),
      API.request("/api/v1/assignments"),
    ]);

    el.innerHTML = `
      ${canWrite ? `
      <div class="grid-2">
        <div class="panel">
          <div class="panel-header"><h3>+ Nowa zmiana robocza</h3></div>
          <form id="shift-form" class="form-grid">
            <div class="field"><label>ID uzytkownika</label><input name="id_uzytkownika" type="number" min="1" required value="5" /></div>
            <div class="field"><label>ID lotniska</label><input name="id_lotniska" type="number" min="1" required value="1" /></div>
            <div class="field"><label>Czas rozpoczecia</label><input name="czas_rozpoczecia" type="datetime-local" required value="${toLocalInput(new Date())}" /></div>
            <div class="field"><label>Czas zakonczenia</label><input name="czas_zakonczenia" type="datetime-local" required value="${toLocalInput(new Date(Date.now() + 8 * 3600000))}" /></div>
            <div class="field"><label>Status</label><select name="status"><option selected>ZAPLANOWANA</option><option>AKTYWNA</option><option>ZAKONCZONA</option><option>ANULOWANA</option></select></div>
            <div class="field" style="display:flex;align-items:flex-end;"><button type="submit" class="btn btn-primary" style="width:100%;">Dodaj zmiane</button></div>
          </form>
        </div>

        <div class="panel">
          <div class="panel-header"><h3>+ Przypisz pracownika do zadania</h3></div>
          <form id="assign-form" class="form-grid">
            <div class="field"><label>ID zadania</label><input name="id_zadania" type="number" min="1" required value="1" /></div>
            <div class="field"><label>ID uzytkownika</label><input name="id_uzytkownika" type="number" min="1" required value="5" /></div>
            <div class="field"><label>Rola w zadaniu</label><input name="rola_w_zadaniu" required value="Wykonawca" /></div>
            <div class="field" style="display:flex;align-items:flex-end;"><button type="submit" class="btn btn-primary" style="width:100%;">Przypisz</button></div>
          </form>
        </div>
      </div>` : ""}

      <div class="grid-2">
        <div class="panel">
          <div class="panel-header"><h3>Zmiany robocze (${shifts.length})</h3></div>
          <div class="table-wrap">
            <table><thead><tr><th>ID</th><th>Uzytkownik</th><th>Lotnisko</th><th>Czas rozpoczecia → zakonczenia</th><th>Status</th></tr></thead>
            <tbody>${shifts.map((s) => `<tr><td>#${s.id_zmiany}</td><td>User #${s.id_uzytkownika}</td><td>#${s.id_lotniska}</td><td>${fmtDt(s.czas_rozpoczecia)} → ${fmtDt(s.czas_zakonczenia)}</td><td>${badge(s.status)}</td></tr>`).join("")}</tbody></table>
          </div>
        </div>
        <div class="panel">
          <div class="panel-header"><h3>Przypisania do zadan (${assignments.length})</h3></div>
          <div class="table-wrap">
            <table><thead><tr><th>Zadanie</th><th>Uzytkownik</th><th>Rola w zadaniu</th><th>Przypisano</th>${canWrite ? "<th>Akcje</th>" : ""}</tr></thead>
            <tbody>${assignments.map((a) => `
              <tr>
                <td>Zadanie #${a.id_zadania}</td>
                <td>User #${a.id_uzytkownika}</td>
                <td>${esc(a.rola_w_zadaniu)}</td>
                <td>${fmtDt(a.czas_przydzialu)}</td>
                ${canWrite ? `<td><button class="btn btn-danger btn-sm" data-del-assign-task="${a.id_zadania}" data-del-assign-user="${a.id_uzytkownika}">Usun</button></td>` : ""}
              </tr>`).join("")}
            </tbody></table>
          </div>
        </div>
      </div>
    `;

    const shiftForm = el.querySelector("#shift-form");
    if (shiftForm) {
      shiftForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(shiftForm);
        try {
          await API.request("/api/v1/shifts", {
            method: "POST",
            body: {
              id_uzytkownika: Number(fd.get("id_uzytkownika")),
              id_lotniska: Number(fd.get("id_lotniska")),
              czas_rozpoczecia: fd.get("czas_rozpoczecia"),
              czas_zakonczenia: fd.get("czas_zakonczenia"),
              status: fd.get("status"),
            },
          });
          toast("Dodano zmiane robocza.", "success");
          await renderPersonnel(el);
        } catch (err) {
          toast(err.message, err.status === 409 ? "warning" : "error");
        }
      });
    }

    const assignForm = el.querySelector("#assign-form");
    if (assignForm) {
      assignForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(assignForm);
        try {
          await API.request("/api/v1/assignments", {
            method: "POST",
            body: {
              id_zadania: Number(fd.get("id_zadania")),
              id_uzytkownika: Number(fd.get("id_uzytkownika")),
              rola_w_zadaniu: fd.get("rola_w_zadaniu"),
            },
          });
          toast("Przypisano pracownika do zadania.", "success");
          await renderPersonnel(el);
        } catch (err) {
          toast(err.message, err.status === 409 ? "warning" : "error");
        }
      });
    }

    el.querySelectorAll("[data-del-assign-task]").forEach((b) => {
      b.addEventListener("click", async () => {
        const taskId = b.dataset.delAssignTask;
        const userId = b.dataset.delAssignUser;
        try {
          await API.request(`/api/v1/assignments/${taskId}/${userId}`, { method: "DELETE" });
          toast(`Usunieto przypisanie zadania #${taskId} / user #${userId}.`, "success");
          await renderPersonnel(el);
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });
  }

  /* ================= RESOURCES ================= */
  async function renderResources(el) {
    setHeader("Zasoby naziemne (GSE)", "Ewidencja sprzetu i rezerwacje z kontrola konfliktow (FR-15..FR-17)");
    const [resources, reservations] = await Promise.all([
      API.request("/api/v1/resources"),
      API.request("/api/v1/reservations"),
    ]);
    const canWrite = hasRole("ADMIN", "MANAGER", "PLANNER");
    const resMap = Object.fromEntries(resources.map((r) => [r.id_zasobu, r.nr_inwentarzowy]));

    el.innerHTML = `
      ${canWrite ? `
      <div class="grid-2">
        <div class="panel">
          <div class="panel-header"><h3>+ Nowy zasob GSE</h3></div>
          <form id="gse-form" class="form-grid">
            <div class="field"><label>Nr inwentarzowy</label><input name="nr_inwentarzowy" required placeholder="np. GSE-PUSH-09" /></div>
            <div class="field"><label>Typ zasobu</label><input name="typ_zasobu" required placeholder="np. PUSHBACK" /></div>
            <div class="field"><label>ID lotniska</label><input name="id_lotniska" type="number" min="1" required value="1" /></div>
            <div class="field"><label>Status</label><select name="status"><option selected>DOSTEPNY</option><option>ZAREZERWOWANY</option><option>W_UZYCIU</option><option>SERWIS</option><option>AWARIA</option><option>WYLACZONY</option></select></div>
            <div class="field"><label>Ostatni przeglad</label><input name="ostatni_przeglad" type="date" /></div>
            <div class="field" style="display:flex;align-items:flex-end;"><button type="submit" class="btn btn-primary" style="width:100%;">Dodaj zasob</button></div>
          </form>
        </div>

        <div class="panel">
          <div class="panel-header"><h3>Nowa rezerwacja sprzetu (kontrola kolizji 409)</h3></div>
          <form id="rez-form" class="form-grid">
            <div class="field"><label>Zasob GSE</label><select name="id_zasobu">${resources.map((r) => `<option value="${r.id_zasobu}">${esc(r.nr_inwentarzowy)} - ${esc(r.typ_zasobu)} (${esc(r.status)})</option>`).join("")}</select></div>
            <div class="field"><label>ID zadania</label><input name="id_zadania" type="number" min="1" required value="1" /></div>
            <div class="field"><label>Od</label><input name="czas_od" type="datetime-local" required value="${toLocalInput(new Date())}" /></div>
            <div class="field"><label>Do</label><input name="czas_do" type="datetime-local" required value="${toLocalInput(new Date(Date.now() + 3600000))}" /></div>
            <div class="field" style="display:flex;align-items:flex-end;"><button type="submit" class="btn btn-primary" style="width:100%;">Zarezerwuj</button></div>
          </form>
        </div>
      </div>` : ""}
      <div class="grid-2">
        <div class="panel">
          <div class="panel-header"><h3>Flota sprzetu GSE (${resources.length})</h3></div>
          <div class="table-wrap">
            <table><thead><tr><th>Nr inw.</th><th>Typ zasobu</th><th>Lotnisko</th><th>Ostatni przeglad</th><th>Status</th>${canWrite ? "<th>Akcje</th>" : ""}</tr></thead>
            <tbody>${resources.map((r) => `
              <tr>
                <td><strong>${esc(r.nr_inwentarzowy)}</strong></td>
                <td>${esc(r.typ_zasobu)}</td>
                <td>#${r.id_lotniska}</td>
                <td>${esc(r.ostatni_przeglad || "—")}</td>
                <td>${badge(r.status)}</td>
                ${canWrite ? `<td><button class="btn btn-secondary btn-sm" data-gse-status="${r.id_zasobu}" data-gse-nr="${esc(r.nr_inwentarzowy)}" data-gse-cur="${esc(r.status)}" data-gse-date="${esc(r.ostatni_przeglad || "")}">Zmien status</button></td>` : ""}
              </tr>`).join("")}
            </tbody></table>
          </div>
        </div>
        <div class="panel">
          <div class="panel-header"><h3>Rezerwacje (${reservations.length})</h3></div>
          <div class="table-wrap">
            <table><thead><tr><th>ID</th><th>Zasob</th><th>Zadanie</th><th>Okno</th><th>Status</th></tr></thead>
            <tbody>${reservations.map((r) => `<tr><td>#${r.id_rezerwacji}</td><td>${esc(resMap[r.id_zasobu] || r.id_zasobu)}</td><td>#${r.id_zadania}</td><td>${fmtDt(r.czas_od)} → ${fmtDt(r.czas_do)}</td><td>${badge(r.status)}</td></tr>`).join("")}</tbody></table>
          </div>
        </div>
      </div>
    `;

    el.querySelectorAll("[data-gse-status]").forEach((b) => {
      b.addEventListener("click", () => {
        openDialog(
          `Zmien status zasobu ${b.dataset.gseNr}`,
          `<form id="gse-status-form">
            <div class="form-grid">
              <div class="field"><label>Status</label><select name="status">${["DOSTEPNY","ZAREZERWOWANY","W_UZYCIU","SERWIS","AWARIA","WYLACZONY"].map((s) => `<option ${s === b.dataset.gseCur ? "selected" : ""}>${s}</option>`).join("")}</select></div>
              <div class="field"><label>Ostatni przeglad</label><input name="ostatni_przeglad" type="date" value="${esc(b.dataset.gseDate)}" /></div>
            </div>
            <button class="btn btn-primary" type="submit">Zapisz status</button>
          </form>`
        );
        document.getElementById("gse-status-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          try {
            await API.request(`/api/v1/resources/${b.dataset.gseStatus}/status`, {
              method: "PATCH",
              body: {
                status: fd.get("status"),
                ostatni_przeglad: fd.get("ostatni_przeglad") || null,
              },
            });
            document.getElementById("app-dialog").close();
            toast(`Zaktualizowano status zasobu ${b.dataset.gseNr}.`, "success");
            await renderResources(el);
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
    });

    const gseForm = el.querySelector("#gse-form");
    if (gseForm) {
      gseForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(gseForm);
        try {
          await API.request("/api/v1/resources", {
            method: "POST",
            body: {
              id_lotniska: Number(fd.get("id_lotniska") || 1),
              typ_zasobu: fd.get("typ_zasobu"),
              nr_inwentarzowy: fd.get("nr_inwentarzowy"),
              status: fd.get("status"),
              ostatni_przeglad: fd.get("ostatni_przeglad") || null,
            },
          });
          toast("Dodano nowy zasob GSE.", "success");
          await renderResources(el);
        } catch (err) {
          toast(err.message, "error");
        }
      });
    }

    const form = el.querySelector("#rez-form");
    if (form) {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          await API.request("/api/v1/reservations", {
            method: "POST",
            body: {
              id_zasobu: Number(fd.get("id_zasobu")),
              id_zadania: Number(fd.get("id_zadania")),
              czas_od: fd.get("czas_od"),
              czas_do: fd.get("czas_do"),
            },
          });
          toast("Utworzono rezerwacje zasobu.", "success");
          await renderResources(el);
        } catch (err) {
          toast(err.message, err.status === 409 ? "warning" : "error");
        }
      });
    }
  }

  /* ================= AUDIT ================= */
  async function renderAudit(el) {
    setHeader("Centralny rejestr audytowy i logi", "Zdarzenia domenowe JSONL ze zmaskowanymi danymi wrazliwymi (FR-19, FR-21, R-12)");

    el.innerHTML = `
      <div class="panel">
        <form id="audit-filter-form" class="form-grid" style="align-items:flex-end;">
          <div class="field">
            <label>Serwis zrodlowy (source_service)</label>
            <select name="source_service">
              <option value="">Wszystkie serwisy</option>
              <option>identity-service</option>
              <option>flight-service</option>
              <option>infrastructure-service</option>
              <option>allocation-service</option>
              <option>task-service</option>
              <option>personnel-service</option>
              <option>resource-service</option>
              <option>reporting-audit-service</option>
            </select>
          </div>
          <div class="field">
            <label>Poziom (severity)</label>
            <select name="severity">
              <option value="">Wszystkie</option>
              <option>INFO</option>
              <option>WARNING</option>
              <option>ERROR</option>
            </select>
          </div>
          <div class="field">
            <label style="display:flex;align-items:center;gap:8px;cursor:pointer;">
              <input type="checkbox" name="include_flight_history" style="width:auto;" />
              Dolacz historie zdarzen lotu (flight-service)
            </label>
          </div>
          <div class="field">
            <button type="submit" class="btn btn-primary" style="width:100%;">Filtruj</button>
          </div>
        </form>
      </div>
      <div class="panel">
        <div class="panel-header"><h3 id="audit-count-title">Zdarzenia audytowe</h3></div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Czas</th><th>Poziom</th><th>Serwis</th><th>Typ zdarzenia</th><th>Aktor</th><th>Podsumowanie</th></tr></thead>
            <tbody id="audit-tbody"><tr><td colspan="6" style="color:#93a4bf">Ladowanie...</td></tr></tbody>
          </table>
        </div>
      </div>
    `;

    async function loadAuditEvents() {
      const form = el.querySelector("#audit-filter-form");
      const fd = new FormData(form);
      const params = new URLSearchParams({ limit: "100" });
      if (fd.get("source_service")) params.set("source_service", String(fd.get("source_service")));
      if (fd.get("severity")) params.set("severity", String(fd.get("severity")));
      if (form.querySelector("[name='include_flight_history']").checked) {
        params.set("include_flight_history", "true");
      }
      const events = await API.request(`/api/v1/audit/events?${params.toString()}`);
      el.querySelector("#audit-count-title").textContent = `Zdarzenia audytowe (${events.length})`;
      el.querySelector("#audit-tbody").innerHTML = events.map((e) => `
        <tr>
          <td style="white-space:nowrap;">${fmtDt(e.utworzono_at)}</td>
          <td>${badge(e.poziom)}</td>
          <td><code>${esc(e.zrodlo_serwisu)}</code></td>
          <td>${esc(e.typ_zdarzenia)}</td>
          <td>${esc(e.email_aktora || "system")}<div style="font-size:11px;color:#93a4bf">${esc(e.rola_aktora || "")}</div></td>
          <td>${esc(e.podsumowanie)}</td>
        </tr>
      `).join("") || `<tr><td colspan="6" style="color:#93a4bf">Brak zdarzen spelniajacych kryteria.</td></tr>`;
    }

    el.querySelector("#audit-filter-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await loadAuditEvents();
      } catch (err) {
        toast(err.message, "error");
      }
    });

    await loadAuditEvents();
  }

  /* ================= ADMIN ================= */
  async function renderAdmin(el) {
    setHeader("Zarzadzanie kontami i rolami", "Konta uzytkownikow i macierz rol RBAC (FR-02, FR-03)");
    const [users, roles] = await Promise.all([
      API.request("/api/v1/users"),
      API.request("/api/v1/roles"),
    ]);

    el.innerHTML = `
      <div class="panel">
        <div class="panel-header">
          <h3>Uzytkownicy (${users.length})</h3>
          <button id="btn-new-user" class="btn btn-primary btn-sm">+ Nowe konto</button>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>ID</th><th>Imie i nazwisko</th><th>Email</th><th>Rola</th><th>Stanowisko</th><th>Lotnisko</th><th>Status</th><th>Akcje</th></tr></thead>
            <tbody>${users.map((u) => `
              <tr>
                <td>${u.id_uzytkownika}</td>
                <td><strong>${esc(u.imie)} ${esc(u.nazwisko)}</strong></td>
                <td>${esc(u.email)}</td>
                <td>${badge(u.nazwa_roli)}</td>
                <td>${esc(u.stanowisko || "—")}</td>
                <td>${u.id_lotniska ? "#" + u.id_lotniska : "—"}</td>
                <td>${u.aktywny ? badge("AKTYWNY") : badge("WYLACZONY")}</td>
                <td>
                  <div class="actions-row">
                    <button class="btn btn-secondary btn-sm" data-uedit="${u.id_uzytkownika}">Edytuj / Rola</button>
                    <button class="btn ${u.aktywny ? "btn-danger" : "btn-primary"} btn-sm" data-utoggle="${u.id_uzytkownika}" data-uactive="${u.aktywny ? "1" : "0"}">${u.aktywny ? "Dezaktywuj" : "Aktywuj"}</button>
                  </div>
                </td>
              </tr>
            `).join("")}</tbody>
          </table>
        </div>
      </div>
      <div class="panel">
        <div class="panel-header"><h3>Role systemowe</h3></div>
        <div class="table-wrap">
          <table><thead><tr><th>Rola</th><th>Poziom</th><th>Opis</th></tr></thead>
          <tbody>${roles.map((r) => `<tr><td>${badge(r.nazwa_roli)}</td><td>${r.poziom_uprawnien}</td><td>${esc(r.opis)}</td></tr>`).join("")}</tbody></table>
        </div>
      </div>
    `;

    el.querySelector("#btn-new-user").addEventListener("click", () => {
      openDialog(
        "Utworz nowe konto uzytkownika",
        `<form id="new-user-form">
          <div class="form-grid">
            <div class="field"><label>Email</label><input name="email" type="email" required placeholder="jan.kowalski@airportflow.pl" /></div>
            <div class="field"><label>Haslo</label><input name="password" type="password" required minlength="6" /></div>
            <div class="field"><label>Imie</label><input name="imie" required /></div>
            <div class="field"><label>Nazwisko</label><input name="nazwisko" required /></div>
            <div class="field"><label>Rola</label><select name="id_roli">${roles.map((r) => `<option value="${r.id_roli}">${esc(r.nazwa_roli)}</option>`).join("")}</select></div>
            <div class="field"><label>ID lotniska</label><input name="id_lotniska" type="number" min="1" value="1" /></div>
            <div class="field"><label>Stanowisko</label><input name="stanowisko" placeholder="np. Dyspozytor lotow" /></div>
          </div>
          <button class="btn btn-primary" type="submit">Utworz konto</button>
        </form>`
      );
      document.getElementById("new-user-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
          await API.request("/api/v1/users", {
            method: "POST",
            body: {
              email: fd.get("email"),
              password: fd.get("password"),
              imie: fd.get("imie"),
              nazwisko: fd.get("nazwisko"),
              id_roli: Number(fd.get("id_roli")),
              id_lotniska: fd.get("id_lotniska") ? Number(fd.get("id_lotniska")) : 1,
              stanowisko: fd.get("stanowisko") || null,
              aktywny: true,
            },
          });
          document.getElementById("app-dialog").close();
          toast("Utworzono konto uzytkownika.", "success");
          await renderAdmin(el);
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });

    el.querySelectorAll("[data-uedit]").forEach((b) => {
      b.addEventListener("click", () => {
        const u = users.find((item) => String(item.id_uzytkownika) === b.dataset.uedit);
        if (!u) return;
        openDialog(
          `Edycja konta: ${u.email}`,
          `<form id="edit-user-form">
            <div class="form-grid">
              <div class="field"><label>Imie</label><input name="imie" required value="${esc(u.imie)}" /></div>
              <div class="field"><label>Nazwisko</label><input name="nazwisko" required value="${esc(u.nazwisko)}" /></div>
              <div class="field"><label>Rola</label><select name="id_roli">${roles.map((r) => `<option value="${r.id_roli}" ${r.id_roli === u.id_roli ? "selected" : ""}>${esc(r.nazwa_roli)}</option>`).join("")}</select></div>
              <div class="field"><label>ID lotniska</label><input name="id_lotniska" type="number" min="1" value="${u.id_lotniska || ""}" /></div>
              <div class="field"><label>Stanowisko</label><input name="stanowisko" value="${esc(u.stanowisko || "")}" /></div>
              <div class="field"><label>Nowe haslo (opcjonalnie)</label><input name="password" type="password" /></div>
            </div>
            <button class="btn btn-primary" type="submit">Zapisz zmiany</button>
          </form>`
        );
        document.getElementById("edit-user-form").addEventListener("submit", async (e) => {
          e.preventDefault();
          const fd = new FormData(e.target);
          const body = {
            imie: fd.get("imie"),
            nazwisko: fd.get("nazwisko"),
            id_roli: Number(fd.get("id_roli")),
            id_lotniska: fd.get("id_lotniska") ? Number(fd.get("id_lotniska")) : null,
            stanowisko: fd.get("stanowisko") || null,
          };
          if (fd.get("password")) body.password = fd.get("password");
          try {
            await API.request(`/api/v1/users/${u.id_uzytkownika}`, { method: "PATCH", body });
            document.getElementById("app-dialog").close();
            toast("Zaktualizowano konto uzytkownika.", "success");
            await renderAdmin(el);
          } catch (err) {
            toast(err.message, "error");
          }
        });
      });
    });

    el.querySelectorAll("[data-utoggle]").forEach((b) => {
      b.addEventListener("click", async () => {
        const uid = b.dataset.utoggle;
        const currentlyActive = b.dataset.uactive === "1";
        try {
          await API.request(`/api/v1/users/${uid}`, {
            method: "PATCH",
            body: { aktywny: !currentlyActive },
          });
          toast(`Konto #${uid} ${currentlyActive ? "dezaktywowano" : "aktywowano"}.`, "success");
          await renderAdmin(el);
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });
  }

  /* ================= EVENTS ================= */
  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = document.getElementById("login-email").value.trim();
    const password = document.getElementById("login-password").value;
    try {
      const res = await API.request("/api/v1/auth/login", {
        method: "POST",
        body: { email, password },
      });
      API.setSession(res.access_token, res.user, res.permissions);
      currentUser = res.user;
      toast(`Witaj, ${res.user.imie}! Zalogowano jako ${res.user.nazwa_roli}.`, "success");
      showApp();
    } catch (err) {
      toast(err.message, "error");
    }
  });

  document.querySelectorAll(".demo-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.getElementById("login-email").value = chip.dataset.email;
      document.getElementById("login-password").value = chip.dataset.pass;
    });
  });

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  document.getElementById("btn-refresh").addEventListener("click", () => switchTab(currentTab));

  document.getElementById("btn-logout").addEventListener("click", async () => {
    try { await API.request("/api/v1/auth/logout", { method: "POST" }); } catch {}
    API.clearSession();
    currentUser = null;
    showLogin();
  });

  document.getElementById("btn-account").addEventListener("click", () => {
    openDialog(
      "Ustawienia konta",
      `<form id="acc-form">
        <div class="form-grid">
          <div class="field"><label>Imie</label><input name="imie" value="${esc(currentUser.imie)}" required /></div>
          <div class="field"><label>Nazwisko</label><input name="nazwisko" value="${esc(currentUser.nazwisko)}" required /></div>
          <div class="field"><label>Stanowisko</label><input name="stanowisko" value="${esc(currentUser.stanowisko || "")}" /></div>
        </div>
        <div class="form-grid">
          <div class="field"><label>Obecne haslo (przy zmianie)</label><input name="obecne_haslo" type="password" /></div>
          <div class="field"><label>Nowe haslo</label><input name="nowe_haslo" type="password" /></div>
        </div>
        <button class="btn btn-primary" type="submit">Zapisz zmiany</button>
      </form>`
    );
    document.getElementById("acc-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const body = { imie: fd.get("imie"), nazwisko: fd.get("nazwisko"), stanowisko: fd.get("stanowisko") || null };
      if (fd.get("nowe_haslo")) {
        body.obecne_haslo = fd.get("obecne_haslo");
        body.nowe_haslo = fd.get("nowe_haslo");
      }
      try {
        const updated = await API.request("/api/v1/auth/me", { method: "PATCH", body });
        currentUser = updated;
        localStorage.setItem("af_user", JSON.stringify(updated));
        updateSidebar();
        document.getElementById("app-dialog").close();
        toast("Zapisano ustawienia konta.", "success");
      } catch (err) {
        toast(err.message, "error");
      }
    });
  });

  window.addEventListener("af:unauthorized", () => {
    currentUser = null;
    showLogin();
    toast("Sesja wygasla. Zaloguj sie ponownie.", "warning");
  });

  // Boot
  const stored = API.getStoredUser();
  if (API.getToken() && stored) {
    currentUser = stored;
    showApp();
  } else {
    showLogin();
  }
})();
