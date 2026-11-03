import {
  icon,
  esc,
  btn,
  badge,
  avatar,
  select,
  field,
  metric,
  head,
  panel,
  empty,
  architecture,
  floorplan,
} from "./ui.js";
import { statusOptions } from "./data.js";
const dateButton = () =>
  btn("21 October 2026", "date-info", "date-control", "calendar");
const person = (l) =>
  `<button class="hover-link person" data-action="lead:${l.id}">${avatar(l.name)}<span><b>${esc(l.name)}</b><small>${esc(l.phone)}</small></span></button>`;
const leadRows = (ls) =>
  ls
    .map(
      (l) =>
        `<tr><td>${person(l)}</td><td>${esc(l.project)}</td><td>${esc(l.budget)}</td><td>${esc(l.source)}</td><td>${badge(l.status)}</td><td>${esc(l.rep)}</td><td>${l.activity}</td><td><button class="icon-btn" aria-label="Open ${esc(l.name)}" data-action="lead:${l.id}">${icon("chevron")}</button></td></tr>`,
    )
    .join("");
export function home(s) {
  return (
    head(
      "A little clarity for your day.",
      "Your enquiries, your team, your next opportunities.",
      dateButton(),
    ) +
    `<section class="welcome"><div class="welcome-copy"><div class="eyebrow">YOUR PROPERTY WORKSPACE</div><h2>Good morning, Kavya.</h2><p>Your assistant has been keeping the conversation going.<br>Here’s where your personal touch can make a difference.</p>${btn("See what needs attention", "nav:leads", "", "arrow")}</div>${architecture()}</section><div class="metrics">${metric("New enquiries", "24", "<b>↑ 12%</b> vs. last week", "users")}${metric("Qualified leads", "18", "<b>↑ 8%</b> vs. last week", "check")}${metric("Upcoming visits", s.visits.filter((v) => v.status !== "Cancelled" && v.status !== "Completed").length, "Across your 3 properties", "calendar")}${metric("Needs your attention", s.leads.filter((l) => l.status === "Needs Follow-up").length, "A conversation worth continuing", "chat", true)}</div><div class="grid-2">${panel(
      "A little attention goes a long way",
      "Customers who would love to hear from your team.",
      s.leads
        .filter(
          (l) =>
            l.status === "Needs Follow-up" ||
            l.status === "Site Visit Requested",
        )
        .map(
          (l) =>
            `<div class="attention-row">${avatar(l.name)}<div class="text"><b>${esc(l.name)}</b><small>${l.status === "Site Visit Requested" ? "Would like to visit The Grove" : "Asked to speak with your sales team"}</small></div>${btn("Open chat", "chat:" + l.id, "link", "arrow")}</div>`,
        )
        .join(""),
      `<span class="count-label">3</span>`,
    )}${panel(
      "Coming up next",
      "Site visits · All times IST",
      s.visits
        .slice(0, 3)
        .map(
          (v) =>
            `<div class="attention-row"><div class="date-box">${v.date.slice(-2)}<small>OCT</small></div><div class="text"><b>${v.name}</b><small>${v.project} · ${formatTime(v.time)}</small></div>${badge(v.status === "Confirmed" ? "Confirmed" : "Pending")}</div>`,
        )
        .join(""),
      btn("View all", "nav:visits", "link", "arrow"),
    )}</div><div class="grid-2 mt">${panel(
      "Conversations in motion",
      "A quick look at the latest enquiries.",
      `<div class="table-wrap"><table><tbody>${s.leads
        .slice(0, 3)
        .map(
          (l) =>
            `<tr><td>${person(l)}</td><td>${esc(l.project)}</td><td>${badge(l.status === "Needs Follow-up" ? "Needs you" : "Assistant")}</td><td>${btn("View", "chat:" + l.id, "link")}</td></tr>`,
        )
        .join("")}</tbody></table></div>`,
      btn("Open inbox", "nav:inbox", "link", "arrow"),
    )}${panel(
      "Where enquiries begin",
      "Your lead sources this week.",
      `<div class="panel-body">${[
        ["Meta Ads", 46],
        ["Website", 28],
        ["WhatsApp", 18],
        ["Google Forms", 8],
      ]
        .map(
          ([n, v]) =>
            `<div class="bar-row"><span>${n}</span><div class="bar-track"><span style="width:${v * 1.8}%"></span></div><span>${v}%</span></div>`,
        )
        .join("")}</div>`,
    )}</div><div class="assistant-strip">${icon("shield")}<div><b>${s.assistantActive ? "Your WhatsApp assistant is active." : "Your WhatsApp assistant is paused."}</b> ${s.assistantActive ? "Ready to help, even after your team heads home." : "New conversations need your sales team."}</div>${btn("Manage assistant", "nav:assistant", "link", "arrow")}</div>`
  );
}
export function leads(s, v) {
  let ls = s.leads.filter(
    (l) =>
      (!v.query ||
        `${esc(l.name)} ${esc(l.phone)} ${esc(l.project)}`
          .toLowerCase()
          .includes(v.query.toLowerCase())) &&
      (!v.status || v.status === "All statuses" || l.status === v.status) &&
      (!v.project ||
        v.project === "All properties" ||
        l.project === v.project) &&
      (!v.source || v.source === "All sources" || l.source === v.source),
  );
  if (v.sort === "Oldest first") ls = ls.toReversed();
  return (
    head(
      "Every enquiry. One clear view.",
      "Understand what each customer is looking for, and help them take the next step.",
      btn("Add lead", "add-lead", "primary", "plus"),
    ) +
    `<div class="filterbar"><div class="input-wrap">${icon("search")}<input id="lead-search" placeholder="Search name or phone number" aria-label="Search leads" value="${esc(v.query || "")}"></div>${select("Property", ["All properties", ...s.properties.map((p) => p.name)], "lead-project", v.project)}${select("Status", ["All statuses", ...statusOptions], "lead-status", v.status)}${select("Source", ["All sources", "Meta Ads", "Website", "WhatsApp", "Google Forms"], "lead-source", v.source)}${select("Sort", ["Newest first", "Oldest first"], "lead-sort", v.sort)}${btn("Export", "export-leads", "", "download")}</div><section class="panel"><div class="panel-head"><h2>All enquiries <span class="count-label">${ls.length}</span></h2><small class="muted">${s.runtimeMode === "api" ? "Live workspace" : "Demo workspace · October 2026"}</small></div>${ls.length ? `<div class="table-wrap"><table><thead><tr>${["Customer", "Interested property", "Budget", "Source", "Status", "Assigned to", "Last activity", ""].map((t) => `<th>${t}</th>`).join("")}</tr></thead><tbody>${leadRows(ls)}</tbody></table></div><div class="table-footer"><span>Showing ${ls.length} of ${s.leads.length} enquiries</span><span>All enquiries loaded</span></div>` : empty("No matching enquiries", "Try another name, property or status.", btn("Clear filters", "clear-leads"))}</section><div class="info-banner mt">${icon("shield")}Your assistant qualifies each enquiry using the questions you choose. Your team stays in control of the next step.</div>`
  );
}
export function inbox(s, v) {
  const l = s.leads.find((l) => l.id === v.chatId) || s.leads[0],
    owned = s.handled[l.id];
  return (
    head(
      "Good conversations start here.",
      "Give every customer a helpful answer, with your team always one step away.",
      badge(s.runtimeMode === "api" ? "Conversations" : "Demo conversations"),
    ) +
    `<div class="inbox"><aside class="conversation-list"><div class="input-wrap">${icon("search")}<input placeholder="Find a conversation" id="chat-search" aria-label="Find a conversation"></div>${s.leads
      .slice(0, 6)
      .map(
        (x) =>
          `<button class="conversation-item ${x.id === l.id ? "active" : ""}" data-action="chat:${x.id}" data-name="${x.name.toLowerCase()}">${avatar(x.name)}<div class="preview"><span class="time">${x.activity.split(" ago")[0]}</span><b>${esc(x.name)}</b><small>${s.runtimeMode === "api" ? esc((s.chats[x.id] || []).at(-1)?.text || "No messages yet") : x.id === 1 ? "Could someone help me with pricing?" : x.id === 3 ? "Perfect, see you at the site!" : "I’d love to know more about the homes."}</small></div></button>`,
      )
      .join(
        "",
      )}</aside><section class="chat-main"><div class="chat-head">${avatar(l.name)}<div><b>${esc(l.name)}</b><small>${esc(l.phone)} · ${esc(l.project)}</small></div>${badge(owned ? "With your team" : "Assistant")}</div><div class="messages">${
      s.runtimeMode === "api"
        ? (s.chats[l.id] || []).length
          ? (s.chats[l.id] || []).map((m) => `<div class="bubble ${m.by === "Customer" ? "" : "out"}">${m.by !== "Customer" ? `<span class="by">${esc(m.by)}</span>` : ""}${esc(m.text)}<small>${m.at}</small></div>`).join("")
          : `<p style="font-size:12px;color:#8595a2;text-align:center;margin:30px 0">No messages yet in this conversation.</p>`
        : `<div class="chat-date">TODAY · 21 OCTOBER</div><div class="bubble">Hi! I’m interested in a ${esc(l.bhk)} at ${esc(l.project)}. Could you share some details?<small>10:12 AM</small></div><div class="bubble out"><span class="by">${icon("assistant").replace('class="icon"', 'class="icon" style="width:10px;height:10px;vertical-align:middle"')} WhatsApp Assistant</span>Of course! ${esc(l.project)} has thoughtfully designed homes in ${esc(l.location)}. May I know your preferred budget?<small>10:12 AM · ✓✓</small></div><div class="bubble">Around ${esc(l.budget)}. We’re looking to buy ${l.timeline === "Exploring" ? "after exploring a few options" : l.timeline.toLowerCase()}.<small>10:14 AM</small></div><div class="bubble out"><span class="by">WhatsApp Assistant</span>That helps! Here’s a home you might like.<div class="chat-card"><img src="${s.properties.find((p) => p.name === l.project)?.image || "property-1.jpg"}" alt="Illustrative ${esc(l.project)} property"><div><strong>${esc(l.project)} · ${esc(l.bhk)}</strong><br>${esc(l.location)} · Brochure available</div></div><small>10:14 AM · ✓✓</small></div><div class="bubble">Could someone from your team help me with pricing and a site visit?<small>10:16 AM</small></div>${(s.chats[l.id] || []).map((m) => `<div class="bubble out"><span class="by">${esc(m.by)} · demo reply</span>${esc(m.text)}<small>${m.at} · Saved in demo</small></div>`).join("")}`
    }</div><div class="takeover">${icon(owned ? "users" : "assistant")}<span>${owned ? "You are handling this conversation." : "The assistant is handling this conversation."}</span>${btn(owned ? "Return to assistant" : "Take over conversation", owned ? "return-chat" : "takeover", owned ? "small" : "small primary")}</div><form class="composer" id="message-form"><input id="message" aria-label="Your reply" placeholder="${owned ? "Write your reply…" : "Take over to write a reply…"}" ${owned ? "" : "disabled"} autocomplete="off"><button class="btn primary" aria-label="Send reply" ${owned ? "" : "disabled"}>${icon("send")}</button></form></section><aside class="customer-side">${avatar(l.name)}<h3>${esc(l.name)}</h3><p>${esc(l.phone)}</p><div class="detail-pair"><small>STATUS</small>${badge(l.status)}</div><div class="detail-pair"><small>INTERESTED IN</small>${esc(l.project)} · ${esc(l.bhk)}</div><div class="detail-pair"><small>BUDGET</small>${esc(l.budget)}</div><div class="detail-pair"><small>BUYING TIMELINE</small>${esc(l.timeline)}</div><div class="detail-pair"><small>ASSIGNED TO</small>${esc(l.rep)}</div>${btn("Request a site visit", "schedule:" + l.id, "", "calendar")}${btn("View customer", "lead:" + l.id, "link", "arrow")}${s.runtimeMode === "api" ? "" : '<p class="mt">Demo conversation · No WhatsApp messages are sent.</p>'}</aside></div>`
  );
}
export const formatTime = (t) => {
  const [h, m] = t.split(":").map(Number);
  return `${h % 12 || 12}:${String(m).padStart(2, "0")} ${h >= 12 ? "PM" : "AM"}`;
};
export function visits(s, v) {
  return (
    head(
      "Make room for a visit.",
      "Turn a promising conversation into a place they can picture calling home.",
      btn("Schedule visit", "schedule", "primary", "plus"),
    ) +
    `<div class="info-banner">${icon("calendar")}<span>Your calendar isn’t connected. Request a time, then confirm it with your representative.</span>${btn("Connect calendar", "workspace:integrations", "link", "arrow")}</div><div class="filterbar"><div class="segmented"><button class="${v.visitView === "calendar" ? "active" : ""}" data-action="visit-view:calendar">Calendar</button><button class="${v.visitView === "list" ? "active" : ""}" data-action="visit-view:list">List view</button></div>${select("Visit status", ["All visits", "Confirmed", "Pending confirmation", "Completed", "Cancelled"], "visit-status", v.visitStatus)}<span style="margin-left:auto;font-size:11px;color:#80909c">All times in IST</span></div>${
      v.visitView === "calendar"
        ? `<section class="panel calendar-panel"><div class="panel-head"><h2>October 2026</h2><span class="tag">This month</span></div><div class="calendar">${["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((d) => `<div class="day-head">${d}</div>`).join("")}${Array.from(
            { length: 35 },
            (_, i) => {
              const d = i - 2;
              return `<div class="day ${d < 1 || d > 31 ? "muted" : ""} ${d === 21 ? "today" : ""}"><span>${d < 1 ? 30 + d : d > 31 ? d - 31 : d}</span>${s.visits
                .filter(
                  (x) =>
                    Number(x.date.slice(-2)) === d &&
                    x.date.startsWith("2026-10") &&
                    (!v.visitStatus ||
                      v.visitStatus === "All visits" ||
                      x.status === v.visitStatus),
                )
                .map(
                  (x) =>
                    `<button class="cal-event ${x.status !== "Confirmed" ? "amber" : ""}" data-action="visit:${x.id}">${formatTime(x.time)}<br><strong>${esc(x.name)}</strong><br>${esc(x.project)}</button>`,
                )
                .join("")}</div>`;
            },
          ).join("")}</div></section>`
        : panel(
            "All site visits",
            "Confirm each appointment directly with your team.",
            `<div class="table-wrap"><table><thead><tr><th>Customer</th><th>Property</th><th>Date & time</th><th>Representative</th><th>Status</th><th></th></tr></thead><tbody>${
              s.visits
                .filter(
                  (x) =>
                    !v.visitStatus ||
                    v.visitStatus === "All visits" ||
                    x.status === v.visitStatus,
                )
                .map(
                  (x) =>
                    `<tr><td><strong>${esc(x.name)}</strong></td><td>${esc(x.project)}</td><td>${x.date.slice(-2)} Oct · ${formatTime(x.time)}</td><td>${esc(x.rep)}</td><td>${badge(x.status)}</td><td>${btn("Manage", "visit:" + x.id, "small")}</td></tr>`,
                )
                .join("") ||
              '<tr><td colspan="6">No visits in this view.</td></tr>'
            }</tbody></table></div>`,
          )
    }<div class="assistant-strip">${icon("chat")}<span>Visit reminders use approved templates and are only sent to customers who have opted in.</span>${btn("View follow-ups", "nav:followups", "link", "arrow")}</div>`
  );
}
export function properties(s, v) {
  let ps = s.properties.filter(
    (p) =>
      (!v.propertyQuery ||
        `${esc(p.name)} ${esc(p.location)}`
          .toLowerCase()
          .includes(v.propertyQuery.toLowerCase())) &&
      (!v.propertyStatus ||
        v.propertyStatus === "All statuses" ||
        p.status === v.propertyStatus),
  );
  return (
    head(
      "Homes worth knowing about.",
      "Keep every property detail clear, accurate and ready for the next conversation.",
      btn("Add property", "add-property", "primary", "plus"),
    ) +
    `<div class="filterbar"><div class="input-wrap">${icon("search")}<input id="property-search" aria-label="Search properties" placeholder="Search properties or locations" value="${esc(v.propertyQuery || "")}"></div>${select("Property status", ["All statuses", "Published", "Awaiting Approval", "Draft"], "property-status", v.propertyStatus)}<div class="segmented" style="margin-left:auto"><button aria-label="Grid view" data-action="property-view:grid" class="${v.propertyView === "grid" ? "active" : ""}">${icon("grid")}</button><button aria-label="List view" data-action="property-view:list" class="${v.propertyView === "list" ? "active" : ""}">${icon("list")}</button></div></div><div class="property-grid ${v.propertyView === "list" ? "list" : ""}">${ps.map((p) => `<article class="property-card"><div class="property-image"><img src="${p.image}" alt="Illustrative ${esc(p.name)} home">${badge(p.status)}</div><div class="property-info"><div class="eyebrow">${p.tag || "A NEW CHAPTER"}</div><h2>${esc(p.name)}</h2><p>${esc(p.location)}</p><div class="property-facts"><div><strong>${esc(p.price)}</strong><small>Starting from</small></div><div><strong style="font-size:13px">${esc(p.config)}</strong><small>${esc(p.area)}</small></div></div><div class="property-actions"><p>${p.available} homes available</p>${btn("Explore property", "property:" + p.id, "link", "arrow")}</div></div></article>`).join("")}</div>${ps.length ? "" : empty("No properties found", "Try a different search or status.")}<div class="info-banner mt">${icon("shield")}Only published, approved information is used in customer conversations. Property photography is illustrative in this demo.</div>`
  );
}
export function documents(s, v) {
  const ds = s.documents.filter(
    (d) =>
      (!v.docStatus ||
        v.docStatus === "All documents" ||
        d.status === v.docStatus) &&
      (!v.docQuery || d.name.toLowerCase().includes(v.docQuery.toLowerCase())),
  );
  return (
    head(
      "Your documents. Put to work.",
      "Upload once. Review the details. Keep your property information up to date.",
      btn("Upload documents", "upload", "primary", "upload"),
    ) +
    `<div class="dropzone" id="dropzone"><div class="drop-icon">${icon("upload")}</div><div><h3>An Excel or CSV sheet works best.</h3><p>List each unit configuration as its own row and every one comes through automatically — ${btn("download a ready-made template", "download-template", "link", "download")}. PDF, Word and images work too, with a quick manual check during review. Up to 20 MB each.</p></div>${btn("Choose files", "upload", "", "plus")}</div><div class="filterbar"><div class="input-wrap">${icon("search")}<input id="doc-search" aria-label="Search documents" placeholder="Find a document" value="${esc(v.docQuery || "")}"></div>${select("Document status", ["All documents", "Ready for Review", "Published", "Changes Requested", "Awaiting extraction"], "doc-status", v.docStatus)}${btn(`${s.documents.filter((d) => d.status === "Ready for Review").length} ready for review`, "nav:review", "link", "check")}</div><section class="panel"><div class="table-wrap"><table><thead><tr>${["Document", "Property", "Uploaded", "By", "Status", "Version", ""].map((t) => `<th>${t}</th>`).join("")}</tr></thead><tbody>${ds.map((d) => `<tr><td><div class="person"><span class="doc-icon">${d.type}</span><span><b>${esc(d.name)}</b><small>${d.size}</small></span></div></td><td>${esc(d.project)}</td><td>${d.date}</td><td>${d.by}</td><td>${badge(d.status)}</td><td>${d.version}</td><td>${btn(d.status === "Ready for Review" ? "Review details" : "View details", "document:" + d.id, "link", "arrow")}</td></tr>`).join("") || '<tr><td colspan="7">No matching documents.</td></tr>'}</tbody></table></div></section><div class="grid-even mt">${panel("A simple path to accurate answers", "", `<div class="panel-body"><div class="flow" style="margin:0"><div><span class="tag">01</span><h3 class="mt">Upload</h3><p style="font-size:11px;margin-top:5px">Add your latest files.</p></div><div class="flow-arrow">→</div><div><span class="tag">02</span><h3 class="mt">Review</h3><p style="font-size:11px;margin-top:5px">Check extracted details.</p></div><div class="flow-arrow">→</div><div><span class="tag">03</span><h3 class="mt">Publish</h3><p style="font-size:11px;margin-top:5px">Approve what customers see.</p></div></div></div>`)}${panel("Your approval comes first", "", `<div class="panel-body"><p style="font-size:12px;line-height:1.9">New prices and property details stay in review until an authorized person approves them. Your assistant keeps using the last approved version.</p>${btn("Review pending updates", "nav:review", "link mt", "arrow")}</div>`)}</div>`
  );
}
export function review(s) {
  if (s.runtimeMode === "api") {
    const staged = s.documents.filter((document) =>
      ["STAGED", "REVIEWED"].includes(document.status),
    );
    return (
      head(
        "A second look. Then it’s ready.",
        "Review is server-enforced. Select a staged document from Documents to inspect its extracted fields.",
        btn("Back to documents", "nav:documents", "", "file"),
      ) +
      empty(
        staged.length ? `${staged.length} document(s) await review` : "Nothing is awaiting review",
        staged.length
          ? "Open a staged document from the Documents table. Publication remains unavailable until every field is reviewed."
          : "Upload a supported catalog file to create a versioned review set.",
        btn("Open documents", "nav:documents", "primary", "file"),
      )
    );
  }
  const r = s.review;
  return (
    head(
      "A second look. Then it’s ready.",
      "Check the source, confirm the changes and choose what your customers see.",
      btn("Back to documents", "nav:documents", "", "file"),
    ) +
    `<div class="info-banner ${r.published ? "" : "amber"}">${icon(r.published ? "check" : "alert")}<span>${r.published ? "This update has been published in the demo workspace. No live property data was changed." : "Price change detected. Aster Heights starts at ₹1.82 Cr in this document, up from ₹1.75 Cr."}</span>${badge(r.published ? "Published" : "Needs approval")}</div><div class="review-grid"><section class="document-stage"><div class="document-toolbar"><span>Aster Heights · Price list.pdf</span><span>Page 1 of 2 · v3</span></div><div class="paper"><div class="paper-mark">ASTER LIVING</div><h2>Aster Heights.<br>A higher quality of everyday.</h2><p>Powai, Mumbai<br>Revised price list · Effective 21 October 2026</p><table><thead><tr><th>Configuration</th><th>Carpet area</th><th>Starting price</th></tr></thead><tbody><tr class="price-row"><td>2 BHK</td><td>780 sq ft</td><td>₹1.82 Cr</td></tr><tr><td>3 BHK</td><td>1,240 sq ft</td><td>₹2.65 Cr</td></tr></tbody></table><p style="margin-top:30px">Proposed possession: December 2027<br>Available inventory: 18 homes<br>Amenities: Clubhouse, pool, landscaped gardens</p><p style="margin-top:22px;color:#9aa399;font-size:8px">Illustrative source document for this demo. Prices are sample data and exclude applicable taxes and charges.</p><div class="paper-footer">ASTER LIVING · SALES INFORMATION · 01</div></div></section><section class="panel"><div class="panel-head"><div><h2>Details to review</h2><p>Extracted from document v3 · Sample data</p></div>${badge(r.published ? "Published" : "Ready for Review")}</div><div class="panel-body"><div class="review-field"><label>PROJECT NAME<span class="review-status">✓ Matches</span></label><strong style="font-size:12px">Aster Heights · Powai, Mumbai</strong><small>Source: page 1, project heading</small></div><div class="review-field conflict"><label for="review-price">STARTING PRICE · 2 BHK<span style="color:#a27736">Changed</span></label><input id="review-price" value="${esc(r.price)}" ${r.published ? "disabled" : ""}><small>Previously ₹1.75 Cr → Extracted ₹1.82 Cr · Page 1, price table</small></div>${[
      ["CARPET AREA", "area", r.area, "Page 1, price table"],
      ["POSSESSION", "possession", r.possession, "Page 1, project details"],
      [
        "AVAILABILITY",
        "availability",
        r.availability,
        "Page 1, available inventory",
      ],
    ]
      .map(
        ([label, key, val, source]) =>
          `<div class="review-field"><label for="review-${key}">${label}<span class="review-status">✓ Matches</span></label><input id="review-${key}" value="${esc(val)}" ${r.published ? "disabled" : ""}><small>Source: ${source}</small></div>`,
      )
      .join(
        "",
      )}<label class="check"><input id="review-confirm" type="checkbox" ${r.checked ? "checked" : ""} ${r.published ? "disabled" : ""}>I checked these details against the source, including the price change.</label><div style="font-size:10px;color:#8a98a3">Reviewing as Kavya Rao · Developer Administrator</div><div class="review-actions">${btn("Request clarification", "clarification", "small", "", r.published ? "disabled" : "")}${btn(r.published ? "Published in demo" : "Publish approved updates", "publish-review", "primary small", "check", r.published ? "disabled" : "")}</div><div style="border-top:1px solid #e7edf1;margin-top:20px;padding-top:14px;display:flex;justify-content:space-between"><span style="font-size:10px;color:#8595a2">Version 3 · uploaded today</span>${btn("Compare versions", "versions", "link")}</div></div></section></div>`
  );
}
export function media(s, v) {
  const ms = s.media.filter(
    (m) =>
      (!v.mediaType || v.mediaType === "All media" || m.type === v.mediaType) &&
      (!v.mediaProject ||
        v.mediaProject === "All properties" ||
        m.project === v.mediaProject),
  );
  return (
    head(
      "Show them a place to belong.",
      "The photos, floor plans and brochures behind your property conversations.",
      btn("Upload media", "upload-media", "primary", "upload"),
    ) +
    `<div class="filterbar"><div class="segmented">${["All media", "Photos", "Floor plans"].map((t) => `<button data-action="media-type:${t}" class="${(v.mediaType || "All media") === t ? "active" : ""}">${t}</button>`).join("")}</div>${select("Media property", ["All properties", ...s.properties.map((p) => p.name)], "media-project", v.mediaProject)}<small class="muted" style="margin-left:auto">${ms.length} assets</small></div><div class="media-grid">${ms.map((m) => `<article class="media-item"><button class="media-image" style="border:0;width:100%;padding:0" data-action="media:${m.id}" aria-label="Preview ${esc(m.name)}">${m.image ? `<img src="${m.image}" alt="${esc(m.name)}">` : floorplan()}</button><div class="media-caption"><div><h3>${esc(m.name)}</h3><p>${esc(m.project)} · ${m.type}</p>${badge(m.status)}</div><button class="icon-btn" aria-label="Manage ${esc(m.name)}" data-action="media:${m.id}">${icon("more")}</button></div></article>`).join("")}</div>${ms.length ? "" : empty("Nothing in this collection yet", "Add photos or floor plans to bring your property to life.", btn("Upload media", "upload-media"))}<div class="info-banner mt">${icon("shield")}Only approved media is available to the WhatsApp assistant. All images shown here are illustrative.</div>`
  );
}
export function assistant(s) {
  return (
    head(
      "A warm welcome, every time.",
      "Make the assistant sound like your business. We’ll take care of the complexity.",
      btn(
        s.assistantActive ? "Pause assistant" : "Activate assistant",
        "toggle-assistant",
        "",
        "pause",
      ),
    ) +
    `<div class="grid-2"><div class="stack">${panel("Your assistant, at a glance", "", `<div class="panel-body"><div class="setting-row" style="padding-top:0"><div><h3>WhatsApp property assistant</h3><p>Answers with approved property information only.</p></div>${badge(s.assistantActive ? "Active" : "Paused")}</div><div class="setting-row"><div><h3>Published configuration</h3><p>${s.assistantDraft === s.assistantLive ? "Your latest greeting is published in this demo." : "You have unpublished greeting changes."}</p></div>${badge(s.assistantDraft === s.assistantLive ? "Published" : "Draft changes")}</div></div>`)}${panel("Start the conversation", "A greeting that feels personal, even before your team steps in.", `<div class="panel-body"><div class="field"><label for="greeting">Welcome message</label><textarea id="greeting" rows="4">${esc(s.assistantDraft)}</textarea><small>This is the first message a new customer sees.</small></div><div style="display:flex;gap:8px">${btn("Save draft", "save-greeting", "", "check")}${btn("Publish greeting", "publish-greeting", "primary")}</div></div>`)}${panel("Get to know your customer", "Five simple questions. A much better recommendation.", `<div class="panel-body">${["Preferred location", "Home configuration", "Comfortable budget", "Buying purpose", "Purchase timeline"].map((q, i) => `<div class="question"><span style="color:#90a2af;font-size:10px">0${i + 1}</span>${q}<small>Required</small>${icon("check")}</div>`).join("")}</div>`)}${panel("Know when a person should step in", "", `<div class="panel-body"><div class="setting-row"><div><h3>When a customer asks for your team</h3><p>Routes to the assigned sales representative.</p></div>${badge("Always on")}</div><div class="setting-row"><div><h3>Pricing exceptions or unclear answers</h3><p>Your team handles discounts and uncertain details.</p></div>${badge("Always on")}</div><div class="setting-row"><div><h3>Outside business hours</h3><p>Collect the request and let the team know.</p></div>${btn("Edit hours", "workspace:settings", "link")}</div></div>`)}</div><div><section class="panel"><div class="panel-head"><div><h2>A customer’s view</h2><p>Interactive preview · no messages sent</p></div></div><div class="phone"><div class="phone-top">${avatar("Aster Living")}<div>Aster Living<small>Property enquiries</small></div></div><div class="phone-body"><div class="chat-date">TODAY</div><div class="bubble" id="greeting-preview">${esc(s.assistantDraft)}</div>${["1 BHK", "2 BHK", "3 BHK"].map((x) => `<button class="phone-choice" data-action="preview-choice:${x}">${x}</button>`).join("")}<div id="preview-response"></div></div></div><p style="font-size:10px;text-align:center;margin:20px 25px 25px;line-height:1.8">A little clarity at every step.<br>Only your approved properties are recommended.</p></section><div class="info-banner mt">${icon("shield")}Your assistant never negotiates prices or offers unauthorized discounts.</div></div></div>`
  );
}
export function followups(s, v) {
  const fs = s.followups.filter(
    (f) =>
      !v.followStatus ||
      v.followStatus === "All follow-ups" ||
      f.status === v.followStatus,
  );
  return (
    head(
      "Stay in touch. Thoughtfully.",
      "The right message, at the right moment. Always with the customer’s permission.",
      btn("Create follow-up", "new-followup", "primary", "plus"),
    ) +
    `<div class="flow">${[
      [
        "After an enquiry",
        "A friendly acknowledgement",
        "When the customer messages",
      ],
      ["2 days later", "A helpful check-in", "Only if they’re still exploring"],
      ["Before a visit", "A timely reminder", "One day before the appointment"],
      [
        "After a visit",
        "Keep the conversation going",
        "Ask how the visit went",
      ],
    ]
      .map(
        ([a, b, c], i) =>
          `<div class="flow-step"><small>0${i + 1} · ${a}</small><h3>${b}</h3><p>${c}</p></div>${i < 3 ? '<div class="flow-arrow">→</div>' : ""}`,
      )
      .join(
        "",
      )}</div><div class="filterbar">${select("Follow-up status", ["All follow-ups", "Scheduled", "Completed", "Paused", "Blocked · opted out"], "follow-status", v.followStatus)}<small class="muted">One message per customer per day · approved templates</small></div><section class="panel"><div class="table-wrap"><table><thead><tr><th>Customer</th><th>Message</th><th>Scheduled for</th><th>Status</th><th></th></tr></thead><tbody>${fs.map((f) => `<tr><td><div class="person">${avatar(f.name)}<span><b>${esc(f.name)}</b><small>${esc(f.project)}</small></span></div></td><td>${esc(f.template)}</td><td>${esc(f.when)}</td><td>${badge(f.status)}</td><td>${f.status === "Scheduled" || f.status === "Paused" ? btn(f.status === "Paused" ? "Resume" : "Pause", "followup:" + f.id, "small", f.status === "Paused" ? "play" : "pause") : btn("Details", "follow-detail:" + f.id, "link")}</td></tr>`).join("") || '<tr><td colspan="5">No follow-ups in this view.</td></tr>'}</tbody></table></div></section><div class="info-banner mt">${icon("shield")}Customers who opt out are automatically excluded. Outside the reply window, only approved templates can be used.</div>`
  );
}
export function reports(s, v) {
  const r = s.reports,
    monthly = v.reportPeriod !== "This week",
    factor = monthly ? 1 : 0.25;
  const total = Math.round(r.enquiries * factor),
    qualified = Math.round(r.qualified * factor),
    visits = Math.round(r.visits * factor);
  return (
    head(
      "From interest to intent.",
      "Understand what’s working, and where your next opportunity might be.",
      btn("Export report", "export-report", "", "download"),
    ) +
    `<div class="filterbar">${select("Report period", ["This month", "This week"], "report-period", v.reportPeriod)}<span style="font-size:11px;color:#8595a2">${monthly ? "1–21 October 2026" : "15–21 October 2026"} · Illustrative demo reporting</span></div><div class="metrics">${metric("Total enquiries", total, "Across all 3 properties", "users")}${metric("Qualified leads", qualified, "<b>57%</b> of total enquiries", "check")}${metric("Visits scheduled", visits, "<b>27%</b> of qualified leads", "calendar")}${metric("First response", "8s", "Average assistant response", "clock")}</div><div class="grid-2">${panel("A steady flow of interest", "Enquiries over the selected period.", `<div class="panel-body"><div class="legend"><span><i></i>Current period</span><span><i style="background:#dce4eb"></i>Previous period</span></div><svg class="chart" viewBox="0 0 520 195" role="img" aria-label="Enquiries trend rises from 22 to 43, peaking at 51"><path d="M35 15h465M35 65h465M35 115h465M35 165h465" stroke="#edf1f4"/><path d="M35 136 110 118 185 128 260 87 335 110 410 64 485 81" fill="none" stroke="#d8e1e8" stroke-width="2" stroke-dasharray="4 4"/><path d="M35 124 110 96 185 109 260 69 335 87 410 35 485 60L485 165H35Z" fill="#edf5fa"/><path d="M35 124 110 96 185 109 260 69 335 87 410 35 485 60" fill="none" stroke="#82adca" stroke-width="2.5"/>${[35, 110, 185, 260, 335, 410, 485].map((x, i) => `<circle cx="${x}" cy="${[124, 96, 109, 69, 87, 35, 60][i]}" r="3.5" fill="#fff" stroke="#82adca" stroke-width="2"/><text x="${x}" y="190" text-anchor="middle">${monthly ? ["1 Oct", "4 Oct", "7 Oct", "10 Oct", "13 Oct", "16 Oct", "21 Oct"][i] : ["Thu", "Fri", "Sat", "Sun", "Mon", "Tue", "Wed"][i]}</text>`).join("")}<text x="3" y="168">0</text><text x="3" y="118">${monthly ? 20 : 5}</text><text x="3" y="68">${monthly ? 40 : 10}</text><text x="3" y="18">${monthly ? 60 : 15}</text></svg></div>`)}${panel(
      "The path to a site visit",
      "Where customers are in their journey.",
      `<div class="panel-body">${[
        ["Enquired", total, 100],
        ["Qualified", qualified, 57],
        ["Scheduled a visit", visits, 15],
        ["Completed a visit", Math.round(29 * factor), 12],
      ]
        .map(
          ([label, n, w], i) =>
            `<div class="bar-row" style="grid-template-columns:115px 1fr 28px;margin:24px 0"><span>${label}</span><div class="bar-track" style="height:20px;border-radius:3px"><span style="width:${w}%;min-width:15px;border-radius:3px;background:${["#557e9c", "#82a6c1", "#a7c3d8", "#c5d9e7"][i]}"></span></div><b>${n}</b></div>`,
        )
        .join("")}</div>`,
    )}</div><div class="grid-even mt">${panel("Homes getting the most attention", "Enquiries by property.", `<div class="panel-body">${s.properties.map((p) => `<div class="bar-row" style="grid-template-columns:130px 1fr 28px"><span>${esc(p.name)}</span><div class="bar-track"><span style="width:${p.leads / 1.1}%"></span></div><b>${Math.round(p.leads * factor)}</b></div>`).join("")}</div>`)}${panel(
      "Where your customers find you",
      "Enquiries by source.",
      `<div class="panel-body">${[
        ["Meta Ads", 114],
        ["Website", 70],
        ["WhatsApp", 44],
        ["Google Forms", 20],
      ]
        .map(
          ([l, n]) =>
            `<div class="bar-row"><span>${l}</span><div class="bar-track"><span style="width:${n / 1.3}%"></span></div><b>${Math.round(n * factor)}</b></div>`,
        )
        .join("")}</div>`,
    )}</div>`
  );
}
export function workspace(s, v) {
  return (
    head(
      "A workspace that works for you.",
      "Your people, your connections and the details that make it your business.",
      badge("Demo administrator"),
    ) +
    `<div class="tabs">${[
      ["team", "Your team"],
      ["integrations", "Connections"],
      ["settings", "Business settings"],
    ]
      .map(
        ([id, t]) =>
          `<button class="tab ${v.workspaceTab === id ? "active" : ""}" data-action="workspace:${id}">${t}</button>`,
      )
      .join("")}</div>` +
    (v.workspaceTab === "team"
      ? `<div class="page-head"><div><h2>Good work starts with the right people.</h2><p>Give everyone the access they need, and nothing they don’t.</p></div>${btn("Invite team member", "invite", "primary", "plus")}</div><section class="panel"><div class="table-wrap"><table><thead><tr><th>Team member</th><th>Role</th><th>Assigned leads</th><th>Access</th><th></th></tr></thead><tbody>${s.team.map((t, i) => `<tr><td><div class="person">${avatar(t.name)}<span><b>${esc(t.name)}${i === 0 ? ' <span class="muted">(you)</span>' : ""}</b><small>${esc(t.email)}</small></span></div></td><td>${esc(t.role)}</td><td>${t.leads || "—"}</td><td>${badge(t.status)}</td><td>${i ? btn("Manage access", "team:" + i, "link") : '<small class="muted">Owner</small>'}</td></tr>`).join("")}</tbody></table></div></section><div class="grid-even mt">${panel("Sales team", "", `<div class="panel-body"><p style="font-size:12px;line-height:1.9">Sales representatives can work on assigned enquiries, reply to customers and manage site visits. Sales managers can also assign enquiries across the team.</p></div>`)}${panel("Property approvals", "", `<div class="panel-body"><p style="font-size:12px;line-height:1.9">Property managers prepare updates. Authorized approvers check and publish them. Administrators manage workspace access and business settings.</p></div>`)}</div>`
      : v.workspaceTab === "integrations"
        ? `<div class="info-banner">${icon("link")}This is a design preview. Connections below show example states; no service is connected to this demo.</div><div class="integration-grid">${[
            [
              "chat",
              "WhatsApp Business",
              "Your enquiries, all in one conversation.",
              "Demo connected",
            ],
            [
              "file",
              "Google Forms / Sheets",
              "Bring form responses into your lead list.",
              "Not connected",
            ],
            [
              "home",
              "Website forms",
              "Welcome enquiries from your website.",
              "Demo connected",
            ],
            [
              "users",
              "Meta Lead Ads",
              "Turn campaign interest into conversations.",
              "Demo connected",
            ],
            [
              "calendar",
              "Google Calendar",
              "Check availability for property visits.",
              "Not connected",
            ],
            [
              "calendar",
              "Outlook Calendar",
              "Keep team appointments in sync.",
              "Not connected",
            ],
            [
              "mail",
              "Email notifications",
              "Know when your assistant needs attention.",
              "Not connected",
            ],
          ]
            .map(
              ([ic, n, d, st]) =>
                `<article class="integration-card"><div class="integration-symbol">${icon(ic)}</div><div><h3>${n}</h3><p>${d}</p>${badge(st)}</div>${btn(st === "Not connected" ? "Set up" : "View setup", "integration:" + n, "small")}</article>`,
            )
            .join("")}</div>`
        : `<div class="settings-grid">${panel("Business details", "The name and hours your customers see.", `<form class="panel-body" id="settings-form">${field("Company name", "company-name", s.company)}${field("Business hours · IST", "business-hours", s.settings.hours)}${field("Notification email", "notification-email", s.settings.email, "email")}<div class="field"><label for="retention">Conversation retention</label>${select("Conversation retention", ["30 days", "90 days", "180 days"], "retention", s.settings.retention)}<small>Retention changes are a demo preference. No chat history is deleted.</small></div><button class="btn primary" type="submit">Save business settings</button></form>`)}<div class="stack">${panel(
            "Notifications",
            "Keep the team informed, without the noise.",
            `<div class="panel-body">${[
              [
                "Customer needs a person",
                "Get notified when the assistant hands over.",
              ],
              [
                "Documents ready for review",
                "Know when property details need a check.",
              ],
              [
                "Assistant or connection failure",
                "Email alerts when something needs fixing.",
              ],
            ]
              .map(
                ([n, d], i) =>
                  `<div class="setting-row"><div><h3>${n}</h3><p>${d}</p></div><button class="switch ${s.settings["notify" + i] === false ? "" : "on"}" role="switch" aria-checked="${s.settings["notify" + i] !== false}" aria-label="${n}" data-action="notification-toggle:${i}"></button></div>`,
              )
              .join("")}</div>`,
          )}${panel("About this workspace", "", `<div class="panel-body"><p style="font-size:12px;line-height:1.9">This is your interactive design preview. Changes are saved in this browser. No customer messages, invitations or live updates are sent.</p>${btn("Reset demo data", "reset-demo", "small mt", "refresh")}</div>`)}</div></div>`)
  );
}
