const state = {
  data: null,
  view: "commitments",
  selectedCommitmentId: null,
  selectedAgencyName: null,
  modalOpen: false,
  modalType: "commitment",
  modalHistory: [],
  mentions: { data: null, measure: "proposals", adjust: false, open: {}, query: "", selected: null, hits: {} },
  filters: {
    query: "",
    includeFullText: false,
    years: [],
    agency: "all",
    theme: "all",
    commitmentType: "all",
  },
  sorts: {
    commitments: { key: "year", dir: "desc" },
    agencies: { key: "name", dir: "asc" },
    themes: { key: "label", dir: "asc" },
    agencyCommitments: { key: "year", dir: "desc" },
  },
};

const AGENCY_LABELS = {
  "DOH": "Department of Health (DOH)",
  "OMH": "Office of Mental Health (OMH)",
  "DFS": "Department of Financial Services (DFS)",
  "DOT": "Department of Transportation (DOT)",
  "MTA": "Metropolitan Transportation Authority (MTA)",
  "DCJS": "Division of Criminal Justice Services (DCJS)",
  "DOCCS": "Department of Corrections and Community Supervision (DOCCS)",
  "HCR": "Homes and Community Renewal (HCR)",
  "OCFS": "Office of Children and Family Services (OCFS)",
  "SED": "State Education Department (SED)",
  "SUNY": "State University of New York (SUNY)",
  "CUNY": "City University of New York (CUNY)",
  "DEC": "Department of Environmental Conservation (DEC)",
  "DOL": "Department of Labor (DOL)",
  "OASAS": "Office of Addiction Services and Supports (OASAS)",
  "DMV": "Department of Motor Vehicles (DMV)",
  "OTDA": "Office of Temporary and Disability Assistance (OTDA)",
  "NYSERDA": "New York State Energy Research and Development Authority (NYSERDA)",
  "ONA": "Office for New Americans (ONA)",
  "Empire State Development": "Empire State Development (ESD)",
  "Agriculture & Markets": "Department of Agriculture and Markets",
  "NYS Office for the Aging": "New York State Office for the Aging",
  "Public Service Commission / DPS": "Public Service Commission / Department of Public Service",
  "New York State Police": "New York State Police",
  "Division of Homeland Security and Emergency Services": "Division of Homeland Security and Emergency Services (DHSES)",
  "Office for the Prevention of Domestic Violence": "Office for the Prevention of Domestic Violence (OPDV)",
  "Department of Taxation and Finance": "Department of Taxation and Finance",
  "NYPA": "New York Power Authority (NYPA)",
  "DASNY": "Dormitory Authority of the State of New York (DASNY)",
  "Office of Information Technology Services": "Office of Information Technology Services (ITS)",
  "Office of General Services": "Office of General Services (OGS)",
  "Office for People With Developmental Disabilities": "Office for People With Developmental Disabilities (OPWDD)",
  "Office of Parks, Recreation and Historic Preservation": "Office of Parks, Recreation and Historic Preservation (State Parks)",
};

// How a commitment's lead agency was arrived at. "inferred" means the proposal names no agency and the lead is a
// guess from its chapter or the subject of its title.
function renderAgencyBasis(item) {
  if (!item.lead_agencies.length || !item.lead_agency_basis) return "";
  const detail = item.lead_agency_basis_detail || "";
  if (item.lead_agency_basis === "named") {
    return `<div class="basis-note">${escapeHtml(detail ? detail.charAt(0).toUpperCase() + detail.slice(1) : "Named in the proposal")}</div>`;
  }
  if (item.lead_agency_basis === "inferred") {
    return `<div class="basis-note is-guess">Inferred, not named in the proposal. Based on the ${escapeHtml(detail || "chapter")}.</div>`;
  }
  return `<div class="basis-note">Assigned by hand</div>`;
}

const sidebarEl = document.getElementById("sidebar");
const contentEl = document.getElementById("content");
const detailEl = document.getElementById("detail-panel");
const headerStatsEl = document.getElementById("header-stats");
const siteNoteEl = document.getElementById("site-note");
const modalShellEl = document.getElementById("modal-shell");
const modalCloseEl = document.getElementById("modal-close");

document.querySelectorAll(".nav-link").forEach((button) => {
  button.addEventListener("click", () => {
    syncNav(button.dataset.view);
    state.view = button.dataset.view;
    updateUrl();
    render();
  });
});

modalCloseEl.addEventListener("click", closeModal);
modalShellEl.addEventListener("click", (event) => {
  if (event.target.dataset.closeModal === "true") {
    closeModal();
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Backspace" && state.modalOpen && state.modalHistory.length) {
    const target = event.target;
    const typing =
      target instanceof HTMLInputElement ||
      target instanceof HTMLTextAreaElement ||
      target?.isContentEditable;
    if (!typing) {
      event.preventDefault();
      goBackModal();
    }
  }
  if (event.key === "Escape" && state.modalOpen) {
    closeModal();
  }
});

async function init() {
  const response = await fetch("./data/site-data.json");
  state.data = await response.json();
  const initialId = new URLSearchParams(window.location.search).get("commitment");
  const linkedCommitment = state.data.commitments.find((item) => item.id === initialId);
  state.selectedCommitmentId = linkedCommitment?.id || state.data.commitments[0]?.id || null;
  if (linkedCommitment) {
    state.modalType = "commitment";
    state.modalOpen = true;
  }
  state.selectedAgencyName = state.data.agencies[0]?.name || null;
  // Older links used ?view= and ?commitment=; they still open the right place and are rewritten as a hash.
  const initialView = new URLSearchParams(window.location.search).get("view");
  if (VIEWS.includes(initialView)) state.view = initialView;
  applyHash();
  syncNav(state.view);
  updateUrl();
  renderHeaderStats();
  renderSiteNote();
  render();
}

function renderHeaderStats() {
  headerStatsEl.innerHTML = "";
}

function renderSiteNote() {
  const meta = state.data.meta;
  siteNoteEl.innerHTML = `
    <span>Last updated</span>
    <strong>${escapeHtml(meta.generated_at_label || "")}</strong>
  `;
}

function render() {
  renderSidebar();
  renderContent();
  renderDetail();
  renderModalState();
}

function renderSidebar() {
  if (state.view === "mentions") {
    renderMentionsSidebar();
    return;
  }
  const years = [...new Set(state.data.commitments.map((item) => item.year))].sort();
  const agencies = state.data.agencies.map((item) => item.name);
  const themes = state.data.themes.map((item) => item.label);

  sidebarEl.innerHTML = `
    <div class="filter-group">
      <label for="query">Search by keyword</label>
      <div class="search-row">
        <input id="query" type="search" value="${escapeHtml(state.filters.query)}" placeholder="">
        <label class="inline-check">
          <input id="include-fulltext" type="checkbox" ${state.filters.includeFullText ? "checked" : ""}>
          <span>Include full text</span>
        </label>
      </div>
    </div>
    <div class="filter-group">
      <label>Years</label>
      <div class="checkbox-row">
        ${years.map((year) => `
          <label class="year-check">
            <input type="checkbox" data-year-check="${year}" ${state.filters.years.includes(String(year)) ? "checked" : ""}>
            <span>'${String(year).slice(-2)}</span>
          </label>
        `).join("")}
      </div>
    </div>
    <div class="filter-group">
      <label for="agency-filter">Agency</label>
      <select id="agency-filter">
        <option value="all">All agencies</option>
        ${agencies.map((agency) => `<option value="${escapeAttr(agency)}" ${agency === state.filters.agency ? "selected" : ""}>${escapeHtml(formatAgencyLabel(agency))}</option>`).join("")}
      </select>
    </div>
    <div class="filter-group">
      <label for="theme-filter">Theme</label>
      <select id="theme-filter">
        <option value="all">All themes</option>
        ${themes.map((theme) => `<option value="${escapeAttr(theme)}" ${theme === state.filters.theme ? "selected" : ""}>${escapeHtml(theme)}</option>`).join("")}
      </select>
    </div>
    <div class="utility-row">
      <button class="utility-button" id="reset-filters">Reset</button>
    </div>
  `;

  bindSidebarEvents();
}

function bindSidebarEvents() {
  sidebarEl.querySelector("#query").addEventListener("input", (event) => {
    state.filters.query = event.target.value;
    renderWithPreservedQuery(event.target);
  });
  sidebarEl.querySelector("#include-fulltext").addEventListener("change", (event) => {
    state.filters.includeFullText = event.target.checked;
    render();
  });
  sidebarEl.querySelectorAll("[data-year-check]").forEach((checkbox) => {
    checkbox.addEventListener("change", (event) => {
      const year = event.target.dataset.yearCheck;
      state.filters.years = event.target.checked
        ? [...new Set([...state.filters.years, year])].sort()
        : state.filters.years.filter((item) => item !== year);
      render();
    });
  });
  sidebarEl.querySelector("#agency-filter").addEventListener("change", (event) => {
    state.filters.agency = event.target.value;
    render();
  });
  sidebarEl.querySelector("#theme-filter").addEventListener("change", (event) => {
    state.filters.theme = event.target.value;
    render();
  });
  sidebarEl.querySelector("#reset-filters").addEventListener("click", () => {
    state.filters = { query: "", includeFullText: false, years: [], agency: "all", theme: "all", commitmentType: "all" };
    render();
  });
}

function renderContent() {
  switch (state.view) {
    case "agencies":
      renderAgenciesView();
      break;
    case "themes":
      renderThemesView();
      break;
    case "mentions":
      renderMentionsView();
      break;
    default:
      renderCommitmentsView();
      break;
  }
}

function renderCommitmentsView() {
  const commitments = sortCommitments(getFilteredCommitments(), state.sorts.commitments);

  contentEl.innerHTML = `
    <div class="view-header">
      <div>
        <h2>Commitments <span class="view-count">${commitments.length}</span></h2>
        <p class="view-note">A lead agency in <span class="is-guess">italics</span> is inferred from the proposal's chapter or subject. The proposal itself names no agency.</p>
      </div>
    </div>
    ${commitments.length ? renderCommitmentTable(commitments) : `<div class="empty-state">No commitments match the current filters.</div>`}
  `;

  contentEl.querySelectorAll("[data-commitment-id]").forEach((row) => {
    row.addEventListener("click", () => openCommitment(row.dataset.commitmentId));
  });
  bindSortControls("commitments");
}

function renderCommitmentTable(commitments) {
  return `
    <div class="dense-table">
      <div class="dense-head dense-row">
        <button class="sort-button" type="button" data-sort-table="commitments" data-sort-key="year">${renderSortLabel("Year", "commitments", "year")}</button>
        <button class="sort-button" type="button" data-sort-table="commitments" data-sort-key="title">${renderSortLabel("Commitment", "commitments", "title")}</button>
        <button class="sort-button" type="button" data-sort-table="commitments" data-sort-key="agency">${renderSortLabel("Lead agency", "commitments", "agency")}</button>
        <button class="sort-button" type="button" data-sort-table="commitments" data-sort-key="theme">${renderSortLabel("Theme", "commitments", "theme")}</button>
        <button class="sort-button" type="button" data-sort-table="commitments" data-sort-key="subgoals">${renderSortLabel("Subgoals", "commitments", "subgoals")}</button>
        <button class="sort-button" type="button" data-sort-table="commitments" data-sort-key="words">${renderSortLabel("Words", "commitments", "words")}</button>
      </div>
      ${commitments.map(renderCommitmentRow).join("")}
    </div>
  `;
}

function renderCommitmentRow(item) {
  const primaryAgency = item.lead_agencies.join(", ") || item.all_agencies.join(", ") || "Not yet identified";
  const inferred = item.lead_agencies.length > 0 && item.lead_agency_basis === "inferred";
  return `
    <button class="dense-row dense-button ${item.id === state.selectedCommitmentId ? "is-selected" : ""}" type="button" data-commitment-id="${item.id}">
      <div>${item.year}</div>
      <div class="dense-title" title="${escapeAttr(item.title)}">${escapeHtml(item.title)}</div>
      <div class="${inferred ? "is-guess" : ""}" title="${escapeAttr(formatAgencyListFull(primaryAgency) + (inferred ? " (inferred, not named in the proposal)" : ""))}">${escapeHtml(formatAgencyListCompact(primaryAgency))}</div>
      <div title="${escapeAttr(item.theme_labels[0] || "")}">${escapeHtml(item.theme_labels[0] || "")}</div>
      <div>${item.subgoals?.length || 0}</div>
      <div>${item.word_count || 0}</div>
    </button>
  `;
}

function renderAgenciesView() {
  const agencies = sortAgencies(state.data.agencies.filter((agency) => {
    const query = state.filters.query.trim().toLowerCase();
    if (!query) return true;
    return agency.name.toLowerCase().includes(query) || agency.top_themes.some((theme) => theme.label.toLowerCase().includes(query));
  }), state.sorts.agencies);

  contentEl.innerHTML = `
    <div class="view-header">
      <div>
        <h2>Agencies <span class="view-count">(inferred)</span></h2>
      </div>
    </div>
    <div class="dense-table dense-table-agencies">
      <div class="dense-head dense-row">
        <button class="sort-button" type="button" data-sort-table="agencies" data-sort-key="name">${renderSortLabel("Agency", "agencies", "name")}</button>
        <button class="sort-button" type="button" data-sort-table="agencies" data-sort-key="count">${renderSortLabel("Commitments", "agencies", "count")}</button>
      </div>
      ${agencies.map((agency) => `
        <button class="dense-row dense-button ${agency.name === state.selectedAgencyName ? "is-selected" : ""}" type="button" data-open-agency="${escapeAttr(agency.name)}">
          <div class="dense-title" title="${escapeAttr(formatAgencyLabel(agency.name))}">${escapeHtml(formatAgencyLabel(agency.name))}</div>
          <div>${agency.commitment_count}</div>
        </button>
      `).join("")}
    </div>
  `;

  contentEl.querySelectorAll("[data-open-agency]").forEach((button) => {
    button.addEventListener("click", () => {
      openAgency(button.dataset.openAgency);
    });
  });
  bindSortControls("agencies");
}

function renderThemesView() {
  const themes = sortThemes(state.data.themes.filter((theme) => {
    const query = state.filters.query.trim().toLowerCase();
    if (!query) return true;
    return theme.label.toLowerCase().includes(query) || theme.top_agencies.some((agency) => agency.name.toLowerCase().includes(query));
  }), state.sorts.themes);

  contentEl.innerHTML = `
    <div class="view-header">
      <div>
        <h2>Themes</h2>
      </div>
    </div>
    <div class="dense-table dense-table-agencies">
      <div class="dense-head dense-row">
        <button class="sort-button" type="button" data-sort-table="themes" data-sort-key="label">${renderSortLabel("Theme", "themes", "label")}</button>
        <button class="sort-button" type="button" data-sort-table="themes" data-sort-key="count">${renderSortLabel("Commitments", "themes", "count")}</button>
      </div>
      ${themes.map((theme) => `
        <button class="dense-row dense-button" type="button" data-open-theme="${escapeAttr(theme.label)}">
          <div class="dense-title" title="${escapeAttr(theme.label)}">${escapeHtml(theme.label)}</div>
          <div>${theme.commitment_count}</div>
        </button>
      `).join("")}
    </div>
  `;

  contentEl.querySelectorAll("[data-open-theme]").forEach((button) => {
    button.addEventListener("click", () => {
      state.filters.theme = button.dataset.openTheme;
      state.view = "commitments";
      syncNav("commitments");
      render();
    });
  });
  bindSortControls("themes");
}

function renderAnalysisView() {
  const analysis = state.data.analysis;
  const years = state.data.years;
  const agencies = state.data.agencies.slice(0, 10);
  const themes = state.data.themes.slice(0, 10);

  contentEl.innerHTML = `
    <div class="view-header">
      <div>
        <h2>Analysis</h2>
      </div>
    </div>
    <div class="analysis-grid">
      <section class="analysis-card">
        <h3 class="section-title">Years</h3>
        <div class="bar-list">
          ${years.map((year) => renderBarRow(String(year.year), year.commitment_count, maxValue(years.map((item) => item.commitment_count)))).join("")}
        </div>
      </section>
      <section class="analysis-card">
        <h3 class="section-title">Top Agencies</h3>
        <div class="bar-list">
          ${agencies.map((agency) => renderBarRow(agency.name, agency.commitment_count, maxValue(agencies.map((item) => item.commitment_count)))).join("")}
        </div>
      </section>
      <section class="analysis-card">
        <h3 class="section-title">Top Themes</h3>
        <div class="bar-list">
          ${themes.map((theme) => renderBarRow(theme.label, theme.commitment_count, maxValue(themes.map((item) => item.commitment_count)))).join("")}
        </div>
      </section>
      <section class="analysis-card">
        <h3 class="section-title">Commitment Types</h3>
        <div class="bar-list">
          ${Object.entries(analysis.type_counts).sort((a, b) => b[1] - a[1]).map(([label, count]) => renderBarRow(formatLabel(label), count, maxValue(Object.values(analysis.type_counts)))).join("")}
        </div>
      </section>
    </div>
  `;
}

function renderBarRow(label, value, max) {
  const width = max ? Math.max(6, Math.round((value / max) * 100)) : 0;
  return `
    <div class="bar-row">
      <div>${escapeHtml(label)}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${width}%"></div></div>
      <div>${value}</div>
    </div>
  `;
}

function renderDetail() {
  if (state.modalType === "mentions") {
    renderMentionsDetail();
    return;
  }
  if (state.modalType === "agency") {
    renderAgencyDetail();
    return;
  }
  const item = state.data.commitments.find((commitment) => commitment.id === state.selectedCommitmentId);
  if (!item) {
    detailEl.innerHTML = `<div class="detail-empty"><p>Select a commitment to inspect its coding, source links, and progress fields.</p></div>`;
    return;
  }
  const sourceSection = item.subsection || item.section_bucket || "";
  const sourceUrl = item.source.url
    ? `${item.source.url}${item.source_page ? `#page=${encodeURIComponent(item.source_page)}` : ""}`
    : "";
  const sourceParts = [
    sourceUrl ? `<a href="${escapeAttr(sourceUrl)}" target="_blank" rel="noreferrer">${escapeHtml(item.source.label)}</a>` : escapeHtml(item.source.label),
    sourceSection ? escapeHtml(sourceSection) : "",
    item.source_page ? `p. ${escapeHtml(item.source_page)}${item.source_page_end && item.source_page_end !== item.source_page ? `-${escapeHtml(item.source_page_end)}` : ""}` : "",
  ].filter(Boolean);

  detailEl.innerHTML = `
    ${renderModalToolbar()}
    <div class="meta-line">
      <span class="meta-pill blue">${item.year}</span>
      <span class="meta-pill">${escapeHtml(item.theme_labels[0] || "Not yet identified")}</span>
    </div>
    <h2 class="detail-title" id="detail-modal-title">Commitment: ${escapeHtml(item.title)} <span class="detail-id">ID#: ${escapeHtml(item.id)}</span></h2>
    ${item.commitment_text ? `<div class="detail-block"><div class="blurb-text">${renderParagraphs(item.commitment_text, item.subgoals || [])}</div></div>` : ""}

    <div class="detail-block">
      <div class="detail-grid">
        <dl>
          <dt>Lead agency</dt>
          <dd>${renderAgencyLinks(item.lead_agencies)}${renderAgencyBasis(item)}</dd>
        </dl>
        <dl>
          <dt>Supporting agencies</dt>
          <dd>${renderAgencyLinks(item.supporting_agencies)}</dd>
        </dl>
        <dl>
          <dt>Theme</dt>
          <dd>${renderBlankableText(item.theme_labels.join(", "))}</dd>
        </dl>
      </div>
    </div>

    ${item.subgoals?.length ? `
    <div class="detail-block">
      <h3>Possible Sub-Goals</h3>
      <ol class="subgoal-list">
        ${item.subgoals.map((goal) => `<li>${escapeHtml(goal)}</li>`).join("")}
      </ol>
    </div>` : ""}

    <div class="detail-block">
      <h3>Progress</h3>
      <div class="line-field"><span class="line-label">Indicator:</span><span>${renderBlankableText(item.indicator)}</span></div>
      <div class="line-field"><span class="line-label">Progress report:</span><span></span></div>
    </div>

    <div class="detail-block">
      <h3>Source</h3>
      <p class="source-line">${sourceParts.map((part) => `<span>${part}</span>`).join(`<span class="source-sep">·</span>`)}</p>
    </div>
  `;

  bindDetailEvents();
}

function renderAgencyDetail() {
  const agency = state.data.agencies.find((item) => item.name === state.selectedAgencyName);
  if (!agency) {
    detailEl.innerHTML = `<div class="detail-empty"><p>Select an agency to inspect its commitments.</p></div>`;
    return;
  }
  const commitments = sortCommitments(agency.commitment_ids
    .map((id) => state.data.commitments.find((item) => item.id === id))
    .filter(Boolean)
  , state.sorts.agencyCommitments);

  detailEl.innerHTML = `
    ${renderModalToolbar()}
    <div class="meta-line">
      <span class="meta-pill blue">${agency.commitment_count} commitments</span>
      <span class="meta-pill">Lead on ${agency.lead_count}${agency.lead_inferred_count ? ` (${agency.lead_inferred_count} inferred)` : ""}</span>
      <span class="meta-pill">Support on ${agency.support_count}</span>
    </div>
    <h2 class="detail-title" id="detail-modal-title">${escapeHtml(agency.name)}</h2>
    <div class="detail-block">
      <h3>Commitments</h3>
      ${agency.lead_inferred_count ? `<p class="view-note">Titles in <span class="is-guess">italics</span> are ones where this agency's lead role is inferred, not named in the proposal.</p>` : ""}
      <div class="dense-table dense-table-modal">
        <div class="dense-head dense-row">
          <button class="sort-button" type="button" data-sort-table="agencyCommitments" data-sort-key="year">${renderSortLabel("Year", "agencyCommitments", "year")}</button>
          <button class="sort-button" type="button" data-sort-table="agencyCommitments" data-sort-key="title">${renderSortLabel("Commitment", "agencyCommitments", "title")}</button>
          <button class="sort-button" type="button" data-sort-table="agencyCommitments" data-sort-key="theme">${renderSortLabel("Theme", "agencyCommitments", "theme")}</button>
        </div>
        ${commitments.map((item) => `
          <button class="dense-row dense-button" type="button" data-jump-commitment="${item.id}">
            <div>${item.year}</div>
            <div class="dense-title ${item.lead_agency_basis === "inferred" && item.lead_agencies.includes(agency.name) ? "is-guess" : ""}" title="${escapeAttr(item.title + (item.lead_agency_basis === "inferred" && item.lead_agencies.includes(agency.name) ? " (lead inferred, not named in the proposal)" : ""))}">${escapeHtml(item.title)}</div>
            <div title="${escapeAttr(item.theme_labels[0] || "")}">${escapeHtml(item.theme_labels[0] || "")}</div>
          </button>
        `).join("")}
      </div>
    </div>
  `;

  detailEl.querySelectorAll("[data-jump-commitment]").forEach((button) => {
    button.addEventListener("click", () => openCommitment(button.dataset.jumpCommitment, { preserve: true }));
  });
  bindSortControls("agencyCommitments", detailEl);
  bindDetailEvents();
}

function renderModalState() {
  modalShellEl.classList.toggle("is-open", state.modalOpen);
  modalShellEl.setAttribute("aria-hidden", state.modalOpen ? "false" : "true");
  modalShellEl.querySelector(".detail-modal").classList.toggle("is-wide", state.modalType === "agency" || state.modalType === "mentions");
  document.body.style.overflow = state.modalOpen ? "hidden" : "";
}

function openCommitment(id, options = {}) {
  pushModalHistory(options);
  state.selectedCommitmentId = id;
  state.modalType = "commitment";
  state.modalOpen = true;
  updateUrl();
  renderDetail();
  renderContent();
  renderModalState();
}

function openAgency(name, options = {}) {
  pushModalHistory(options);
  state.selectedAgencyName = name;
  state.modalType = "agency";
  state.modalOpen = true;
  updateUrl();
  renderDetail();
  renderContent();
  renderModalState();
}

function closeModal() {
  state.modalOpen = false;
  state.modalHistory = [];
  updateUrl();
  renderModalState();
}

function goBackModal() {
  const previous = state.modalHistory.pop();
  if (!previous) return;
  state.modalType = previous.type;
  state.selectedCommitmentId = previous.commitmentId;
  state.selectedAgencyName = previous.agencyName;
  state.modalOpen = true;
  updateUrl();
  renderDetail();
  renderContent();
  renderModalState();
}

// Addresses: #commitments (default, left blank), #agencies, #themes, #mentions (opens on proposals),
// #mentions/words (the every-mention count), #commitment/2024146, #agency/DOH.
const VIEWS = ["commitments", "agencies", "themes", "mentions"];

function currentHash() {
  if (state.modalOpen && state.modalType === "commitment" && state.selectedCommitmentId) return `commitment/${state.selectedCommitmentId}`;
  if (state.modalOpen && state.modalType === "agency" && state.selectedAgencyName) return `agency/${encodeURIComponent(state.selectedAgencyName)}`;
  if (state.view === "mentions") return state.mentions.measure === "count" ? "mentions/words" : "mentions";
  return state.view === "commitments" ? "" : state.view;
}

function updateUrl() {
  const url = new URL(window.location.href);
  url.searchParams.delete("commitment");
  url.searchParams.delete("view");
  url.hash = currentHash();
  window.history.replaceState({}, "", url);
}

// Read the address into state. Returns true if the hash named something.
function applyHash() {
  const [head, ...rest] = window.location.hash.replace(/^#\/?/, "").split("/");
  const tail = decodeURIComponent(rest.join("/"));
  if (head === "commitment" && state.data.commitments.some((item) => item.id === tail)) {
    state.selectedCommitmentId = tail;
    state.modalType = "commitment";
    state.modalOpen = true;
    state.modalHistory = [];
    return true;
  }
  if (head === "agency" && state.data.agencies.some((item) => item.name === tail)) {
    state.view = "agencies";
    state.selectedAgencyName = tail;
    state.modalType = "agency";
    state.modalOpen = true;
    state.modalHistory = [];
    return true;
  }
  if (VIEWS.includes(head)) {
    state.view = head;
    state.modalOpen = false;
    if (head === "mentions") state.mentions.measure = tail === "words" ? "count" : "proposals";
    return true;
  }
  return false;
}

window.addEventListener("hashchange", () => {
  if (!state.data) return;
  if (window.location.hash.replace(/^#\/?/, "") === currentHash()) return;
  if (!applyHash()) { state.view = "commitments"; state.modalOpen = false; }
  syncNav(state.view);
  render();
});

function buildCommitmentHref(id) {
  const url = new URL(window.location.href);
  url.search = "";
  url.hash = `commitment/${id}`;
  return url.toString();
}

function getFilteredCommitments() {
  let items = [...state.data.commitments];
  const query = state.filters.query.trim().toLowerCase();

  if (state.filters.years.length) items = items.filter((item) => state.filters.years.includes(String(item.year)));
  if (state.filters.agency !== "all") {
    items = items.filter((item) => {
      if (state.filters.agency === "Not yet identified") {
        return !item.all_agencies.length;
      }
      return item.all_agencies.includes(state.filters.agency);
    });
  }
  if (state.filters.theme !== "all") items = items.filter((item) => item.theme_labels.includes(state.filters.theme));
  if (state.filters.commitmentType !== "all") items = items.filter((item) => item.commitment_type === state.filters.commitmentType);
  if (query) {
    items = items.filter((item) => {
      const haystack = [
        item.title,
        item.section_bucket,
        item.subsection,
        item.commitment_type,
        item.implementation_pathway,
        item.metric_or_target,
        item.notes,
        ...item.all_agencies,
        ...item.theme_labels,
      ].join(" ").toLowerCase();
      const withFullText = `${haystack} ${item.commitment_text}`.toLowerCase();
      return (state.filters.includeFullText ? withFullText : haystack).includes(query);
    });
  }

  items.sort((a, b) => (a.year !== b.year ? b.year - a.year : a.title.localeCompare(b.title)));
  if (items.length && !items.some((item) => item.id === state.selectedCommitmentId)) {
    state.selectedCommitmentId = items[0].id;
  }
  return items;
}

function bindSortControls(tableName, root = contentEl) {
  root.querySelectorAll(`[data-sort-table="${tableName}"]`).forEach((button) => {
    button.addEventListener("click", () => {
      toggleSort(tableName, button.dataset.sortKey);
      if (tableName === "agencyCommitments") {
        renderDetail();
      } else {
        renderContent();
      }
    });
  });
}

function bindDetailEvents() {
  detailEl.querySelector("[data-go-back]")?.addEventListener("click", goBackModal);
  detailEl.querySelectorAll("[data-open-agency-link]").forEach((button) => {
    button.addEventListener("click", () => openAgency(button.dataset.openAgencyLink, { preserve: true }));
  });
}

function renderModalToolbar() {
  return `
    <div class="modal-toolbar">
      ${state.modalHistory.length ? `<button class="back-button" type="button" data-go-back="true" aria-label="Go back">←</button>` : `<span></span>`}
    </div>
  `;
}

function renderAgencyLinks(agencies) {
  if (!agencies.length) return "Not yet identified";
  return agencies
    .map((agency) => `<button class="inline-link" type="button" data-open-agency-link="${escapeAttr(agency)}">${escapeHtml(formatAgencyLabel(agency))}</button>`)
    .join(", ");
}

function renderBlankableText(value) {
  return value ? escapeHtml(String(value)) : "";
}

function renderParagraphs(text, highlights = []) {
  return mergeParagraphFragments(text)
    .map((paragraph) => normalizeParagraph(paragraph))
    .filter(Boolean)
    .map((paragraph) => `<p>${highlightEscapedText(paragraph, highlights)}</p>`)
    .join("");
}

function normalizeParagraph(text) {
  return text.replace(/\s+/g, " ").trim();
}

function mergeParagraphFragments(text) {
  const parts = String(text)
    .split(/\n{2,}/)
    .map((part) => normalizeParagraph(part))
    .filter(Boolean);
  const merged = [];
  for (const part of parts) {
    const prev = merged[merged.length - 1];
    if (prev && shouldMergeParagraphs(prev, part)) {
      merged[merged.length - 1] = `${prev} ${part}`.replace(/\s+/g, " ").trim();
    } else {
      merged.push(part);
    }
  }
  return merged;
}

function shouldMergeParagraphs(prev, next) {
  const prevEndsSentence = /[.!?:"']$/.test(prev);
  const nextStartsLower = /^[a-z(]/.test(next);
  const nextIsShortFragment = next.split(/\s+/).length <= 8;
  return !prevEndsSentence || nextStartsLower || nextIsShortFragment;
}

function pushModalHistory(options) {
  if (!options.preserve || !state.modalOpen) return;
  state.modalHistory.push({
    type: state.modalType,
    commitmentId: state.selectedCommitmentId,
    agencyName: state.selectedAgencyName,
  });
}

function toggleSort(tableName, key) {
  const current = state.sorts[tableName];
  state.sorts[tableName] = {
    key,
    dir: current.key === key && current.dir === "asc" ? "desc" : "asc",
  };
}

function renderSortLabel(label, tableName, key) {
  const sort = state.sorts[tableName];
  if (sort.key !== key) return escapeHtml(label);
  return `${escapeHtml(label)} ${sort.dir === "asc" ? "↑" : "↓"}`;
}

function sortCommitments(items, sort) {
  const sorted = [...items];
  sorted.sort((a, b) => {
    let left = "";
    let right = "";
    if (sort.key === "year") {
      left = a.year;
      right = b.year;
    } else if (sort.key === "agency") {
      left = (a.lead_agencies.join(", ") || a.all_agencies.join(", ")).toLowerCase();
      right = (b.lead_agencies.join(", ") || b.all_agencies.join(", ")).toLowerCase();
    } else if (sort.key === "theme") {
      left = (a.theme_labels[0] || "").toLowerCase();
      right = (b.theme_labels[0] || "").toLowerCase();
    } else if (sort.key === "subgoals") {
      left = a.subgoals?.length || 0;
      right = b.subgoals?.length || 0;
    } else if (sort.key === "words") {
      left = a.word_count || 0;
      right = b.word_count || 0;
    } else if (sort.key === "text") {
      left = confidenceRank(a.text_capture_confidence);
      right = confidenceRank(b.text_capture_confidence);
    } else {
      left = a.title.toLowerCase();
      right = b.title.toLowerCase();
    }
    if (left < right) return sort.dir === "asc" ? -1 : 1;
    if (left > right) return sort.dir === "asc" ? 1 : -1;
    return a.title.localeCompare(b.title);
  });
  return sorted;
}

function renderWithPreservedQuery(input) {
  const value = input.value;
  const start = input.selectionStart ?? value.length;
  const end = input.selectionEnd ?? value.length;
  render();
  const next = sidebarEl.querySelector("#query");
  if (!next) return;
  next.focus();
  next.setSelectionRange(start, end);
}

function confidenceRank(value) {
  if (value === "high") return 3;
  if (value === "medium") return 2;
  return 1;
}

function formatConfidence(value) {
  if (value === "high") return "High";
  if (value === "medium") return "Medium";
  return "Missing";
}

function formatAgencyLabel(value) {
  return AGENCY_LABELS[value] || value;
}

function formatAgencyListFull(value) {
  return String(value)
    .split(",")
    .map((item) => formatAgencyLabel(item.trim()))
    .join(", ");
}

function formatAgencyListCompact(value) {
  return String(value)
    .split(",")
    .map((item) => formatAgencyCompact(item.trim()))
    .join(", ");
}

function formatAgencyCompact(value) {
  if (!value || value === "Not yet identified") return "Not yet identified";
  const full = AGENCY_LABELS[value];
  if (!full) return value;
  const match = full.match(/\(([A-Z0-9&\/-]+)\)$/);
  return match ? match[1] : value;
}

function sortAgencies(items, sort) {
  const sorted = [...items];
  sorted.sort((a, b) => {
    const left = sort.key === "count" ? a.commitment_count : a.name.toLowerCase();
    const right = sort.key === "count" ? b.commitment_count : b.name.toLowerCase();
    if (left < right) return sort.dir === "asc" ? -1 : 1;
    if (left > right) return sort.dir === "asc" ? 1 : -1;
    return a.name.localeCompare(b.name);
  });
  return sorted;
}

function sortThemes(items, sort) {
  const sorted = [...items];
  sorted.sort((a, b) => {
    const left = sort.key === "count" ? a.commitment_count : a.label.toLowerCase();
    const right = sort.key === "count" ? b.commitment_count : b.label.toLowerCase();
    if (left < right) return sort.dir === "asc" ? -1 : 1;
    if (left > right) return sort.dir === "asc" ? 1 : -1;
    return a.label.localeCompare(b.label);
  });
  return sorted;
}

function syncNav(view) {
  document.querySelectorAll(".nav-link").forEach((item) => {
    item.classList.toggle("is-active", item.dataset.view === view);
  });
}

function formatLabel(value) {
  return String(value).replaceAll("_", " ").replaceAll("/", " / ").replace(/\b\w/g, (char) => char.toUpperCase());
}

function percent(value) {
  return `${Math.round(value * 100)}%`;
}

function maxValue(values) {
  return Math.max(...values, 1);
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function escapeAttr(value) {
  return escapeHtml(value).replaceAll("'", "&#39;");
}

function escapeRegExp(value) {
  return String(value).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function highlightEscapedText(text, highlights) {
  let escaped = escapeHtml(text);
  const uniqueHighlights = [...new Set((highlights || []).map((item) => normalizeParagraph(item)).filter(Boolean))].sort((a, b) => b.length - a.length);
  for (const phrase of uniqueHighlights) {
    const escapedPhrase = escapeHtml(phrase);
    escaped = escaped.replace(new RegExp(escapeRegExp(escapedPhrase), "g"), `<mark>${escapedPhrase}</mark>`);
  }
  return escaped;
}

// ---------- Mentions: how often each constituency's search words appear in each book ----------
// Two measures: "count" = every time a word appears in the book; "proposals" = commitments whose title or text
// holds the word, counted once each. "adjust" divides by the book's size (per 10,000 words, or % of proposals).

const MENTIONS_VERSION = "20261207d";

async function loadMentions() {
  if (state.mentions.data) return state.mentions.data;
  const response = await fetch(`./data/mentions.json?v=${MENTIONS_VERSION}`);
  state.mentions.data = await response.json();
  return state.mentions.data;
}

function mentionRaw(row, year) {
  return (state.mentions.measure === "proposals" ? row.proposals[year] : row.counts[year]) || 0;
}

function mentionValue(row, year) {
  const data = state.mentions.data;
  const raw = mentionRaw(row, year);
  if (!state.mentions.adjust) return raw;
  if (state.mentions.measure === "proposals") return (raw / data.proposal_totals[year]) * 100;
  return (raw / data.book_words[year]) * 10000;
}

function formatMentionValue(value) {
  if (!state.mentions.adjust) return String(value);
  const text = value === 0 ? "0" : value < 10 ? value.toFixed(1) : String(Math.round(value));
  return state.mentions.measure === "proposals" ? `${text}%` : text;
}

function mentionNoun(n) {
  if (state.mentions.measure === "proposals") return n === 1 ? "proposal" : "proposals";
  return n === 1 ? "mention" : "mentions";
}

// One rule for shading everywhere on this tab: darker blue = more, within the row. Zero is left blank.
function mentionCell(row, year, rowMax, attrs) {
  const value = mentionValue(row, year);
  const raw = mentionRaw(row, year);
  const share = rowMax > 0 ? value / rowMax : 0;
  const alpha = value === 0 ? 0 : 0.08 + 0.62 * share;
  const style = `background: rgba(18, 61, 111, ${alpha.toFixed(3)}); color: ${alpha > 0.42 ? "#fff" : "inherit"};`;
  if (!(raw > 0)) return `<div class="mention-cell is-zero" title="No ${mentionNoun(2)} in the ${year} book">0</div>`;
  return `<button class="mention-cell" type="button" style="${style}" aria-label="${raw} ${mentionNoun(raw)} in the ${year} book. Click to read them." ${attrs} data-mention-year="${year}">${formatMentionValue(value)}</button>`;
}

// Five columns, one per book, scaled to the row's own peak.
function mentionSpark(row, rowMax) {
  const years = state.mentions.data.years;
  const bars = years.map((year) => {
    const value = mentionValue(row, year);
    const height = rowMax > 0 && value > 0 ? Math.max(8, Math.round((value / rowMax) * 100)) : 0;
    return `<span class="spark-col" title="${year}: ${formatMentionValue(value)}"><span style="height:${height}%"></span></span>`;
  }).join("");
  return `<div class="mention-spark" aria-hidden="true">${bars}</div>`;
}

function showMentionTip(button) {
  const data = state.mentions.data;
  const group = data.groups.find((item) => item.id === button.dataset.mentionGroup);
  const row = button.dataset.mentionTerm ? group.terms.find((term) => term.label === button.dataset.mentionTerm) : group;
  const year = button.dataset.mentionYear;
  const total = mentionRaw(row, year);
  let lines = [];
  if (state.mentions.measure === "proposals") {
    lines = (row.proposal_samples?.[year] || [])
      .map((id) => state.data.commitments.find((item) => item.id === id))
      .filter(Boolean)
      .map((item) => `<p>${escapeHtml(item.title)}</p>`);
  } else {
    lines = (row.samples?.[year] || []).map((sample) => `<p>…${escapeHtml(sample[0])}<mark>${escapeHtml(sample[1])}</mark>${escapeHtml(sample[2])}…</p>`);
  }
  let tip = document.getElementById("mention-tip");
  if (!tip) {
    tip = document.createElement("div");
    tip.id = "mention-tip";
    tip.className = "mention-tip";
    document.body.appendChild(tip);
  }
  const more = total - lines.length;
  tip.innerHTML = `
    <div class="mention-tip-head">${escapeHtml(button.dataset.mentionTerm || group.name)} · ${escapeHtml(year)} · ${total} ${mentionNoun(total)}</div>
    ${lines.join("")}
    <div class="mention-tip-foot">${more > 0 ? `${more} more. ` : ""}Click to read ${total === 1 ? "it" : "all " + total}.</div>
  `;
  tip.style.display = "block";
  const rect = button.getBoundingClientRect();
  const width = Math.min(360, window.innerWidth - 16);
  tip.style.width = `${width}px`;
  const left = Math.min(Math.max(8, rect.left + rect.width / 2 - width / 2), window.innerWidth - width - 8);
  tip.style.left = `${left + window.scrollX}px`;
  const below = rect.bottom + 8 + tip.offsetHeight < window.innerHeight;
  tip.style.top = `${(below ? rect.bottom + 8 : Math.max(8, rect.top - tip.offsetHeight - 8)) + window.scrollY}px`;
}

function hideMentionTip() {
  const tip = document.getElementById("mention-tip");
  if (tip) tip.style.display = "none";
}

function renderMentionsSidebar() {
  const m = state.mentions;
  sidebarEl.innerHTML = `
    <div class="filter-group">
      <label for="mention-query">Find a word or group</label>
      <input id="mention-query" type="search" value="${escapeAttr(m.query)}" placeholder="">
    </div>
    <div class="filter-group">
      <label>Count</label>
      <div class="segmented">
        <button type="button" class="segment ${m.measure === "count" ? "is-active" : ""}" data-mention-measure="count" title="Every time a word appears in the book">Mentions</button>
        <button type="button" class="segment ${m.measure === "proposals" ? "is-active" : ""}" data-mention-measure="proposals" title="Proposals that contain a word, counted once each">Proposals</button>
      </div>
      <label class="inline-check mention-adjust" title="${m.measure === "proposals" ? "Show as a share of that year's proposals" : "Show per 10,000 words in the book"}">
        <input id="mention-adjust" type="checkbox" ${m.adjust ? "checked" : ""}>
        <span>${m.measure === "proposals" ? "As % of the year's proposals" : "Per 10,000 words"}</span>
      </label>
    </div>
    <div class="filter-group">
      <button class="utility-button" type="button" id="mention-expand">${Object.values(m.open).some(Boolean) ? "Collapse all" : "Expand all"}</button>
    </div>
  `;
  sidebarEl.querySelector("#mention-query").addEventListener("input", (event) => {
    m.query = event.target.value;
    renderMentionsView();
  });
  sidebarEl.querySelectorAll("[data-mention-measure]").forEach((button) => {
    button.addEventListener("click", () => {
      m.measure = button.dataset.mentionMeasure;
      updateUrl();
      renderMentionsSidebar();
      renderMentionsView();
    });
  });
  sidebarEl.querySelector("#mention-adjust").addEventListener("change", (event) => {
    m.adjust = event.target.checked;
    renderMentionsView();
  });
  sidebarEl.querySelector("#mention-expand").addEventListener("click", () => {
    const anyOpen = Object.values(m.open).some(Boolean);
    m.open = {};
    if (!anyOpen && m.data) m.data.groups.forEach((group) => { m.open[group.id] = true; });
    renderMentionsSidebar();
    renderMentionsView();
  });
}

function renderMentionsView() {
  hideMentionTip();
  const m = state.mentions;
  if (!m.data) {
    contentEl.innerHTML = `<div class="empty-state">Loading mentions…</div>`;
    loadMentions().then(() => { if (state.view === "mentions") { renderMentionsSidebar(); renderMentionsView(); } })
      .catch((error) => { contentEl.innerHTML = `<div class="empty-state">Could not load mentions. ${escapeHtml(error.message)}</div>`; });
    return;
  }
  const data = m.data;
  const years = data.years;
  const latest = years[years.length - 1];
  // highest first in the most recent book; ties fall back to the five-year total
  const rank = (a, b) => mentionValue(b, latest) - mentionValue(a, latest)
    || years.reduce((sum, year) => sum + mentionValue(b, year) - mentionValue(a, year), 0);
  const query = m.query.trim().toLowerCase();
  const rows = [];
  [...data.groups].sort(rank).forEach((group) => {
    const groupHit = !query || group.name.toLowerCase().includes(query);
    const terms = group.terms.filter((term) => groupHit || term.label.toLowerCase().includes(query)).sort(rank);
    if (!groupHit && !terms.length) return;
    const open = Boolean(m.open[group.id]) || (query && !group.name.toLowerCase().includes(query));
    const groupMax = Math.max(...years.map((year) => mentionValue(group, year)));
    rows.push(`
      <div class="mention-row is-group">
        <button class="mention-name" type="button" data-mention-toggle="${escapeAttr(group.id)}" aria-expanded="${open}">
          <span class="mention-caret">${open ? "▾" : "▸"}</span>${escapeHtml(group.name)}
        </button>
        ${years.map((year) => mentionCell(group, year, groupMax, `data-mention-group="${escapeAttr(group.id)}"`)).join("")}
        ${mentionSpark(group, groupMax)}
      </div>`);
    if (open) {
      terms.forEach((term) => {
        const termMax = Math.max(...years.map((year) => mentionValue(term, year)));
        rows.push(`
          <div class="mention-row is-term">
            <div class="mention-name">${escapeHtml(term.label)}</div>
            ${years.map((year) => mentionCell(term, year, termMax, `data-mention-group="${escapeAttr(group.id)}" data-mention-term="${escapeAttr(term.label)}"`)).join("")}
            ${mentionSpark(term, termMax)}
          </div>`);
      });
    }
  });

  const proposalsMode = m.measure === "proposals";
  contentEl.innerHTML = `
    <div class="view-header">
      <div>
        <h2>Mentions <span class="view-count">${data.groups.length} groups</span></h2>
        <p class="view-note">${proposalsMode
          ? "Proposals in each book that contain the words each group would search for, counted once each. Hover over a number for a taste; click it to see them all."
          : "How often the words each group would search for appear in each book. Hover over a number for a taste; click it to read every mention."}</p>
      </div>
    </div>
    <div class="dense-table mention-table">
      <div class="mention-row mention-head">
        <div>Group</div>
        ${years.map((year) => `<div class="mention-year ${year === latest ? "is-sorted" : ""}" title="${Number(data.book_words[year]).toLocaleString()} words searched in the ${year} book (contents and end notes left out); ${data.proposal_totals[year]} proposals">’${year.slice(2)}${year === latest ? " ↓" : ""}</div>`).join("")}
        <div class="mention-year">Trend</div>
      </div>
      ${rows.join("") || `<div class="empty-state">No group or word matches.</div>`}
      <div class="mention-row mention-foot">
        <div>${proposalsMode ? "Proposals in the book" : "Words in the book"}</div>
        ${years.map((year) => `<div class="mention-year">${proposalsMode ? data.proposal_totals[year] : Math.round(data.book_words[year] / 1000) + "k"}</div>`).join("")}
        <div></div>
      </div>
    </div>
  `;

  contentEl.querySelectorAll("[data-mention-toggle]").forEach((button) => {
    button.addEventListener("click", () => {
      m.open[button.dataset.mentionToggle] = !m.open[button.dataset.mentionToggle];
      renderMentionsSidebar();
      renderMentionsView();
    });
  });
  contentEl.querySelectorAll("[data-mention-year]").forEach((button) => {
    button.addEventListener("click", () => { hideMentionTip(); openMentions(button.dataset.mentionGroup, button.dataset.mentionTerm || null, button.dataset.mentionYear); });
    button.addEventListener("mouseenter", () => showMentionTip(button));
    button.addEventListener("focus", () => showMentionTip(button));
    button.addEventListener("mouseleave", hideMentionTip);
    button.addEventListener("blur", hideMentionTip);
  });
}

async function openMentions(groupId, termLabel, year) {
  const m = state.mentions;
  m.selected = { groupId, termLabel, year, measure: m.measure };
  state.modalHistory = [];
  state.modalType = "mentions";
  state.modalOpen = true;
  renderDetail();
  renderModalState();
  if (!m.hits[year]) {
    const response = await fetch(`./data/mentions-hits-${year}.json?v=${MENTIONS_VERSION}`);
    m.hits[year] = await response.json();
    if (state.modalType === "mentions" && m.selected?.year === year) renderDetail();
  }
}

function renderMentionsDetail() {
  const m = state.mentions;
  const selected = m.selected;
  const group = m.data?.groups.find((item) => item.id === selected?.groupId);
  if (!selected || !group) {
    detailEl.innerHTML = `<div class="detail-empty"><p>Select a number to read its mentions.</p></div>`;
    return;
  }
  const proposalsMode = selected.measure === "proposals";
  const terms = group.terms.filter((term) => !selected.termLabel || term.label === selected.termLabel);
  const row = selected.termLabel ? terms[0] : group;
  const hits = m.hits[selected.year];
  const total = proposalsMode ? row.proposals[selected.year] : row.counts[selected.year];
  const byId = hits ? new Map(state.data.commitments.map((item) => [item.id, item])) : null;
  let blocks = `<p class="view-note">Loading…</p>`;
  if (hits && proposalsMode) {
    // one line per proposal: its title, how many times the words appear in it, and the first passage
    const merged = new Map();
    terms.forEach((term) => {
      (hits.__proposals?.[`${group.id}|${term.label}`] || []).forEach(([id, n, left, match, right]) => {
        const entry = merged.get(id) || { id, n: 0, left, match, right };
        entry.n += n;
        merged.set(id, entry);
      });
    });
    const list = [...merged.values()].sort((a, b) => b.n - a.n);
    blocks = `
      <div class="detail-block">
        <ul class="mention-hits">
          ${list.map((entry) => {
            const item = byId.get(entry.id);
            return `<li>
              <span class="mention-page">${entry.n}×</span>
              <button class="inline-link mention-proposal" type="button" data-jump-commitment="${escapeAttr(entry.id)}">${escapeHtml(item?.title || entry.id)}</button>
              <span class="mention-snippet is-sub">…${escapeHtml(entry.left)}<mark>${escapeHtml(entry.match)}</mark>${escapeHtml(entry.right)}…</span>
            </li>`;
          }).join("")}
        </ul>
      </div>`;
  } else if (hits) {
    blocks = terms.map((term) => {
      const list = hits[`${group.id}|${term.label}`] || [];
      if (!list.length) return "";
      return `
        <div class="detail-block">
          <h3>${escapeHtml(term.label)} <span class="view-count">${list.length}</span></h3>
          <ul class="mention-hits">
            ${list.map((hit) => {
              const item = hit.id ? byId.get(hit.id) : null;
              return `<li>
                <span class="mention-page">p. ${hit.p}</span>
                <span class="mention-snippet">${escapeHtml(hit.l)}<mark>${escapeHtml(hit.m)}</mark>${escapeHtml(hit.r)}</span>
                ${item ? `<button class="inline-link mention-source" type="button" data-jump-commitment="${escapeAttr(item.id)}">${escapeHtml(item.title)}</button>` : ""}
              </li>`;
            }).join("")}
          </ul>
        </div>`;
    }).join("");
  }

  const noun = proposalsMode ? (total === 1 ? "proposal" : "proposals") : (total === 1 ? "mention" : "mentions");
  detailEl.innerHTML = `
    ${renderModalToolbar()}
    <div class="meta-line">
      <span class="meta-pill blue">${escapeHtml(selected.year)}</span>
      <span class="meta-pill">${total} ${noun}</span>
    </div>
    <h2 class="detail-title" id="detail-modal-title">${escapeHtml(selected.termLabel ? `${group.name}: ${selected.termLabel}` : group.name)}</h2>
    ${blocks}
  `;
  detailEl.querySelectorAll("[data-jump-commitment]").forEach((button) => {
    button.addEventListener("click", () => openCommitment(button.dataset.jumpCommitment, { preserve: true }));
  });
  bindDetailEvents();
}

init().catch((error) => {
  contentEl.innerHTML = `<div class="empty-state">Could not load site data. ${escapeHtml(error.message)}</div>`;
});
