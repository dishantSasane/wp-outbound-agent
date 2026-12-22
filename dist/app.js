import { service } from "./service.js";
import { roles, statusOptions } from "./data.js";
import * as pages from "./pages.js";
import {
  icon,
  esc,
  btn,
  badge,
  avatar,
  select,
  field,
  head,
  empty,
  floorplan,
} from "./ui.js";
await service.ready;
let s = service.get();
const routes = [
  ["home", "Home", "home", "WORKSPACE"],
  ["leads", "Leads", "users"],
  ["inbox", "WhatsApp Inbox", "chat"],
  ["visits", "Site Visits", "calendar"],
  ["properties", "Properties", "building", "PROPERTY STUDIO"],
  ["documents", "Documents", "file"],
  ["review", "Document Review", "check"],
  ["media", "Media Library", "image"],
  ["assistant", "WhatsApp Assistant", "assistant", "AUTOMATION & INSIGHTS"],
  ["followups", "Follow-ups", "clock"],
  ["reports", "Reports", "chart"],
  ["workspace", "Team & Settings", "settings", "MANAGE"],
];
const v = {
  page: location.hash.slice(1) || "home",
  chatId: 1,
  visitView: "calendar",
  propertyView: "grid",
  workspaceTab: "team",
  reportPeriod: "This month",
};
if (!routes.some((r) => r[0] === v.page)) v.page = "home";
const app = document.getElementById("app"),
  modal = document.getElementById("modal");
let lastFocus, toastTimer;
function toast(t) {
  const el = document.getElementById("toast");
  el.textContent = t;
  el.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("show"), 3800);
}
function render() {
  const focus = document.activeElement?.id,
    selection = document.activeElement?.selectionStart;
  app.innerHTML = `<div class="shell"><aside class="sidebar" aria-label="Main navigation"><a href="#home" class="brand"><span class="brand-mark">BP</span><div><b>TheBreakPoint</b><small>PROPERTY DESK</small></div></a><button class="workspace-switch" data-action="workspace:settings"><span class="small-logo">A</span><span>${esc(s.company)}<small>Your property workspace</small></span>${icon("down")}</button><nav>${routes.map(([id, label, ic, group]) => `${group ? `<div class="nav-section">${group}</div>` : ""}<a href="#${id}" class="nav-link ${v.page === id ? "active" : ""}" ${v.page === id ? 'aria-current="page"' : ""} title="${label}">${icon(ic)}<span class="nav-text">${label}</span></a>`).join("")}</nav><div class="sidebar-bottom"><div class="help-card"><b>A little help getting started?</b><p>Your workspace, ready in a few steps.</p><a href="#" data-action="onboarding">View setup guide &nbsp; ↗</a></div><button class="profile" data-action="workspace:settings" style="width:100%;background:none;border-right:0;border-left:0;border-bottom:0;text-align:left">${avatar(s.currentUser?.displayName || "User")}<div>${esc(s.currentUser?.displayName || "User")}<small>${esc((s.currentUser?.roles || []).join(", "))}</small></div>${icon("more")}</button></div></aside><main class="main"><header class="topbar"><div class="crumb"><button class="icon-btn mobile-menu" aria-label="Toggle navigation" data-action="menu">${icon("menu")}</button><span>Workspace</span><span>/</span><b>${routes.find((r) => r[0] === v.page)[1]}</b></div><div class="top-actions"><button class="search-trigger" data-action="search">${icon("search")}Search anything <kbd>⌘ K</kbd></button><span class="demo-pill">DEMO WORKSPACE</span><button class="icon-btn" aria-label="Notifications" data-action="notifications">${icon("bell")}${s.unreadNotifications ? '<i class="notification-dot"></i>' : ""}</button><button class="icon-btn" aria-label="Account settings" data-action="workspace:settings">${avatar(s.currentUser?.displayName || "User")}</button></div></header><div class="content">${pages[v.page](s, v)}<footer class="footer"><span>Powered by Breakpoint · Thoughtfully automated.</span><span>Sample data · No live customer activity</span></footer></div></main></div>`;
  if (service.mode === "api") {
    document.querySelector(".demo-pill").textContent = "CONNECTED WORKSPACE";
    document.querySelector(".footer span:last-child").textContent =
      "Authenticated backend · provider delivery shown by status";
  }
  if (focus) {
    const el = document.getElementById(focus);
    if (el) {
      el.focus();
      try {
        el.setSelectionRange(selection, selection);
      } catch {}
    }
  }
}
function go(page) {
  closeDrawer();
  if (location.hash !== `#${page}`) location.hash = page;
  else {
    v.page = page;
    render();
  }
  window.scrollTo({ top: 0, behavior: "instant" });
}
window.addEventListener("hashchange", () => {
  const p = location.hash.slice(1);
  v.page = routes.some((r) => r[0] === p) ? p : "home";
  render();
});
function save() {
  service.save();
}
function openModal(title, description, body, footer = "", wide = false) {
  lastFocus = document.activeElement;
  modal.style.width = wide ? "min(760px,calc(100% - 30px))" : "";
  modal.innerHTML = `<div class="modal-head"><h2 id="modal-title">${esc(title)}</h2><button class="icon-btn" data-action="close-modal" aria-label="Close dialog">${icon("close")}</button></div><p class="modal-description">${esc(description)}</p>${body}${footer ? `<div class="modal-actions">${footer}</div>` : ""}`;
  modal.setAttribute("aria-labelledby", "modal-title");
  if (!modal.open) modal.showModal();
}
function closeModal() {
  modal.close();
  lastFocus?.focus();
}
modal.addEventListener("click", (e) => {
  if (e.target === modal) {
    const rect = modal.getBoundingClientRect();
    if (
      e.clientX < rect.left ||
      e.clientX > rect.right ||
      e.clientY < rect.top ||
      e.clientY > rect.bottom
    )
      closeModal();
  }
});
function closeDrawer() {
  document.querySelector(".drawer")?.remove();
  document.querySelector(".drawer-backdrop")?.remove();
}
function drawer(title, body) {
  closeDrawer();
  lastFocus = document.activeElement;
  app.insertAdjacentHTML(
    "beforeend",
    `<div class="drawer-backdrop" data-action="close-drawer"></div><aside class="drawer" role="dialog" aria-modal="true" aria-labelledby="drawer-title"><div class="drawer-head"><span class="eyebrow" id="drawer-title">${title}</span><button class="icon-btn" data-action="close-drawer" aria-label="Close details">${icon("close")}</button></div>${body}</aside>`,
  );
  document.querySelector(".drawer button")?.focus();
}
function leadDetail(id) {
  const l = s.leads.find((x) => x.id === id);
  drawer(
    "CUSTOMER DETAILS",
    `${avatar(l.name)}<h2 class="mt">${esc(l.name)}</h2><p style="font-size:12px;margin:5px 0 18px">${esc(l.phone)} · ${l.source}</p>${badge(l.status)}<div class="detail-grid">${[
      ["Interested property", l.project],
      ["Budget", l.budget],
      ["Configuration", l.bhk],
      ["Preferred location", l.location],
      ["Buying purpose", l.purpose],
      ["Timeline", l.timeline],
    ]
      .map(
        ([a, b]) =>
          `<div class="detail-pair"><small>${a.toUpperCase()}</small>${esc(b)}</div>`,
      )
      .join(
        "",
      )}</div><div class="note"><strong>Conversation summary</strong><br>${esc(l.name.split(" ")[0])} is looking for a ${esc(l.bhk)} in ${esc(l.location)}, with a budget of ${esc(l.budget)}. They’d like help comparing options and planning a visit.</div><div class="field"><label for="detail-rep">Assigned representative</label>${select("Representative", ["Unassigned", "Priya Mehta", "Arjun Nair"], "detail-rep", l.rep)}</div><div class="field"><label for="detail-status">Lead status</label>${select("Lead status", statusOptions, "detail-status", l.status)}</div>${btn("Save changes", "save-lead:" + id, "primary", "check")}${btn("Open conversation", "chat:" + id, "", "chat")}${btn("Schedule visit", "schedule:" + id, "", "calendar")}<h3 class="mt">Recent activity</h3><div class="timeline"><p>Asked to speak with a representative<small>Today · 10:16 AM</small></p><p>Preferences captured by the assistant<small>Today · 10:14 AM</small></p><p>Enquiry received from ${l.source}<small>Today · 10:12 AM</small></p></div>`,
  );
}
function schedule(id, visitId) {
  const current = s.visits.find((x) => x.id === visitId),
    l = s.leads.find((x) => x.id === (id || current?.lead)) || s.leads[0];
  openModal(
    current ? "Reschedule site visit" : "Let’s plan a site visit.",
    "Choose a preferred time. Your representative will confirm availability before the appointment is finalized.",
    `<form id="visit-form" data-id="${current?.id || ""}"><div class="field"><label for="visit-lead">Customer</label><select id="visit-lead">${s.leads.map((x) => `<option value="${x.id}" ${x.id === l.id ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select></div><div class="field"><label for="visit-property">Property</label>${select(
      "Property",
      s.properties.map((p) => p.name),
      "visit-property",
      current?.project || l.project,
    )}</div><div class="modal-two">${field("Preferred date", "visit-date", current?.date || "2026-10-22", "date", 'required min="2026-10-21"')}${field("Preferred time · IST", "visit-time", current?.time || "11:00", "time", "required")}</div><div class="field"><label for="visit-rep">Representative</label>${select("Representative", ["Priya Mehta", "Arjun Nair"], "visit-rep", current?.rep || l.rep)}</div><div class="info-banner">${icon("calendar")}Calendar not connected. This creates a request pending manual confirmation.</div><div class="modal-actions">${btn("Cancel", "close-modal")}<button class="btn primary">Review visit request ${icon("arrow")}</button></div></form>`,
  );
}
let pendingVisit = null;
function visitDetail(id) {
  const x = s.visits.find((x) => x.id === id);
  openModal(
    "A visit to look forward to.",
    `${esc(x.name)} · ${esc(x.project)}`,
    `<div class="detail-grid"><div class="detail-pair"><small>DATE & TIME · IST</small>${x.date} · ${pages.formatTime(x.time)}</div><div class="detail-pair"><small>REPRESENTATIVE</small>${esc(x.rep)}</div><div class="detail-pair"><small>STATUS</small>${badge(x.status)}</div></div><p class="mt" style="font-size:12px">Confirm availability with your representative before marking a visit confirmed.</p>`,
    `${btn("View customer", "visit-lead:" + x.lead)}${x.status === "Pending confirmation" ? btn("Confirm visit", "confirm-visit:" + id, "primary") : x.status === "Confirmed" ? btn("Mark completed", "complete-visit:" + id, "primary") : ""}${!["Cancelled", "Completed"].includes(x.status) ? btn("Reschedule", "reschedule:" + id) + btn("Cancel visit", "cancel-visit:" + id, "danger") : ""}`,
  );
}
function upload(files) {
  const live = s.runtimeMode === "api";
  openModal(
    "Keep your property details current.",
    live
      ? "An Excel or CSV sheet extracts cleanly and instantly — list every unit configuration as its own row and all of them come through at once. PDFs work too; just expect to confirm a few fields by hand during review."
      : "Files stay in this browser preview. Automatic extraction will require your document processing backend.",
    `<form id="upload-form">${live ? `<div class="info-banner">${icon("download")}${btn("Download Excel template", "download-template", "link", "download")}</div>` : ""}<div class="field"><label for="upload-files">Choose documents · up to 20 MB each</label><input id="upload-files" type="file" multiple accept=".pdf,.xlsx,.xls,.csv,.doc,.docx,.png,.jpg,.jpeg" ${files ? "" : "required"}></div>${files ? `<p style="font-size:12px;margin-bottom:20px">${[...files].map((f) => esc(f.name)).join(", ")}</p>` : ""}<div class="field"><label for="upload-property">Related property</label>${select(
      "Related property",
      s.properties.map((p) => p.name),
      "upload-property",
    )}</div><div class="field"><label for="upload-type">Document type</label>${select("Document type", ["Brochure", "Price list", "Availability", "Floor plans", "Other"], "upload-type")}</div>${live ? "" : `<div class="info-banner">${icon("file")}Try the supplied sample in Document Review to explore the approval flow.</div>`}<div class="modal-actions">${btn("Cancel", "close-modal")}<button class="btn primary">${live ? "Upload" : "Add to demo documents"}</button></div></form>`,
  );
  pendingFiles = files || null;
}
let pendingFiles = null;
function propertyDetail(id) {
  const p = s.properties.find((x) => x.id === id);
  drawer(
    "PROPERTY DETAILS",
    `${badge(p.status)}<h2 class="mt">${esc(p.name)}</h2><p style="font-size:12px;margin:5px 0">${esc(p.location)}</p><img class="detail-hero" src="${p.image}" alt="Illustrative ${esc(p.name)} home"><div class="detail-grid">${[
      ["Starting from", p.price],
      ["Configuration", p.config],
      ["Carpet area", p.area],
      ["Available homes", p.available],
      ["Possession", p.possession],
      ["Source", "Approved property brochure"],
    ]
      .map(
        ([a, b]) =>
          `<div class="detail-pair"><small>${a.toUpperCase()}</small>${esc(b)}</div>`,
      )
      .join(
        "",
      )}</div><h3>Amenities</h3><div style="display:flex;gap:7px;flex-wrap:wrap;margin:14px 0 25px">${["Clubhouse", "Swimming pool", "Landscaped gardens", "Fitness studio", "24/7 security"].map((t) => `<span class="tag grey">${t}</span>`).join("")}</div>${btn("Manage documents", "nav:documents", "primary", "file")}${btn("Propose an update", "edit-property:" + id, "", "edit")}<div class="note">Only approved details are used in WhatsApp answers. Upload a revised brochure or price list to prepare an update.</div>`,
  );
}
function showSearch() {
  openModal(
    "Find your next step.",
    "Search people, properties and documents across this workspace.",
    `<div class="input-wrap" style="width:100%">${icon("search")}<input id="global-search" placeholder="Try Ananya, Aster or brochure…" aria-label="Search workspace" autofocus></div><div id="search-results" class="search-results"></div>`,
  );
  document.getElementById("global-search").focus();
  searchResults("");
}
function searchResults(q) {
  const ls = s.leads
      .filter((l) => l.name.toLowerCase().includes(q.toLowerCase()))
      .slice(0, 4),
    ps = s.properties.filter((p) =>
      p.name.toLowerCase().includes(q.toLowerCase()),
    ),
    ds = s.documents
      .filter((d) => d.name.toLowerCase().includes(q.toLowerCase()))
      .slice(0, 3);
  document.getElementById("search-results").innerHTML =
    (ls.length
      ? "<h4>Customers</h4>" +
        ls
          .map(
            (l) =>
              `<button data-action="search-lead:${l.id}">${avatar(l.name)}<span>${esc(l.name)}<small>${esc(l.project)}</small></span></button>`,
          )
          .join("")
      : "") +
    (ps.length
      ? "<h4>Properties</h4>" +
        ps
          .map(
            (p) =>
              `<button data-action="search-property:${p.id}">${icon("building")}<span>${esc(p.name)}<small>${esc(p.location)}</small></span></button>`,
          )
          .join("")
      : "") +
    (ds.length
      ? "<h4>Documents</h4>" +
        ds
          .map(
            (d) =>
              `<button data-action="search-document:${d.id}">${icon("file")}<span>${esc(d.name)}<small>${d.status}</small></span></button>`,
          )
          .join("")
      : "") +
    (!ls.length && !ps.length && !ds.length
      ? empty("No results yet", "Try another customer or property name.")
      : "");
}
function notifications() {
  openModal(
    "A few things to keep an eye on.",
    "Everything that needs a little attention, in one place.",
    `${[
      [
        "chat",
        "Ananya is waiting for your team",
        "She has a question about pricing at Aster Heights.",
        "4 minutes ago",
        "chat:1",
      ],
      [
        "file",
        "A price update is ready to review",
        "Check the latest Aster Heights price list before publishing.",
        "1 hour ago",
        "nav:review",
      ],
      [
        "calendar",
        "A new visit request",
        "Aditya would like to visit The Grove tomorrow.",
        "2 hours ago",
        "visit:3",
      ],
    ]
      .map(
        ([ic, t, d, tm, a]) =>
          `<div class="notification">${icon(ic)}<div><h3>${t}</h3><p>${d}</p><small>${tm}</small></div>${btn("View", "notification-go:" + a, "link")}</div>`,
      )
      .join("")}`,
    btn("Mark all as read", "mark-read", "primary"),
  );
}
function csv(name, rows) {
  const blob = new Blob(
    [
      "\ufeff" +
        rows
          .map((row) =>
            row.map((x) => `"${String(x).replaceAll('"', '""')}"`).join(","),
          )
          .join("\n"),
    ],
    { type: "text/csv;charset=utf-8;" },
  );
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  toast(`${service.mode === "demo" ? "Demo" : "Workspace"} CSV exported.`);
}
const val = (id) => document.getElementById(id)?.value || "";
async function action(a) {
  const [type, ...bits] = a.split(":"),
    arg = bits.join(":"),
    id = Number(arg);
  if (type === "review-request") {
    const request = (s.visitRequests || []).find(r => r.id === arg);
    if (!request) throw Error("Request not found");
    openModal("Confirm site visit", "Claim the customer's conversation in the inbox first. Only a sales advisor can confirm. Times use your browser timezone.",
      `<form id="confirm-request-form" data-request-id="${esc(arg)}"><p>${esc(request.note)}</p><label>Property<select id="request-project">${s.properties.map(p => `<option value="${esc(p.backendId)}">${esc(p.name)}</option>`).join("")}</select></label>${field("Start", "request-start", "", "datetime-local", "required")}${field("End", "request-end", "", "datetime-local", "required")}<button type="submit" class="btn primary">Confirm visit</button></form>`);
    return;
  }
  const connectedOnlyDemoActions = new Set([
    "save-lead", "reschedule", "publish-review", "confirm-publish", "clarification",
    "rename-media", "archive-media", "toggle-assistant", "confirm-assistant", "save-greeting",
    "publish-greeting", "confirm-greeting", "followup", "save-role",
    "team-access", "confirm-access", "notification-toggle", "reset-demo",
    "confirm-reset", "mark-read",
  ]);
  if (service.mode === "api" && connectedOnlyDemoActions.has(type)) {
    toast("This action is unavailable in the connected workspace; no data was changed.");
    return;
  }
  switch (type) {
    case "nav":
      closeModal();
      go(arg);
      break;
    case "menu":
      document.querySelector(".sidebar").classList.toggle("open");
      break;
    case "close-modal":
      closeModal();
      break;
    case "close-drawer":
      closeDrawer();
      lastFocus?.focus();
      break;
    case "lead":
      leadDetail(id);
      break;
    case "search-lead":
      closeModal();
      leadDetail(id);
      break;
    case "search-property":
      closeModal();
      propertyDetail(id);
      break;
    case "search-document":
      closeModal();
      await action("document:" + id);
      break;
    case "save-lead": {
      const l = s.leads.find((x) => x.id === id);
      l.rep = val("detail-rep");
      l.status = val("detail-status");
      save();
      closeDrawer();
      render();
      toast("Lead updated in your demo workspace.");
      break;
    }
    case "add-lead":
      openModal(
        "A new conversation starts here.",
        "Add a sample enquiry to explore your team’s workflow.",
        `<form id="add-lead-form">${field("Customer name", "new-lead-name", "", "text", "required")}${field("Phone number", "new-lead-phone", "", "tel", "required")}<div class="field"><label for="new-lead-project">Interested property</label>${select(
          "Interested property",
          s.properties.map((p) => p.name),
          "new-lead-project",
        )}</div>${field("Budget", "new-lead-budget", "", "text", 'placeholder="e.g. ₹1.5–2 Cr" required')}<div class="modal-actions">${btn("Cancel", "close-modal")}<button class="btn primary">Add demo enquiry</button></div></form>`,
      );
      break;
    case "chat":
      closeModal();
      closeDrawer();
      v.chatId = id;
      go("inbox");
      break;
    case "takeover": {
      const b = document.querySelector('[data-action="takeover"]');
      b.disabled = true;
      b.textContent = "Taking over…";
      await service.takeOver(v.chatId);
      render();
      toast(service.mode === "demo" ? "You’re handling this demo conversation." : "Conversation claimed by you.");
      break;
    }
    case "return-chat":
      await service.returnToAssistant(v.chatId);
      render();
      toast(service.mode === "demo" ? "Demo conversation returned to the assistant." : "Conversation returned to the assistant.");
      break;
    case "schedule":
      closeDrawer();
      schedule(id || undefined);
      break;
    case "visit":
      visitDetail(id);
      break;
    case "visit-lead":
      closeModal();
      leadDetail(id);
      break;
    case "visit-view":
      v.visitView = arg;
      render();
      break;
    case "reschedule":
      schedule(undefined, id);
      break;
    case "confirm-visit":
      openModal(
        "Confirm this appointment?",
        "Only confirm after checking the customer and representative can attend.",
        `<p style="font-size:12px">The appointment will be marked confirmed${service.mode === "demo" ? " in this demo" : " in the connected workspace"}. No reminder is sent by this action.</p>`,
        btn("Go back", "visit:" + id) +
          btn(service.mode === "demo" ? "Confirm in demo" : "Confirm appointment", "set-visit:Confirmed:" + id, "primary"),
      );
      break;
    case "complete-visit":
      await action("set-visit:Completed:" + id);
      break;
    case "cancel-visit":
      openModal(
        "Cancel this site visit?",
        "The appointment will remain in the visit history as cancelled. No customer message will be sent.",
        ``,
        btn("Keep visit", "close-modal") +
          btn("Cancel visit", "set-visit:Cancelled:" + id, "danger"),
      );
      break;
    case "set-visit": {
      const [status, xid] = bits,
        x = s.visits.find((x) => x.id === Number(xid));
      if (service.mode === "api") {
        await service.updateAppointment(Number(xid), status);
        location.reload();
        break;
      }
      x.status = status;
      save();
      closeModal();
      render();
      toast("Visit status updated in the demo.");
      break;
    }
    case "save-visit": {
      if (service.mode === "api") {
        await service.createAppointment(pendingVisit);
        location.reload();
        break;
      }
      if (pendingVisit.id) {
        Object.assign(
          s.visits.find((x) => x.id === pendingVisit.id),
          pendingVisit,
        );
      } else {
        s.visits.push({ ...pendingVisit, id: Date.now() });
      }
      save();
      pendingVisit = null;
      closeModal();
      go("visits");
      toast("Visit request saved. Please confirm availability with the team.");
      break;
    }
    case "property":
      propertyDetail(id);
      break;
    case "property-view":
      v.propertyView = arg;
      render();
      break;
    case "add-property":
      openModal(
        "Add your next property.",
        "Start with a name and location. Upload a brochure to prepare the rest.",
        `<form id="property-form">${field("Property name", "property-name", "", "text", "required")}${field("Location", "property-location", "", "text", 'required placeholder="e.g. Powai, Mumbai"')}<div class="info-banner">${icon("file")}Your property will be saved as a draft until its information is reviewed.</div><div class="modal-actions">${btn("Cancel", "close-modal")}<button class="btn primary">Create draft property</button></div></form>`,
      );
      break;
    case "edit-property":
      closeDrawer();
      openModal(
        "Propose a property update.",
        "Commercial information needs a source and approval before customers see it.",
        `<p style="font-size:12px;line-height:1.9">Upload a current brochure, price list or inventory sheet for ${esc(s.properties.find((p) => p.id === id).name)}. Then review the extracted details with an authorized approver.</p>`,
        btn("Cancel", "close-modal") +
          btn("Upload revised document", "upload", "primary", "upload"),
      );
      break;
    case "upload":
      upload();
      break;
    case "download-template":
      csv("property-catalog-template.csv", [
        ["configuration", "price_min_inr", "carpet_area_sqft", "possession"],
        ["2 BHK", "19500000", "780", "December 2027"],
        ["3 BHK", "26500000", "1240", "December 2027"],
      ]);
      break;
    case "document": {
      const d = s.documents.find((d) => d.id === id);
      if (d.id === 1) {
        go("review");
        break;
      }
      openModal(
        d.name,
        "Document information",
        `<div class="detail-pair"><small>PROPERTY</small>${esc(d.project)}</div><div class="detail-pair"><small>STATUS</small>${badge(d.status)}</div><div class="detail-pair"><small>VERSION / FILE</small>${d.version} · ${d.size}</div><p style="font-size:12px;line-height:1.9;margin-top:24px">${d.id === 3 ? "This sample availability update is awaiting review. Open the complete Aster Heights sample to try the field-by-field approval experience." : d.status === "Awaiting extraction" ? "The file was added to the demo list. Live extraction and file storage need the document processing backend." : "This is an illustrative document record. The complete sample source preview is available in Document Review."}</p>`,
        btn("Close", "close-modal") +
          btn("Open sample review", "nav:review", "primary"),
      );
      break;
    }
    case "publish-review": {
      s.review.price = val("review-price");
      s.review.area = val("review-area");
      s.review.possession = val("review-possession");
      s.review.availability = val("review-availability");
      s.review.checked = document.getElementById("review-confirm").checked;
      save();
      if (!s.review.checked) {
        toast("Please confirm that you checked the source and price change.");
        break;
      }
      if (
        !s.review.price.trim() ||
        !s.review.area.trim() ||
        !s.review.possession.trim() ||
        !s.review.availability.trim()
      ) {
        toast("Complete all review fields before publishing.");
        break;
      }
      openModal(
        "Publish these approved details?",
        "This updates the sample property information used throughout your demo workspace.",
        `<div class="info-banner amber">${icon("alert")}Starting price: ₹1.75 Cr → ${esc(s.review.price)}</div><p style="font-size:12px;line-height:1.8">Aster Heights · 2 BHK<br>Carpet area: ${esc(s.review.area)}<br>Possession: ${esc(s.review.possession)}<br>Availability: ${esc(s.review.availability)}</p><p class="mt" style="font-size:11px">In the live product, publication requires server-verified approval permissions. This action affects demo data only.</p>`,
        btn("Keep reviewing", "close-modal") +
          btn("Publish in demo", "confirm-publish", "primary", "check"),
      );
      break;
    }
    case "confirm-publish":
      s.review.published = true;
      s.documents[0].status = "Published";
      s.properties[0].price = s.review.price;
      s.properties[0].area = s.review.area;
      s.properties[0].possession = s.review.possession;
      s.properties[0].available =
        parseInt(s.review.availability) || s.properties[0].available;
      save();
      closeModal();
      render();
      toast("Approved property details published in the demo.");
      break;
    case "clarification":
      openModal(
        "What needs a second look?",
        "Leave a note for the person who uploaded this document.",
        `<form id="clarification-form"><div class="field"><label for="clarification-note">Your note</label><textarea id="clarification-note" placeholder="Please confirm whether the price includes parking…" required></textarea></div><div class="modal-actions">${btn("Cancel", "close-modal")}<button class="btn primary">Save clarification request</button></div></form>`,
      );
      break;
    case "versions":
      openModal(
        "What changed between versions?",
        "Aster Heights · Price list",
        `<div class="table-wrap"><table><thead><tr><th>Detail</th><th>v2 · 12 Oct</th><th>v3 · 21 Oct</th></tr></thead><tbody><tr><td>2 BHK starting price</td><td>₹1.75 Cr</td><td><strong>₹1.82 Cr</strong></td></tr><tr><td>Carpet area</td><td>780 sq ft</td><td>780 sq ft</td></tr><tr><td>Possession</td><td>Dec 2027</td><td>Dec 2027</td></tr><tr><td>Availability</td><td>18 homes</td><td>18 homes</td></tr></tbody></table></div><p class="mt" style="font-size:11px">Only the starting price changed in this sample document.</p>`,
        btn("Back to review", "close-modal"),
      );
      break;
    case "media-type":
      v.mediaType = arg;
      render();
      break;
    case "media": {
      const m = s.media.find((x) => x.id === id);
      openModal(
        m.name,
        `${esc(m.project)} · ${m.type} · Illustrative asset`,
        `${m.image ? `<img style="width:100%;height:280px;object-fit:cover;border-radius:8px" src="${m.image}" alt="${esc(m.name)}">` : `<div style="height:240px;text-align:center">${floorplan()}</div>`}<div class="mt">${badge(m.status)}</div>${field("Asset name", "media-name", m.name)}`,
        btn("Save name", "rename-media:" + id, "primary") +
          btn(
            m.status === "Archived" ? "Restore" : "Archive",
            "archive-media:" + id,
          ),
      );
      break;
    }
    case "rename-media": {
      const name = val("media-name").trim();
      if (!name) {
        toast("Please enter an asset name.");
        break;
      }
      s.media.find((x) => x.id === id).name = name;
      save();
      closeModal();
      render();
      toast("Asset renamed.");
      break;
    }
    case "archive-media": {
      const m = s.media.find((x) => x.id === id);
      m.status = m.status === "Archived" ? "Awaiting Approval" : "Archived";
      save();
      closeModal();
      render();
      toast("Media status updated.");
      break;
    }
    case "upload-media":
      openModal(
        "Add a new perspective.",
        "Preview a photo in this browser. Uploaded media starts awaiting approval.",
        `<form id="media-form"><div class="field"><label for="media-file">Photo · JPEG or PNG, up to 5 MB</label><input id="media-file" type="file" accept="image/jpeg,image/png" required></div><div class="field"><label for="media-property">Property</label>${select(
          "Property",
          s.properties.map((p) => p.name),
          "media-property",
        )}</div><div class="modal-actions">${btn("Cancel", "close-modal")}<button class="btn primary">Add demo media</button></div></form>`,
      );
      break;
    case "toggle-assistant":
      openModal(
        s.assistantActive
          ? "Pause your assistant?"
          : "Activate your assistant?",
        "This changes the assistant status in the demo workspace only.",
        `<p style="font-size:12px">${s.assistantActive ? "While paused, your team would handle incoming conversations in the live product." : "The assistant would use only published, approved property information."}</p>`,
        btn("Cancel", "close-modal") +
          btn(
            s.assistantActive ? "Pause in demo" : "Activate in demo",
            "confirm-assistant",
            "primary",
          ),
      );
      break;
    case "confirm-assistant":
      s.assistantActive = !s.assistantActive;
      save();
      closeModal();
      render();
      toast(
        s.assistantActive
          ? "Demo assistant activated."
          : "Demo assistant paused.",
      );
      break;
    case "save-greeting":
      s.assistantDraft = val("greeting").trim();
      if (!s.assistantDraft) {
        toast("Please add a welcome message.");
        break;
      }
      save();
      render();
      toast("Greeting saved as a draft.");
      break;
    case "publish-greeting":
      s.assistantDraft = val("greeting").trim();
      if (!s.assistantDraft) {
        toast("Please add a welcome message.");
        break;
      }
      openModal(
        "Publish your welcome message?",
        "New demo conversations will use this greeting.",
        `<div class="note" style="padding:20px;background:#eef5fa;border-radius:8px;font-size:12px">${esc(s.assistantDraft)}</div>`,
        btn("Keep editing", "close-modal") +
          btn("Publish in demo", "confirm-greeting", "primary"),
      );
      break;
    case "confirm-greeting":
      s.assistantLive = s.assistantDraft;
      save();
      closeModal();
      render();
      toast("Welcome message published in demo.");
      break;
    case "preview-choice":
      document.getElementById("preview-response").innerHTML =
        `<div class="bubble out mt">${esc(arg)}</div><div class="bubble mt">Great choice! Which location would you prefer: Powai, Thane or Worli?<small>Assistant preview</small></div>`;
      break;
    case "followup": {
      const f = s.followups.find((x) => x.id === id);
      if (!f.consent) {
        toast("This customer has opted out. Follow-up is blocked.");
        break;
      }
      f.status = f.status === "Paused" ? "Scheduled" : "Paused";
      save();
      render();
      toast("Demo follow-up " + f.status.toLowerCase() + ".");
      break;
    }
    case "follow-detail": {
      const f = s.followups.find((x) => x.id === id);
      openModal(
        "Follow-up details",
        f.name,
        `<p style="font-size:13px;line-height:1.9">${esc(f.template)}</p><div class="mt">${badge(f.status)}</div><p class="mt" style="font-size:12px">${f.consent ? "This sample message is shown as completed. No actual message was sent." : "No message can be scheduled because this customer opted out of WhatsApp follow-ups."}</p>`,
        btn("Close", "close-modal"),
      );
      break;
    }
    case "new-followup":
      openModal(
        "A thoughtful follow-up.",
        "Choose a customer and an approved template. This schedules a demo record only.",
        `<form id="followup-form"><div class="field"><label for="follow-customer">Customer</label><select id="follow-customer">${s.leads
          .filter((l) => l.name !== "Sana Khan")
          .map((l) => `<option value="${l.id}">${esc(l.name)}</option>`)
          .join(
            "",
          )}</select></div><div class="field"><label for="follow-template">Approved template</label>${select("Approved template", ["Still looking for your perfect home?", "Your visit is coming up", "How did your site visit go?"], "follow-template")}</div>${field("Schedule · IST", "follow-date", "2026-10-22T11:00", "datetime-local", 'required min="2026-10-21T00:00"')}<label class="check"><input type="checkbox" required>Customer consent is recorded and this template is appropriate.</label><div class="modal-actions">${btn("Cancel", "close-modal")}<button class="btn primary">Schedule demo follow-up</button></div></form>`,
      );
      break;
    case "workspace":
      v.workspaceTab = arg;
      go("workspace");
      break;
    case "invite":
      openModal(
        "Make room for your team.",
        "Prepare an invitation in the demo. No email will be sent.",
        `<form id="invite-form">${field("Full name", "invite-name", "", "text", "required")}${field("Work email", "invite-email", "", "email", "required")}<div class="field"><label for="invite-role">Role</label>${select(
          "Role",
          roles.filter((r) => r !== "Developer Administrator"),
          "invite-role",
          "Sales Representative",
        )}</div><div class="modal-actions">${btn("Cancel", "close-modal")}<button class="btn primary">Save demo invitation</button></div></form>`,
      );
      break;
    case "team": {
      const t = s.team[id];
      openModal(
        "Manage team access.",
        t.name,
        `<div class="field"><label for="team-role">Role</label>${select(
          "Role",
          roles.filter((r) => r !== "Developer Administrator"),
          "team-role",
          t.role,
        )}</div><p style="font-size:11px;line-height:1.8">This changes sample permissions only. Live role changes must be checked by your backend.</p>`,
        btn("Save role", "save-role:" + id, "primary") +
          btn(
            t.status === "Inactive" ? "Reactivate" : "Deactivate access",
            "team-access:" + id,
            "danger",
          ),
      );
      break;
    }
    case "save-role":
      s.team[id].role = val("team-role");
      save();
      closeModal();
      render();
      toast("Demo role updated.");
      break;
    case "team-access": {
      const t = s.team[id];
      openModal(
        `${t.status === "Inactive" ? "Restore" : "Deactivate"} access?`,
        `${esc(t.name)} · ${esc(t.email)}`,
        `<p style="font-size:12px">${t.status === "Inactive" ? "This team member will be marked active again." : "This team member will be marked inactive. Assigned enquiries are kept so you can reassign them."}</p>`,
        btn("Cancel", "close-modal") +
          btn("Confirm change", "confirm-access:" + id, "primary"),
      );
      break;
    }
    case "confirm-access":
      s.team[id].status =
        s.team[id].status === "Inactive" ? "Active" : "Inactive";
      save();
      closeModal();
      render();
      toast("Demo access updated.");
      break;
    case "integration": {
      const guidance =
        arg === "WhatsApp Business"
          ? [
              "Use your developer-owned business account",
              "Verify the business phone number",
              "Approve the connection and message templates",
            ]
          : arg.includes("Calendar")
            ? [
                "Choose your business calendar account",
                "Authorize availability and appointment access",
                "Select the representatives and calendars to use",
              ]
            : arg === "Email notifications"
              ? [
                  "Choose the team email that should receive alerts",
                  "Verify that address through the live backend",
                  "Select failure and handoff notifications",
                ]
              : [
                  "Choose the business account or form",
                  "Map customer name, phone and property fields",
                  "Send a test enquiry and verify it in Leads",
                ];
      openModal(
        `${esc(arg)} setup`,
        "A guided connection flow will be available when the live backend is connected.",
        guidance
          .map(
            (t, i) =>
              `<div class="setup-step"><span class="number">${i + 1}</span><span>${t}</span></div>`,
          )
          .join("") +
          `<div class="info-banner mt">${icon("shield")}No credentials are requested or stored in this preview.</div>`,
        btn("Done", "close-modal", "primary"),
      );
      break;
    }
    case "notification-toggle":
      s.settings["notify" + arg] = s.settings["notify" + arg] === false;
      save();
      render();
      toast("Demo notification preference saved.");
      break;
    case "reset-demo":
      openModal(
        "Reset the demo workspace?",
        "This restores the original sample data and clears changes you made in this browser.",
        `<p style="font-size:12px">Your real business data and WhatsApp account are not connected to this preview.</p>`,
        btn("Keep changes", "close-modal") +
          btn("Reset sample data", "confirm-reset", "danger"),
      );
      break;
    case "confirm-reset":
      s = service.reset();
      closeModal();
      render();
      toast("Original sample data restored.");
      break;
    case "search":
      showSearch();
      break;
    case "notifications":
      notifications();
      break;
    case "mark-read":
      s.unreadNotifications = false;
      save();
      closeModal();
      render();
      toast("All demo notifications marked as read.");
      break;
    case "notification-go":
      closeModal();
      await action(arg);
      break;
    case "export-leads":
      csv("breakpoint-demo-leads.csv", [
        [
          "Customer",
          "Phone",
          "Property",
          "Budget",
          "Source",
          "Status",
          "Representative",
        ],
        ...s.leads.map((l) => [
          l.name,
          l.phone,
          l.project,
          l.budget,
          l.source,
          l.status,
          l.rep,
        ]),
      ]);
      break;
    case "export-report": {
      const f = v.reportPeriod === "This week" ? 0.25 : 1;
      csv("breakpoint-demo-report.csv", [
        ["Metric", "Value", "Period"],
        ["Enquiries", Math.round(248 * f), v.reportPeriod],
        ["Qualified leads", Math.round(142 * f), v.reportPeriod],
        ["Visits scheduled", Math.round(38 * f), v.reportPeriod],
        ["Visits completed", Math.round(29 * f), v.reportPeriod],
        ["Average response", "8 seconds", v.reportPeriod],
      ]);
      break;
    }
    case "clear-leads":
      v.query = "";
      v.project = "All properties";
      v.status = "All statuses";
      v.source = "All sources";
      render();
      break;
    case "onboarding":
      openModal(
        "Let’s get your property assistant ready.",
        "Your setup guide · Explore each step in this demo.",
        `<div class="mini-progress"><span></span></div><p style="font-size:11px">5 of 7 steps illustrated in this workspace</p>${[
          ["Company details", "workspace:settings", true],
          ["Upload property documents", "nav:documents", true],
          ["Review and approve details", "nav:review", false],
          ["Connect WhatsApp", "workspace:integrations", true],
          ["Invite your sales team", "workspace:team", true],
          ["Preview your assistant", "nav:assistant", true],
          ["Activate your assistant", "nav:assistant", false],
        ]
          .map(
            ([t, a, done], i) =>
              `<div class="setup-step ${done ? "done" : ""}"><span class="number">${done ? "✓" : i + 1}</span><span>${t}</span>${btn("Open", "setup-go:" + a, "link", "arrow")}</div>`,
          )
          .join("")}`,
      );
      break;
    case "setup-go":
      closeModal();
      await action(arg);
      break;
    case "date-info":
      openModal(
        "A day in your demo workspace.",
        "The sample dashboard is set to 21 October 2026.",
        `<p style="font-size:12px;line-height:1.9">Explore a complete workday with sample enquiries, scheduled visits and a property price update. Reports include a separate period filter.</p>`,
        btn("Got it", "close-modal", "primary"),
      );
      break;
  }
}
document.addEventListener("click", async (e) => {
  const target = e.target.closest("[data-action]");
  if (!target || target.disabled) return;
  e.preventDefault();
  try {
    await action(target.dataset.action);
  } catch (err) {
    toast(err.message || "Something went wrong. Please try again.");
  }
});
const filterMap = {
  "lead-search": "query",
  "lead-project": "project",
  "lead-status": "status",
  "lead-source": "source",
  "lead-sort": "sort",
  "property-search": "propertyQuery",
  "property-status": "propertyStatus",
  "doc-search": "docQuery",
  "doc-status": "docStatus",
  "visit-status": "visitStatus",
  "media-project": "mediaProject",
  "follow-status": "followStatus",
  "report-period": "reportPeriod",
};
document.addEventListener("input", (e) => {
  const id = e.target.id;
  if (filterMap[id] && e.target.tagName === "INPUT") {
    v[filterMap[id]] = e.target.value;
    render();
  }
  if (id === "global-search") searchResults(e.target.value);
  if (id === "chat-search")
    document
      .querySelectorAll(".conversation-item")
      .forEach(
        (el) =>
          (el.hidden = !el.dataset.name.includes(e.target.value.toLowerCase())),
      );
  if (id === "greeting")
    document.getElementById("greeting-preview").textContent = e.target.value;
});
document.addEventListener("change", (e) => {
  const id = e.target.id;
  if (filterMap[id]) {
    v[filterMap[id]] = e.target.value;
    render();
  }
  if (id === "visit-lead") {
    const l = s.leads.find((l) => l.id === Number(e.target.value));
    document.getElementById("visit-property").value = l.project;
    document.getElementById("visit-rep").value =
      l.rep === "Unassigned" ? "Priya Mehta" : l.rep;
  }
});
document.addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  try {
    const demoOnlyForms = new Set([
      "add-lead-form", "property-form", "clarification-form", "invite-form",
      "settings-form",
    ]);
    if (service.mode === "api" && demoOnlyForms.has(form.id)) {
      throw Error("This form is unavailable in the connected workspace; no data was changed.");
    }
    switch (form.id) {
      case "confirm-request-form": {
        await service.confirmRequest(form.dataset.requestId, {
          projectId: val("request-project"), startsAt: new Date(val("request-start")).toISOString(),
          endsAt: new Date(val("request-end")).toISOString(),
        });
        s = service.get(); closeModal(); render(); toast("Visit confirmed by advisor"); break;
      }
      case "message-form": {
        const text = val("message").trim();
        if (!text) return;
        const b = form.querySelector("button");
        b.disabled = true;
        try {
          await service.sendMessage(v.chatId, text);
          render();
          const msgs = document.querySelector(".messages");
          msgs.scrollTop = msgs.scrollHeight;
          toast(
            service.mode === "demo"
              ? "Reply saved in demo. No WhatsApp message sent."
              : "Reply accepted by the server-controlled delivery queue.",
          );
        } catch (error) {
          b.disabled = false;
          toast(error.message);
        }
        break;
      }
      case "add-lead-form": {
        const name = val("new-lead-name").trim();
        s.leads.unshift({
          id: Date.now(),
          name,
          phone: val("new-lead-phone"),
          initials: name
            .split(" ")
            .map((x) => x[0])
            .join("")
            .slice(0, 2),
          project: val("new-lead-project"),
          budget: val("new-lead-budget"),
          source: "Website",
          status: "New",
          rep: "Unassigned",
          activity: "Just now",
          location: s.properties.find((p) => p.name === val("new-lead-project"))
            .location,
          bhk: "To be confirmed",
          purpose: "To be confirmed",
          timeline: "To be confirmed",
          unread: 0,
        });
        save();
        closeModal();
        render();
        toast("Demo enquiry added.");
        break;
      }
      case "visit-form": {
        const l = s.leads.find((l) => l.id === Number(val("visit-lead")));
        pendingVisit = {
          id: Number(form.dataset.id) || undefined,
          lead: l.id,
          name: l.name,
          project: val("visit-property"),
          date: val("visit-date"),
          time: val("visit-time"),
          rep: val("visit-rep"),
          status: "Pending confirmation",
        };
        openModal(
          "Does this visit request look right?",
          "Your representative will still need to confirm availability.",
          `<div class="detail-pair"><small>CUSTOMER & PROPERTY</small>${esc(pendingVisit.name)}<br>${esc(pendingVisit.project)}</div><div class="detail-pair"><small>REQUESTED DATE & TIME · IST</small>${pendingVisit.date} · ${pages.formatTime(pendingVisit.time)}</div><div class="detail-pair"><small>REPRESENTATIVE</small>${esc(pendingVisit.rep)}</div>`,
          btn("Edit request", "schedule:" + l.id) +
            btn("Save request", "save-visit", "primary"),
        );
        break;
      }
      case "upload-form": {
        const fs = document.getElementById("upload-files").files.length
          ? document.getElementById("upload-files").files
          : pendingFiles;
        if (!fs?.length) {
          toast("Choose at least one file.");
          return;
        }
        for (const f of fs) {
          if (f.size > 20 * 1024 * 1024)
            throw Error(`${esc(f.name)} exceeds the 20 MB limit.`);
          if (!/\.(pdf|xlsx?|csv|docx?|png|jpe?g)$/i.test(f.name))
            throw Error("Use PDF, Excel, CSV, Word or image files.");
        }
        if (service.mode === "api") {
          for (const f of fs) {
            if (f.type.startsWith("image/"))
              await service.uploadMedia(f, val("upload-property"));
            else await service.uploadDocument(f, val("upload-property"));
          }
          location.reload();
          break;
        }
        for (const f of fs)
          s.documents.unshift({
            id: Date.now() + Math.random(),
            name: f.name,
            project: val("upload-property"),
            type: f.name.split(".").pop().toUpperCase(),
            date: "21 Oct 2026",
            by: "Kavya Rao",
            status: "Awaiting extraction",
            version: "v1",
            size: (f.size / 1024 / 1024).toFixed(1) + " MB",
          });
        save();
        closeModal();
        go("documents");
        toast(
          "Files added to the demo list. Live extraction is not connected.",
        );
        break;
      }
      case "property-form":
        s.properties.push({
          id: Date.now(),
          name: val("property-name").trim(),
          location: val("property-location"),
          config: "To be reviewed",
          price: "Not published",
          area: "Awaiting brochure",
          status: "Draft",
          image: "property-1.jpg",
          available: 0,
          leads: 0,
          tag: "A NEW CHAPTER",
          possession: "To be confirmed",
        });
        save();
        closeModal();
        render();
        toast("Draft property created. Add documents to prepare its details.");
        break;
      case "clarification-form":
        s.documents[0].status = "Changes Requested";
        s.review.clarification = val("clarification-note");
        save();
        closeModal();
        go("documents");
        toast("Clarification request saved in the demo. No notification sent.");
        break;
      case "media-form": {
        const file = document.getElementById("media-file").files[0];
        if (!file) return;
        if (file.size > 5 * 1024 * 1024)
          throw Error("Please choose an image under 5 MB.");
        if (!["image/jpeg", "image/png"].includes(file.type))
          throw Error("Please choose a JPEG or PNG image.");
        const project = val("media-property");
        if (service.mode === "api") {
          await service.uploadMedia(file, project);
          location.reload();
          break;
        }
        const reader = new FileReader();
        reader.onload = () => {
          s.media.push({
            id: Date.now(),
            name: file.name,
            project,
            type: "Photos",
            image: reader.result,
            status: "Awaiting Approval",
          });
          save();
          closeModal();
          render();
          toast("Image added to this demo session for review.");
        };
        reader.readAsDataURL(file);
        break;
      }
      case "followup-form": {
        const l = s.leads.find((x) => x.id === Number(val("follow-customer")));
        if (service.mode === "api") {
          await service.createFollowup(l.id, val("follow-template"), val("follow-date"));
          location.reload();
          break;
        }
        if (
          s.followups.some(
            (f) =>
              f.name === l.name &&
              f.status === "Scheduled" &&
              f.when.startsWith(val("follow-date").slice(0, 10)),
          )
        )
          throw Error("Only one follow-up per customer per day is permitted.");
        s.followups.push({
          id: Date.now(),
          name: l.name,
          project: l.project,
          template: val("follow-template"),
          when: val("follow-date").replace("T", " · "),
          status: "Scheduled",
          consent: true,
        });
        save();
        closeModal();
        render();
        toast("Demo follow-up scheduled. No message will be sent.");
        break;
      }
      case "invite-form": {
        const email = val("invite-email").trim();
        if (s.team.some((x) => x.email.toLowerCase() === email.toLowerCase()))
          throw Error("This email already belongs to a team member.");
        s.team.push({
          name: val("invite-name").trim(),
          email,
          role: val("invite-role"),
          leads: 0,
          status: "Draft invitation",
        });
        save();
        closeModal();
        render();
        toast("Demo invitation saved. No email was sent.");
        break;
      }
      case "settings-form":
        s.company = val("company-name").trim() || "Aster Living";
        s.settings.hours = val("business-hours");
        s.settings.email = val("notification-email");
        s.settings.retention = val("retention");
        save();
        render();
        toast("Demo business settings saved.");
        break;
    }
  } catch (err) {
    toast(err.message || "Please check your information and try again.");
  }
});
document.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    showSearch();
  }
  if (e.key === "Escape") closeDrawer();
  const d = document.querySelector(".drawer");
  if (d && e.key === "Tab") {
    const els = [
      ...d.querySelectorAll("button,a,input,select,textarea"),
    ].filter((x) => !x.disabled);
    const first = els[0],
      last = els.at(-1);
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  }
});
document.addEventListener("dragover", (e) => {
  if (e.target.closest("#dropzone")) {
    e.preventDefault();
    e.target.closest("#dropzone").style.borderColor = "#5085a8";
  }
});
document.addEventListener("drop", (e) => {
  if (e.target.closest("#dropzone")) {
    e.preventDefault();
    upload(e.dataTransfer.files);
  }
});
render();
