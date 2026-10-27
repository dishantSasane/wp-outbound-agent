import { seed } from "./data.js";

const demoMode = new URLSearchParams(location.search).get("demo") === "1";
const key = "breakpoint-property-desk-v1";
let state;
if (demoMode) {
  try {
    state = JSON.parse(localStorage.getItem(key)) || structuredClone(seed);
  } catch {
    state = structuredClone(seed);
  }
} else {
  state = structuredClone(seed);
  Object.assign(state, {
    runtimeMode: "api",
    leads: [],
    properties: [],
    documents: [],
    visits: [],
    media: [],
    followups: [],
    team: [],
    chats: {},
    handled: {},
    conversationRefs: {},
    appointmentRefs: {},
    reports: { enquiries: 0, qualified: 0, visits: 0 },
  });
}

async function api(path, options = {}) {
  const response = await fetch(`/api/v1${path}`, {
    credentials: "same-origin",
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  if (response.status === 401) {
    location.replace("/login.html");
    throw Error("Your session has expired.");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw Error(body?.error?.message || `Request failed (${response.status}).`);
  }
  return response.status === 204 ? null : response.json();
}
async function hydrate() {
  if (demoMode) return state;
  const me = await api("/me");
  const team = await api("/team?pageSize=100");
  const documents = await api("/documents?pageSize=100");
  const conversations = await api("/conversations");
  const projects = await api("/projects");
  const appointments = await api("/appointments");
  const media = await api("/media");
  const followups = await api("/followups");
  state.currentUser = me.data;
  state.company = me.data.tenantSlug;
  state.team = team.data.map((member) => ({
    id: member.id,
    name: member.displayName,
    email: member.email,
    role: member.roles.join(", "),
    status: member.status,
    leads: 0,
  }));
  state.properties = projects.data.map((project, index) => {
    const offering =
      project.offerings.find((item) => item.isDisplayed) ||
      project.offerings[0];
    return {
      id: index + 1,
      backendId: project.id,
      name: project.name,
      location: project.location,
      config: offering?.configuration || "To be reviewed",
      price: offering
        ? `₹${(offering.priceMinInr / 10000000).toFixed(2)} Cr`
        : "Not published",
      area: offering
        ? `${offering.carpetAreaSqft} sq ft`
        : "Awaiting approved document",
      status: project.publishStatus,
      image: "property-1.jpg",
      available: 0,
      leads: 0,
      tag: "APPROVED CATALOG",
      possession: offering?.possession || "To be confirmed",
    };
  });
  const projectNames = Object.fromEntries(
    projects.data.map((project) => [project.id, project.name]),
  );
  state.documents = documents.data.map((document, index) => ({
    id: index + 1,
    backendId: document.id,
    projectId: document.projectId,
    name: document.filename,
    project: projectNames[document.projectId] || "Linked property",
    type: document.filename.split(".").pop().toUpperCase(),
    date: new Date(document.createdAt).toLocaleDateString("en-IN"),
    by: "Workspace user",
    status: document.status,
    version: `v${document.currentVersion}`,
    currentVersion: document.currentVersion,
    size: "Private object",
  }));
  state.leads = conversations.data.map((conversation, index) => {
    const preferences = conversation.preferences || {},
      name = preferences.name || `Customer ${conversation.senderId.slice(-4)}`,
      uiId = index + 1;
    state.conversationRefs[uiId] = {
      id: conversation.id,
      version: conversation.version,
      leadId: conversation.leadId,
      customerId: conversation.customerId,
    };
    state.handled[uiId] = conversation.ownershipState === "HUMAN_ACTIVE";
    return {
      id: uiId,
      backendId: conversation.leadId,
      customerId: conversation.customerId,
      name,
      phone: conversation.senderId,
      initials: name
        .split(" ")
        .map((part) => part[0])
        .join("")
        .slice(0, 2),
      project:
        preferences.project || state.properties[0]?.name || "Not selected",
      budget: preferences.budgetInr
        ? `₹${(preferences.budgetInr / 10000000).toFixed(2)} Cr`
        : "To be confirmed",
      source: conversation.source || "WhatsApp",
      status: conversation.workflowState,
      rep: "Unassigned",
      activity: "Recent",
      location: preferences.location || "To be confirmed",
      bhk: preferences.configuration || "To be confirmed",
      purpose: preferences.purpose || "To be confirmed",
      timeline: preferences.timeline || "To be confirmed",
      unread: 0,
    };
  });
  for (const lead of state.leads) {
    const result = await api(
      `/conversations/${state.conversationRefs[lead.id].id}/messages`,
    );
    state.chats[lead.id] = result.data.map((message) => ({
      text: message.text,
      at: new Date(message.sentAt).toLocaleTimeString("en-IN", {
        hour: "2-digit",
        minute: "2-digit",
      }),
      by: message.direction === "OUTBOUND" ? "Assistant" : "Customer",
    }));
  }
  state.visits = appointments.data.map((item, index) => {
    const lead = state.leads.find((entry) => entry.backendId === item.leadId),
      property = state.properties.find(
        (entry) => entry.backendId === item.projectId,
      ),
      rep = state.team.find((entry) => entry.id === item.assignedUserId);
    state.appointmentRefs[index + 1] = { id: item.id, version: item.version };
    return {
      id: index + 1,
      lead: lead?.id,
      name: lead?.name || "Customer",
      project: property?.name || "Property",
      date: item.startsAt.slice(0, 10),
      time: item.startsAt.slice(11, 16),
      rep: rep?.name || "Representative",
      status: item.status
        .replaceAll("_", " ")
        .replace(/\b\w/g, (c) => c.toUpperCase()),
    };
  });
  state.media = media.data.map((item, index) => ({
    id: index + 1,
    backendId: item.id,
    name: item.filename,
    project: projectNames[item.projectId] || "Property",
    type: item.mimeType.startsWith("image/") ? "Photos" : "Media",
    image: item.contentUrl,
    status: item.status,
  }));
  state.followups = followups.data.map((item, index) => {
    const lead = state.leads.find(
      (entry) => entry.customerId === item.customerId,
    );
    return {
      id: index + 1,
      backendId: item.id,
      name: lead?.name || "Customer",
      project: lead?.project || "Property",
      template: item.templateName,
      when: new Date(item.scheduledAt).toLocaleString("en-IN"),
      status: item.status.replaceAll("_", " "),
      consent: item.status !== "BLOCKED_OPT_OUT",
    };
  });
  state.reports = {
    enquiries: state.leads.length,
    qualified: state.leads.filter(
      (lead) => lead.status === "MATCH" || lead.status === "QUALIFIED",
    ).length,
    visits: state.visits.length,
  };
  return state;
}

export const service = {
  mode: demoMode ? "demo" : "api",
  ready: hydrate(),
  get: () => state,
  save() {
    if (demoMode)
      try {
        localStorage.setItem(key, JSON.stringify(state));
      } catch {}
  },
  reset() {
    if (!demoMode)
      throw Error("Connected workspace data cannot be reset from the browser.");
    state = structuredClone(seed);
    this.save();
    return state;
  },
  async sendMessage(id, text) {
    if (demoMode) {
      if (!state.handled[id]) throw Error("Take over this conversation first.");
      const message = {
        text,
        at: new Date().toLocaleTimeString("en-IN", {
          hour: "2-digit",
          minute: "2-digit",
        }),
        by: "You",
      };
      (state.chats[id] ||= []).push(message);
      this.save();
      return { accepted: true, demo: true, message };
    }
    const ref = state.conversationRefs[id];
    if (!ref)
      throw Error(
        "This sample conversation is not linked to a backend conversation.",
      );
    const result = await api(`/conversations/${ref.id}/messages`, {
      method: "POST",
      headers: { "Idempotency-Key": crypto.randomUUID() },
      body: JSON.stringify({ text, expectedVersion: ref.version }),
    });
    ref.version = result.data.conversationVersion;
    (state.chats[id] ||= []).push({
      text,
      at: new Date().toLocaleTimeString("en-IN", {
        hour: "2-digit",
        minute: "2-digit",
      }),
      by: "You",
    });
    return result.data;
  },
  async takeOver(id) {
    if (demoMode) {
      state.handled[id] = true;
      this.save();
      return { owner: "human", demo: true };
    }
    const ref = state.conversationRefs[id];
    if (!ref)
      throw Error("This sample conversation is not linked to the backend.");
    const result = await api(`/conversations/${ref.id}/claim`, {
      method: "POST",
      body: JSON.stringify({ expectedVersion: ref.version }),
    });
    ref.version = result.data.version;
    state.handled[id] = true;
    return result.data;
  },
  async returnToAssistant(id) {
    if (demoMode) {
      state.handled[id] = false;
      this.save();
      return { owner: "assistant", demo: true };
    }
    const ref = state.conversationRefs[id];
    if (!ref)
      throw Error("This sample conversation is not linked to the backend.");
    const result = await api(`/conversations/${ref.id}/release`, {
      method: "POST",
      body: JSON.stringify({ expectedVersion: ref.version }),
    });
    ref.version = result.data.version;
    state.handled[id] = false;
    return result.data;
  },
  async uploadDocument(file, projectName) {
    const project = state.properties.find((item) => item.name === projectName);
    if (!project) throw Error("Choose a valid property.");
    const mimeTypes = {
      csv: "text/csv",
      pdf: "application/pdf",
      docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
      xlsx: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    };
    const extension = file.name.split(".").pop().toLowerCase();
    const mimeType = mimeTypes[extension];
    if (!mimeType) throw Error("Connected uploads support PDF, CSV, DOCX, and XLSX files.");
    const created = await api("/documents/upload-init", {
      method: "POST",
      body: JSON.stringify({
        projectId: project.backendId,
        filename: file.name,
        declaredMimeType: mimeType,
        sizeBytes: file.size,
      }),
    });
    return api(`/documents/${created.data.id}/content`, {
      method: "PUT",
      headers: { "Content-Type": mimeType },
      body: file,
    });
  },
  async uploadMedia(file, projectName) {
    const project = state.properties.find((item) => item.name === projectName);
    if (!project) throw Error("Choose a valid property.");
    return api(`/media?projectId=${encodeURIComponent(project.backendId)}&filename=${encodeURIComponent(file.name)}`, {
      method: "POST",
      headers: { "Content-Type": file.type },
      body: file,
    });
  },
  async createAppointment(visit) {
    const lead = state.leads.find((item) => item.id === visit.lead);
    const project = state.properties.find((item) => item.name === visit.project);
    const representative = state.team.find((item) => item.name === visit.rep);
    if (!lead || !project || !representative)
      throw Error("Choose a valid customer, property, and representative.");
    const startsAt = new Date(`${visit.date}T${visit.time}:00+05:30`);
    const endsAt = new Date(startsAt.getTime() + 60 * 60 * 1000);
    return api("/appointments", {
      method: "POST",
      body: JSON.stringify({
        leadId: lead.backendId,
        projectId: project.backendId,
        assignedUserId: representative.id,
        startsAt: startsAt.toISOString(),
        endsAt: endsAt.toISOString(),
      }),
    });
  },
  async updateAppointment(id, status) {
    const reference = state.appointmentRefs[id];
    if (!reference) throw Error("Appointment is no longer available; refresh and retry.");
    const result = await api(`/appointments/${reference.id}`, {
      method: "PATCH",
      body: JSON.stringify({
        status: status.toUpperCase().replaceAll(" ", "_"),
        expectedVersion: reference.version,
      }),
    });
    reference.version = result.data.version;
    return result.data;
  },
  async createFollowup(leadId, templateName, scheduledAt) {
    const lead = state.leads.find((item) => item.id === leadId);
    if (!lead) throw Error("Choose a valid customer.");
    const normalizedTemplate = templateName
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "_")
      .replace(/^_|_$/g, "");
    return api("/followups", {
      method: "POST",
      headers: { "Idempotency-Key": crypto.randomUUID() },
      body: JSON.stringify({
        customerId: lead.customerId,
        templateName: normalizedTemplate,
        scheduledAt: new Date(scheduledAt).toISOString(),
      }),
    });
  },
};
