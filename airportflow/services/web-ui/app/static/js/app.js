/* Logika SPA AirportFlow Web UI */
(function () {
  let currentUser = null;
  let currentTab = "dashboard";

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

  function badgeClass(status) {
    const s = String(status || "").toUpperCase();
    if (["AKTYWNY", "AKTYWNA", "AKTYWNE", "WOLNE", "DOSTEPNY", "ZAKONCZONE", "ZAKONCZONY", "WYLADOWAL", "POTWIERDZONA", "INFO", "HEALTHY", "OK"].includes(s)) return "badge-ok";
    if (["BOARDING", "ODPRAWA", "W_LOCIE", "W_TRAKCIE", "PRZYPISANE", "PLANOWANY", "ZAPLANOWANY", "ZAPLANOWANA", "W_UZYCIU"].includes(s)) return "badge-info";
    if (["OPOZNIONY", "KONSERWACJA", "SERWIS", "WARNING", "WYSOKI", "SREDNIE", "OCZEKUJACA", "WSTRZYMANE"].includes(s)) return "badge-warn";
    if (["ODWOLANY", "AWARIA", "WYLACZONY", "WYLACZONA", "WYLACZONE", "ERROR", "KRYTYCZNY", "ANULOWANA", "ANULOWANE", "WYSOKIE"].includes(s)) return "badge-danger";
    return "badge-neutral";
  }

  function badge(status) {
    return `<span class="badge ${badgeClass(status)}">${esc(status)}</span>`;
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
    setHeader("Dashboard operacyjny i KPI", "Dane agregowane na zywo ze wszystkich kontenerow mikroserwisow");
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

    const airlineRows = (d.aktywnosc_linii || []).map((a) => `
      <tr>
        <td><strong>${esc(a.linia_kod)}</strong> · ${esc(a.linia_nazwa)}</td>
        <td>${a.liczba_lotow} (${a.udzial_procent}%)</td>
        <td>${a.liczba_pasazerow}</td>
        <td>${a.srednie_opoznienie_min} min</td>
        <td>${a.punktualnosc_otp_proc}%</td>
        <td><strong style="color:#38bdf8">${a.wspolczynnik_aktywnosci}</strong></td>
      </tr>
    `).join("");

    const forecastRows = (d.prognoza_pasazerow || []).map((f) => `
      <tr>
        <td><strong>${esc(f.godzina)}</strong></td>
        <td>${f.liczba_operacji}</td>
        <td>${f.prognozowani_pasazerowie}</td>
        <td>${f.rekomendowane_bramki}</td>
        <td>${f.rekomendowany_personel} os.</td>
        <td>${badge(f.poziom_obciazenia)}</td>
      </tr>
    `).join("");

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
          <div class="kpi-sub">Pasazerowie: ${d.pasazerowie_lacznie}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Zadania operacyjne</div>
          <div class="kpi-value">${d.zadania_lacznie}</div>
          <div class="kpi-sub">Aktywne przydzialy infra: ${d.przydzialy_aktywne}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Bramki / Stanowiska</div>
          <div class="kpi-value">${d.bramki_dostepne}/${d.bramki_lacznie}</div>
          <div class="kpi-sub">Wolne stanowiska: ${d.stanowiska_wolne}/${d.stanowiska_lacznie}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Sprzet naziemny (GSE)</div>
          <div class="kpi-value">${d.zasoby_dostepne}/${d.zasoby_lacznie}</div>
          <div class="kpi-sub">Aktywne rezerwacje: ${d.rezerwacje_aktywne}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Audyt i czas agregacji</div>
          <div class="kpi-value">${d.zdarzenia_audytowe_lacznie}</div>
          <div class="kpi-sub">Alerty: ${d.ostrzezenia_i_bledy} · ${d.czas_agregacji_ms} ms</div>
        </div>
      </div>

      <div class="grid-2">
        <div class="panel">
          <div class="panel-header"><h3>Loty wedlug statusu</h3></div>
          <div id="chart-flights"></div>
        </div>
        <div class="panel">
          <div class="panel-header"><h3>Prognoza naplywu pasazerow (okna godzinowe)</h3></div>
          <div id="chart-forecast"></div>
        </div>
      </div>

      <div class="grid-2">
        <div class="panel">
          <div class="panel-header"><h3>Wspolczynniki aktywnosci linii lotniczych</h3></div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Linia</th><th>Loty (udzial)</th><th>Pasazerowie</th><th>Sr. opozn.</th><th>OTP</th><th>Indeks</th></tr></thead>
              <tbody>${airlineRows}</tbody>
            </table>
          </div>
        </div>
        <div class="panel">
          <div class="panel-header"><h3>Planowanie zasobow na podstawie prognozy</h3></div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Godzina</th><th>Operacje</th><th>Pasazerowie</th><th>Bramki</th><th>Personel</th><th>Obciazenie</th></tr></thead>
              <tbody>${forecastRows}</tbody>
            </table>
          </div>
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
    Charts.renderBarChart(
      "chart-forecast",
      (d.prognoza_pasazerow || []).map((f) => ({
        label: f.godzina,
        value: f.prognozowani_pasazerowie,
        color: f.poziom_obciazenia === "WYSOKIE" ? "#ef4444" : f.poziom_obciazenia === "SREDNIE" ? "#f59e0b" : "#22c55e",
      })),
      { unit: " os." }
    );
  }

  /* ================= FLIGHTS ================= */
  async function renderFlights(el) {
    setHeader("Loty i flota", "Rejestr lotow, linii lotniczych, samolotow oraz historia zmian statusow (FR-05..FR-07)");
    const [flights, airlines, aircraft] = await Promise.all([
      API.request("/api/v1/flights"),
      API.request("/api/v1/airlines"),
      API.request("/api/v1/aircraft"),
    ]);

    const canWrite = hasRole("ADMIN", "MANAGER", "OPERATOR");
    const rows = flights.map((f) => `
      <tr>
        <td><strong>${esc(f.numer_lotu)}</strong><div style="font-size:11px;color:#93a4bf">ID ${f.id_lotu} · ${esc(f.typ_operacji)}</div></td>
        <td>${esc(f.linia_nazwa)} (${esc(f.linia_kod)})</td>
        <td>${esc(f.samolot_reg)}<div style="font-size:11px;color:#93a4bf">${esc(f.samolot_model)} (kat. ${esc(f.samolot_kategoria_icao)})</div></td>
        <td>${fmtDt(f.planowany_wylot)}<div style="font-size:11px;color:#93a4bf">→ ${fmtDt(f.planowany_przylot)}</div></td>
        <td>${badge(f.status)}</td>
        <td>${f.minuty_opoznienia > 0 ? `<span style="color:#fcd34d">+${f.minuty_opoznienia} min ${esc(f.kod_opoznienia || "")}</span>` : "0 min"}</td>
        <td>${f.liczba_pasazerow}/${f.liczba_miejsc}</td>
        <td>
          <div class="actions-row">
            <button class="btn btn-secondary btn-sm" data-hist="${f.id_lotu}" data-num="${esc(f.numer_lotu)}">Historia</button>
            ${canWrite ? `<button class="btn btn-primary btn-sm" data-fstatus="${f.id_lotu}" data-num="${esc(f.numer_lotu)}" data-cur="${esc(f.status)}">Status</button>` : ""}
          </div>
        </td>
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
        <div class="field" style="max-width:320px;">
          <input id="flight-search" placeholder="Szukaj po numerze lotu, linii lub rejestracji..." />
        </div>
        <div class="table-wrap">
          <table id="flights-table">
            <thead><tr><th>Lot</th><th>Linia</th><th>Samolot</th><th>Planowane czasy</th><th>Status</th><th>Opoznienie</th><th>Pasazerowie</th><th>Akcje</th></tr></thead>
            <tbody>${rows}</tbody>
          </table>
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
            <td>${fmtDt(h.utworzono_at)}</td>
            <td>${esc(h.typ_zdarzenia)}</td>
            <td>${esc(h.wartosc_stara || "—")} → <strong>${esc(h.wartosc_nowa || "—")}</strong></td>
            <td>${esc(h.powod || "")}</td>
          </tr>
        `).join("");
        openDialog(
          `Historia zdarzen lotu ${b.dataset.num}`,
          `<div class="table-wrap"><table><thead><tr><th>Czas</th><th>Typ</th><th>Zmiana</th><th>Powod</th></tr></thead><tbody>${body}</tbody></table></div>`
        );
      });
    });

    el.querySelectorAll("[data-fstatus]").forEach((b) => {
      b.addEventListener("click", () => {
        openDialog(
          `Zmiana statusu lotu ${b.dataset.num}`,
          `<form id="fstatus-form">
            <div class="field"><label>Nowy status</label>
              <select name="status">
                ${["ZAPLANOWANY","ODPRAWA","BOARDING","OPOZNIONY","W_LOCIE","WYLADOWAL","ZAKONCZONY","ODWOLANY"].map((s) => `<option ${s === b.dataset.cur ? "selected" : ""}>${s}</option>`).join("")}
              </select>
            </div>
            <div class="form-grid">
              <div class="field"><label>Opoznienie (min)</label><input name="minuty_opoznienia" type="number" min="0" value="0" /></div>
              <div class="field"><label>Kod opozn. (np. WX, TECH, ATC)</label><input name="kod_opoznienia" /></div>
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
                minuty_opoznienia: Number(fd.get("minuty_opoznienia") || 0),
                kod_opoznienia: fd.get("kod_opoznienia") || null,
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
        openDialog(
          "Dodaj nowy lot",
          `<form id="new-flight-form">
            <div class="form-grid">
              <div class="field"><label>Numer lotu</label><input name="numer_lotu" required placeholder="np. LO555" /></div>
              <div class="field"><label>Typ operacji</label><select name="typ_operacji"><option>ODLOT</option><option>PRZYLOT</option></select></div>
              <div class="field"><label>Linia lotnicza</label><select name="id_linii">${airlines.map((a) => `<option value="${a.id_linii}">${esc(a.kod_iata)} - ${esc(a.nazwa)}</option>`).join("")}</select></div>
              <div class="field"><label>Samolot</label><select name="id_samolotu">${aircraft.map((a) => `<option value="${a.id_samolotu}">${esc(a.nr_rejestracyjny)} (${esc(a.model)}, ${a.liczba_miejsc} m.)</option>`).join("")}</select></div>
              <div class="field"><label>Planowany wylot</label><input name="planowany_wylot" type="datetime-local" required value="${toLocalInput(dep)}" /></div>
              <div class="field"><label>Planowany przylot</label><input name="planowany_przylot" type="datetime-local" required value="${toLocalInput(arr)}" /></div>
              <div class="field"><label>Liczba pasazerow</label><input name="liczba_pasazerow" type="number" min="0" value="140" /></div>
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
                typ_operacji: fd.get("typ_operacji"),
                id_linii: Number(fd.get("id_linii")),
                id_samolotu: Number(fd.get("id_samolotu")),
                id_lotniska_wylotu: fd.get("typ_operacji") === "ODLOT" ? 1 : 4,
                id_lotniska_przylotu: fd.get("typ_operacji") === "ODLOT" ? 4 : 1,
                planowany_wylot: fd.get("planowany_wylot"),
                planowany_przylot: fd.get("planowany_przylot"),
                liczba_pasazerow: Number(fd.get("liczba_pasazerow")),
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
  }

  /* ================= INFRASTRUCTURE ================= */
  async function renderInfra(el) {
    setHeader("Infrastruktura lotniska", "Pasy startowe, stanowiska postojowe oraz bramki (FR-08)");
    const [runways, stands, gates] = await Promise.all([
      API.request("/api/v1/runways"),
      API.request("/api/v1/stands"),
      API.request("/api/v1/gates"),
    ]);

    el.innerHTML = `
      <div class="grid-2">
        <div class="panel">
          <div class="panel-header"><h3>Pasy startowe (${runways.length})</h3></div>
          <table><thead><tr><th>Oznaczenie</th><th>Wymiary</th><th>Status</th></tr></thead>
          <tbody>${runways.map((r) => `<tr><td><strong>${esc(r.oznaczenie)}</strong></td><td>${r.dlugosc_m} × ${r.szerokosc_m} m</td><td>${badge(r.status)}</td></tr>`).join("")}</tbody></table>
        </div>
        <div class="panel">
          <div class="panel-header"><h3>Bramki (${gates.length})</h3></div>
          <table><thead><tr><th>Terminal / Nr</th><th>Stanowisko</th><th>Status</th></tr></thead>
          <tbody>${gates.map((g) => `<tr><td><strong>${esc(g.terminal)} · ${esc(g.numer)}</strong></td><td>${g.id_stanowiska ? "S" + g.id_stanowiska : "Bus/Remote"}</td><td>${badge(g.status)}</td></tr>`).join("")}</tbody></table>
        </div>
      </div>
      <div class="panel">
        <div class="panel-header"><h3>Stanowiska postojowe (${stands.length})</h3></div>
        <table><thead><tr><th>ID</th><th>Numer</th><th>Max kat. ICAO</th><th>Rekaw</th><th>Status</th></tr></thead>
        <tbody>${stands.map((s) => `<tr><td>${s.id_stanowiska}</td><td><strong>${esc(s.numer)}</strong></td><td>${esc(s.max_kategoria_icao)}</td><td>${s.czy_rekaw ? "Tak" : "Nie"}</td><td>${badge(s.status)}</td></tr>`).join("")}</tbody></table>
      </div>
    `;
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
    const canWrite = hasRole("ADMIN", "MANAGER", "OPERATOR");

    const rows = allocs.map((a) => `
      <tr>
        <td>#${a.id_przydzialu}</td>
        <td><strong>${esc(flightMap[a.id_lotu] || "Lot #" + a.id_lotu)}</strong> (${esc(a.typ_operacji)})</td>
        <td>Pas: ${a.id_pasa || "—"} | Stan: ${a.id_stanowiska || "—"} | Bramka: ${a.id_bramki || "—"}</td>
        <td>${fmtDt(a.czas_od)} → ${fmtDt(a.czas_do)}</td>
        <td>${badge(a.status)}</td>
        <td>${esc(a.uwagi || "")}</td>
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
          <div class="field"><label>Stanowisko</label><select name="id_stanowiska"><option value="">— brak —</option>${stands.map((s) => `<option value="${s.id_stanowiska}">${esc(s.numer)} max ${esc(s.max_kategoria_icao)} (${esc(s.status)})</option>`).join("")}</select></div>
          <div class="field"><label>Bramka</label><select name="id_bramki"><option value="">— brak —</option>${gates.map((g) => `<option value="${g.id_bramki}">${esc(g.numer)} (${esc(g.status)})</option>`).join("")}</select></div>
          <div class="field"><label>Od</label><input name="czas_od" type="datetime-local" required value="${toLocalInput(new Date())}" /></div>
          <div class="field"><label>Do</label><input name="czas_do" type="datetime-local" required value="${toLocalInput(new Date(Date.now() + 3600000))}" /></div>
          <div class="field" style="display:flex;align-items:flex-end;"><button type="submit" class="btn btn-primary" style="width:100%;">Przydziel</button></div>
        </form>
      </div>` : ""}
      <div class="panel">
        <div class="panel-header"><h3>Aktywne i planowane przydzialy (${allocs.length})</h3></div>
        <div class="table-wrap">
          <table><thead><tr><th>ID</th><th>Lot</th><th>Zasoby</th><th>Okno czasowe</th><th>Status</th><th>Uwagi</th></tr></thead><tbody>${rows}</tbody></table>
        </div>
      </div>
    `;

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
    const canCreate = hasRole("ADMIN", "MANAGER", "PLANNER", "OPERATOR");

    const rows = tasks.map((t) => `
      <tr>
        <td>#${t.id_zadania}</td>
        <td><strong>${esc(t.tytul)}</strong><div style="font-size:11px;color:#93a4bf">${esc(t.typ)} ${t.id_lotu ? "· Lot #" + t.id_lotu : "· Ogolnolotniskowe"}</div></td>
        <td>${badge(t.priorytet)}</td>
        <td>${fmtDt(t.planowane_rozpoczecie)} → ${fmtDt(t.planowane_zakonczenie)}</td>
        <td>${badge(t.status)}</td>
        <td>
          <div class="actions-row">
            ${t.status !== "W_TRAKCIE" && t.status !== "ZAKONCZONE" ? `<button class="btn btn-secondary btn-sm" data-tstat="${t.id_zadania}" data-val="W_TRAKCIE">Start</button>` : ""}
            ${t.status !== "ZAKONCZONE" ? `<button class="btn btn-primary btn-sm" data-tstat="${t.id_zadania}" data-val="ZAKONCZONE">Zakoncz</button>` : ""}
          </div>
        </td>
      </tr>
    `).join("");

    el.innerHTML = `
      ${canCreate ? `
      <div class="panel">
        <div class="panel-header"><h3>Nowe zadanie operacyjne</h3></div>
        <form id="task-form" class="form-grid">
          <div class="field"><label>Tytul</label><input name="tytul" required placeholder="np. Tankowanie LO3911" /></div>
          <div class="field"><label>Typ</label><input name="typ" required value="OBSLUGA_NAZIEMNA" /></div>
          <div class="field"><label>Priorytet</label><select name="priorytet"><option>NISKI</option><option selected>SREDNI</option><option>WYSOKI</option><option>KRYTYCZNY</option></select></div>
          <div class="field"><label>ID lotu (opcjonalnie)</label><input name="id_lotu" type="number" min="1" /></div>
          <div class="field"><label>Start</label><input name="planowane_rozpoczecie" type="datetime-local" required value="${toLocalInput(new Date())}" /></div>
          <div class="field"><label>Koniec</label><input name="planowane_zakonczenie" type="datetime-local" required value="${toLocalInput(new Date(Date.now() + 3600000))}" /></div>
          <div class="field" style="display:flex;align-items:flex-end;"><button class="btn btn-primary" type="submit" style="width:100%;">Utworz zadanie</button></div>
        </form>
      </div>` : ""}
      <div class="panel">
        <div class="panel-header"><h3>Lista zadan (${tasks.length})</h3></div>
        <div class="table-wrap">
          <table><thead><tr><th>ID</th><th>Zadanie</th><th>Priorytet</th><th>Planowany czas</th><th>Status</th><th>Akcje</th></tr></thead><tbody>${rows}</tbody></table>
        </div>
      </div>
    `;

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
              tytul: fd.get("tytul"),
              typ: fd.get("typ"),
              priorytet: fd.get("priorytet"),
              id_lotu: fd.get("id_lotu") ? Number(fd.get("id_lotu")) : null,
              planowane_rozpoczecie: fd.get("planowane_rozpoczecie"),
              planowane_zakonczenie: fd.get("planowane_zakonczenie"),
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
    const [shifts, assignments] = await Promise.all([
      API.request("/api/v1/shifts"),
      API.request("/api/v1/assignments"),
    ]);

    el.innerHTML = `
      <div class="grid-2">
        <div class="panel">
          <div class="panel-header"><h3>Zmiany robocze (${shifts.length})</h3></div>
          <table><thead><tr><th>Uzytkownik</th><th>Zmiana</th><th>Okno</th><th>Status</th></tr></thead>
          <tbody>${shifts.map((s) => `<tr><td>User #${s.id_uzytkownika}</td><td><strong>${esc(s.nazwa_zmiany)}</strong></td><td>${fmtDt(s.rozpoczecie)} → ${fmtDt(s.zakonczenie)}</td><td>${badge(s.status)}</td></tr>`).join("")}</tbody></table>
        </div>
        <div class="panel">
          <div class="panel-header"><h3>Przypisania do zadan (${assignments.length})</h3></div>
          <table><thead><tr><th>Zadanie</th><th>Uzytkownik</th><th>Rola w zadaniu</th><th>Przypisano</th></tr></thead>
          <tbody>${assignments.map((a) => `<tr><td>Zadanie #${a.id_zadania}</td><td>User #${a.id_uzytkownika}</td><td>${esc(a.rola_w_zadaniu)}</td><td>${fmtDt(a.czas_przydzialu)}</td></tr>`).join("")}</tbody></table>
        </div>
      </div>
    `;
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
      <div class="panel">
        <div class="panel-header"><h3>Nowa rezerwacja sprzetu (kontrola kolizji 409)</h3></div>
        <form id="rez-form" class="form-grid">
          <div class="field"><label>Zasob GSE</label><select name="id_zasobu">${resources.map((r) => `<option value="${r.id_zasobu}">${esc(r.nr_inwentarzowy)} - ${esc(r.nazwa)} (${esc(r.status)})</option>`).join("")}</select></div>
          <div class="field"><label>ID zadania</label><input name="id_zadania" type="number" min="1" required value="1" /></div>
          <div class="field"><label>Od</label><input name="czas_od" type="datetime-local" required value="${toLocalInput(new Date())}" /></div>
          <div class="field"><label>Do</label><input name="czas_do" type="datetime-local" required value="${toLocalInput(new Date(Date.now() + 3600000))}" /></div>
          <div class="field" style="display:flex;align-items:flex-end;"><button type="submit" class="btn btn-primary" style="width:100%;">Zarezerwuj</button></div>
        </form>
      </div>` : ""}
      <div class="grid-2">
        <div class="panel">
          <div class="panel-header"><h3>Flota sprzetu GSE (${resources.length})</h3></div>
          <table><thead><tr><th>Nr inw.</th><th>Nazwa</th><th>Typ</th><th>Przeglad</th><th>Status</th></tr></thead>
          <tbody>${resources.map((r) => `<tr><td><strong>${esc(r.nr_inwentarzowy)}</strong></td><td>${esc(r.nazwa)}</td><td>${esc(r.typ)}</td><td>${esc(r.data_przegladu || "—")}</td><td>${badge(r.status)}</td></tr>`).join("")}</tbody></table>
        </div>
        <div class="panel">
          <div class="panel-header"><h3>Rezerwacje (${reservations.length})</h3></div>
          <table><thead><tr><th>ID</th><th>Zasob</th><th>Zadanie</th><th>Okno</th><th>Status</th></tr></thead>
          <tbody>${reservations.map((r) => `<tr><td>#${r.id_rezerwacji}</td><td>${esc(resMap[r.id_zasobu] || r.id_zasobu)}</td><td>#${r.id_zadania}</td><td>${fmtDt(r.czas_od)} → ${fmtDt(r.czas_do)}</td><td>${badge(r.status)}</td></tr>`).join("")}</tbody></table>
        </div>
      </div>
    `;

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
    setHeader("Centralny rejestr audytowy i logi", "Zdarzenia domenowe ze zmaskowanymi danymi wrazliwymi (FR-19, FR-21, R-12)");
    const events = await API.request("/api/v1/audit/events?limit=100");
    el.innerHTML = `
      <div class="panel">
        <div class="table-wrap">
          <table>
            <thead><tr><th>Czas</th><th>Poziom</th><th>Serwis</th><th>Typ zdarzenia</th><th>Aktor</th><th>Podsumowanie</th></tr></thead>
            <tbody>${events.map((e) => `
              <tr>
                <td style="white-space:nowrap;">${fmtDt(e.utworzono_at)}</td>
                <td>${badge(e.poziom)}</td>
                <td><code>${esc(e.zrodlo_serwisu)}</code></td>
                <td>${esc(e.typ_zdarzenia)}</td>
                <td>${esc(e.email_aktora || "system")}<div style="font-size:11px;color:#93a4bf">${esc(e.rola_aktora || "")}</div></td>
                <td>${esc(e.podsumowanie)}</td>
              </tr>
            `).join("")}</tbody>
          </table>
        </div>
      </div>
    `;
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
        <div class="panel-header"><h3>Uzytkownicy (${users.length})</h3></div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>ID</th><th>Imie i nazwisko</th><th>Email</th><th>Rola</th><th>Stanowisko</th><th>Status</th></tr></thead>
            <tbody>${users.map((u) => `
              <tr>
                <td>${u.id_uzytkownika}</td>
                <td><strong>${esc(u.imie)} ${esc(u.nazwisko)}</strong></td>
                <td>${esc(u.email)}</td>
                <td>${badge(u.nazwa_roli)}</td>
                <td>${esc(u.stanowisko || "—")}</td>
                <td>${u.aktywny ? badge("AKTYWNY") : badge("WYLACZONY")}</td>
              </tr>
            `).join("")}</tbody>
          </table>
        </div>
      </div>
      <div class="panel">
        <div class="panel-header"><h3>Role systemowe</h3></div>
        <table><thead><tr><th>Rola</th><th>Poziom</th><th>Opis</th></tr></thead>
        <tbody>${roles.map((r) => `<tr><td>${badge(r.nazwa)}</td><td>${r.poziom_uprawnien}</td><td>${esc(r.opis)}</td></tr>`).join("")}</tbody></table>
      </div>
    `;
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
          <div class="field"><label>Telefon</label><input name="telefon" value="${esc(currentUser.telefon || "")}" /></div>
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
      const body = { imie: fd.get("imie"), nazwisko: fd.get("nazwisko"), telefon: fd.get("telefon") };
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
