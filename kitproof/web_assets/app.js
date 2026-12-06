"use strict";
const $ = (id) => document.getElementById(id);
const node = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
};
let state,
  preview,
  originalImage,
  fileData,
  cropBox = null,
  dragStart = null,
  previousSnapshot = null;
const human = (value) => String(value ?? "").replaceAll("_", " ");
// Times are order numbers or, for real projects, seconds since 1970.
const fmtTick = (t) =>
  Number(t) > 946684800
    ? new Date(Number(t) * 1000).toLocaleString(undefined, {
        dateStyle: "medium",
        timeStyle: "short",
      })
    : `capture order ${t}`;
const assetURL = (ref) =>
  `/api/asset?${new URLSearchParams({ project: state.project, ref })}`;
function notice(message, error = false) {
  $("notice").textContent = message;
  $("notice").className = `notice${error ? " error" : ""}`;
}
async function api(path, data) {
  const options = data
    ? {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      }
    : {};
  const response = await fetch(path, options);
  let result;
  try {
    result = await response.json();
  } catch {
    throw new Error(
      "The server did not return a readable response. Check the terminal and try again.",
    );
  }
  if (!response.ok || result.error)
    throw new Error(
      result.error?.message || `Request failed (${response.status})`,
    );
  return result;
}
function sourceButton(ref, label) {
  const b = node("button", "text-button", label || "Open evidence");
  b.type = "button";
  b.addEventListener("click", () => openSource(ref));
  return b;
}
let currentView = "plan";
let walkthrough = false;
const sampleLabels = {
  b_only: "J17 verified · B ready",
  j18: "J18 verified · A ready",
  reserved_b: "B reservation protected",
  photo_start: "Start · no carton sightings",
};
const itemLabel = (item) =>
  state.demo
    ? {
        C: "Electrical module",
        RA: "Crew A mounting rail",
        RB: "Crew B mounting rail",
      }[item] || item
    : item;
function evidenceLabel(ref, i) {
  return (
    state.source_labels?.[ref] ||
    (ref.startsWith("observation:")
      ? "Photo reading"
      : ref.startsWith("asset:")
        ? "Photo crop"
        : `Source ${i + 1}`)
  );
}
function setView(view, focus = false) {
  const views = ["plan", "evidence", "records", "history", "checks", "proof"];
  currentView = views.includes(view) ? view : "plan";
  for (const id of views)
    $("view-" + id).classList.toggle("hidden", id !== currentView);
  document.querySelectorAll("[data-view]").forEach((b) => {
    b.classList.toggle("active", b.dataset.view === currentView);
    if (b.dataset.view === currentView) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  });
  const copy = {
    plan: [
      "Before the next shift.",
      "The right materials. A complete kit. Evidence behind every pick.",
    ],
    evidence: [
      "Follow the evidence",
      "One physical carton, every sighting, and the records that support it.",
    ],
    records: [
      "Your project records",
      "A complete material list is the starting point for a complete pick list.",
    ],
    history: [
      "Plan history",
      "Each saved reading is a new version. Open any version or see exactly what changed.",
    ],
    checks: [
      "Storekeeper checks",
      "The human handoff: what to look at on the floor, in the order that matters most.",
    ],
    proof: [
      "Accuracy & system",
      "The evidence that KitProof decides correctly, and exactly what runs it.",
    ],
  };
  if (currentView === "history") loadTimeline();
  if (currentView === "checks") loadChecks();
  if (currentView === "proof") {
    loadFieldResults();
    loadProof();
    loadRealPhotos();
  }
  if (currentView === "records") loadLabels();
  if (currentView === "evidence") loadReconcile();
  $("page-title").textContent = copy[currentView][0];
  $("page-description").textContent = copy[currentView][1];
  if (state?.snapshot)
    history.replaceState(
      null,
      "",
      `/?${new URLSearchParams({ project: state.project, snapshot: state.snapshot, view: currentView })}`,
    );
  if (focus) {
    $("page-title").tabIndex = -1;
    $("page-title").focus({ preventScroll: true });
    window.scrollTo({ top: 0, behavior: "instant" });
  }
}
function availableFor(id, item) {
  const records = state.records || {};
  const items = new Map(
    (records.observations || [])
      .filter((o) => o.unit_id)
      .map((o) => [o.unit_id, o.item_id]),
  );
  (records.tally || []).forEach((r) => items.set(r.unit_id, r.item_id));
  const owners = new Map(
    (records.reservations || []).map((r) => [r.unit_id, r.hall]),
  );
  (records.events || [])
    .filter((e) => e.type === "reserved" && e.hall)
    .forEach((e) => owners.set(e.unit_id, e.hall));
  return state.assessment.eligible_units.filter(
    (u) => items.get(u) === item && (!owners.has(u) || owners.get(u) === id),
  ).length;
}
function renderCrews(a) {
  $("halls").replaceChildren(
    ...Object.entries(a.halls).map(([id, h]) => {
      const card = node("article", `hall ${h.status}`),
        head = node("div", "hall-head"),
        title = node("div", "hall-title"),
        body = node("div", "hall-body");
      title.append(
        node("h3", "", `Crew ${id}`),
        node(
          "span",
          `pill ${h.status}`,
          h.status === "ready"
            ? "Ready to pick"
            : h.status === "review"
              ? "Choose priority"
              : "Needs a check",
        ),
      );
      head.append(node("div", "hall-symbol", id), title);
      const req =
        typeof h.required === "object" ? h.required : { C: h.required };
      const list = node("div", "requirements");
      let missing = 0;
      for (const [item, quantity] of Object.entries(req)) {
        const available = availableFor(id, item),
          n = Math.min(available, quantity),
          row = node("div", "requirement"),
          done = n === quantity;
        missing += Math.max(0, quantity - available);
        row.append(
          node(
            "span",
            `requirement-label ${done ? "complete" : ""}`,
            itemLabel(item),
          ),
          node(
            "span",
            `fraction ${done ? "complete" : ""}`,
            `${n} / ${quantity} verified`,
          ),
        );
        list.append(row);
      }
      body.append(list);
      if (h.picks.length) {
        body.append(node("p", "pick-label", "Pick these physical units"));
        h.picks.forEach((p) => {
          const row = node("div", "pick");
          row.append(
            node("span", "unit", p.unit_id),
            node("span", "", itemLabel(p.item_id)),
            node("span", "rack", p.station),
          );
          if (p.evidence.length)
            row.append(
              sourceButton(
                p.evidence.find((r) => r.startsWith("observation:")) ||
                  p.evidence[0],
                "View proof ↗",
              ),
            );
          body.append(row);
        });
      } else
        body.append(
          node(
            "p",
            "hall-gap",
            a.tied_plans.length
              ? "Materials can support more than one plan. Confirm the crew priority."
              : missing
                ? `${missing} more material unit${missing === 1 ? " is" : "s are"} needed to complete this crew’s kit.`
                : "Complete on its own. Shared cartons are allocated to another crew in this plan.",
          ),
        );
      const owned = (state.records.reservations || []).filter(
        (r) => r.hall === id,
      );
      if (owned.length)
        body.append(
          node(
            "p",
            "footnote",
            `Reserved for this crew: ${owned.map((r) => r.unit_id).join(", ")}. Protected when replanning.`,
          ),
        );
      card.append(head, body);
      return card;
    }),
  );
}
function renderRecords(a) {
  const groups = $("record-groups");
  groups.replaceChildren();
  if (!a) {
    groups.append(
      node(
        "p",
        "empty-state",
        "Import your records to define the crews, required materials and available stock.",
      ),
    );
    return;
  }
  const material = node("section", "record-group");
  material.append(node("h3", "", "Complete material lists"));
  const grid = node("div", "record-grid");
  Object.entries(a.halls).forEach(([id, h]) => {
    const box = node("article", "record-box");
    box.append(node("h3", "", `Crew ${id}`));
    const req = typeof h.required === "object" ? h.required : { C: h.required };
    for (const [item, q] of Object.entries(req))
      box.append(node("p", "", `${q} × ${itemLabel(item)}`));
    grid.append(box);
  });
  material.append(grid);
  groups.append(material);
  const policies = node("section", "record-group"),
    policyGrid = node("div", "record-grid");
  const priority = node("article", "record-box");
  const order = (state.records.priority || []).length
    ? state.records.priority.map((id) => [id])
    : state.records.priority_groups || [];
  priority.append(
    node("h3", "", "Shift priority"),
    node(
      "p",
      "",
      order
        .map((group) => group.map((id) => `Crew ${id}`).join(" or "))
        .join(" → ") || "Equal priority — a person must choose",
    ),
  );
  const priorityRef = Object.keys(state.source_labels || {}).find(
    (ref) => state.source_labels[ref] === "Shift priority",
  );
  if (priorityRef)
    priority.append(sourceButton(priorityRef, "Open schedule ↗"));
  const reservations = node("article", "record-box");
  reservations.append(node("h3", "", "Existing reservations"));
  const rs = state.records.reservations || [];
  reservations.append(
    node(
      "p",
      "",
      rs.length
        ? rs.map((r) => `${r.unit_id} stays with Crew ${r.hall}`).join(" · ")
        : "No existing reservations in this saved plan.",
    ),
  );
  policyGrid.append(priority, reservations);
  policies.append(policyGrid);
  groups.append(policies);
  for (const [key, title, description] of [
    [
      "tally",
      "Accepted tally",
      "Confirms item, quantity and acceptance; it does not prove current location.",
    ],
    [
      "slip",
      "Delivery note",
      "A record of what was claimed to arrive. It does not create verified stock.",
    ],
  ]) {
    const group = node("section", "record-group");
    group.append(node("h3", "", title), node("p", "field-note", description));
    const wrap = node("div", "table-scroll"),
      table = node("table"),
      thead = node("thead"),
      hr = node("tr");
    [
      "Physical unit",
      "Project item",
      "Quantity",
      key === "tally" ? "Acceptance" : "Source",
    ].forEach((t) => hr.append(node("th", "", t)));
    thead.append(hr);
    const tb = node("tbody");
    (state.records[key] || []).forEach((r) => {
      const tr = node("tr");
      tr.append(
        node("td", "", r.unit_id),
        node("td", "", itemLabel(r.item_id)),
        node("td", "", r.quantity),
      );
      const td = node("td");
      if (key === "tally") td.append(node("span", "pill", human(r.state)));
      if (r.source) td.append(sourceButton(r.source, "Open record ↗"));
      tr.append(td);
      tb.append(tr);
    });
    table.append(thead, tb);
    wrap.append(table);
    group.append(wrap);
    groups.append(group);
  }
}
function render() {
  $("project-select").replaceChildren(
    ...state.projects.map((p) => {
      const o = node(
        "option",
        "",
        p === "two-halls" && state.demo ? "Two-hall electrical fit-out" : p,
      );
      o.value = p;
      return o;
    }),
  );
  $("project-select").value = state.project;
  $("project-kind").textContent = state.demo
    ? "Sample project"
    : "Your project";
  $("project-label").textContent = state.demo
    ? "Sample project / Two electrical crews"
    : "Project / " + (state.project || "Get started");
  $("snapshot-select").replaceChildren(
    ...state.snapshots.map((s, i) => {
      const o = node(
        "option",
        "",
        sampleLabels[s.label] ||
          `Saved photo plan · version ${state.snapshots.length - i}`,
      );
      o.value = s.id;
      return o;
    }),
  );
  $("snapshot-select").value = state.snapshot;
  $("print-link").href =
    `/print?${new URLSearchParams({ project: state.project, snapshot: state.snapshot || "" })}`;
  const a = state.assessment;
  renderRecords(a);
  $("welcome-strip").classList.toggle("hidden", !state.demo || walkthrough);
  $("walkthrough").classList.toggle("hidden", !state.demo || !walkthrough);
  $("how-try").disabled = !state.projects.includes("two-halls");
  $("capture-open").disabled = !a;
  $("step-photos").disabled = !a;
  $("step-picks").disabled = !a;
  if (!a) {
    $("decision-title").textContent = "Start with your material records";
    $("decision-detail").textContent =
      "Import the crew requirements, accepted tally and shift priorities. Then add carton photos.";
    $("halls").replaceChildren();
    $("next-check").replaceChildren();
    return;
  }
  const halls = a.proposal.promised_halls;
  $("decision-eyebrow").textContent = halls.length
    ? "Ready for the next shift"
    : a.tied_plans.length
      ? "Needs a decision"
      : "Not ready yet";
  $("decision-title").textContent = halls.length
    ? `Crew${halls.length > 1 ? "s" : ""} ${halls.join(" + ")} ${halls.length > 1 ? "have" : "has"} a complete kit`
    : a.tied_plans.length
      ? "The priority needs a person"
      : "No crew has a complete kit yet";
  $("decision-detail").textContent = halls.length
    ? "Every pick has a verified identity, accepted contents and a current location. Existing reservations stay protected."
    : a.tied_plans.length
      ? "More than one plan has equal priority. Confirm which crew goes first before promising materials."
      : "The delivery note alone is not enough. Check a carton below to move the plan forward.";
  $("decision-banner").classList.toggle("no-ready", !halls.length);
  $("seal-mark").setAttribute(
    "d",
    halls.length
      ? "m22 33 7 7 14-15"
      : a.tied_plans.length
        ? "M32 21v14M32 42v1"
        : "M22 32h20",
  );
  $("audit-link").href =
    `/api/audit-pack?${new URLSearchParams({ project: state.project, snapshot: state.snapshot })}`;
  $("evidence-mode").textContent = a.photo_evidence_count
    ? `${a.photo_evidence_count} photo reading(s) + project records`
    : state.demo
      ? "Prepared sample records"
      : "Imported project records";
  $("confidence-basis").textContent =
    `Evidence completeness ${a.confidence.score}/100 · not a probability`;
  $("as-of").textContent =
    `As of ${fmtTick(a.as_of_time)} · ${Object.keys(a.revisions).length} material-list revision(s)`;
  $("snapshot-id").textContent = `Saved plan ${state.snapshot}`;
  $("records-step-detail").textContent =
    `${Object.keys(a.halls).length} crew material lists loaded`;
  $("photos-step-detail").textContent =
    `${a.photo_evidence_count || 0} photo readings in this plan`;
  $("picks-step-detail").textContent = halls.length
    ? `${halls.length} complete crew kit${halls.length > 1 ? "s" : ""}`
    : "Check the missing materials";
  $("nav-evidence-count").textContent = a.findings.length;
  renderCrews(a);
  $("alternatives").textContent = a.tied_plans.length
    ? `Equal-priority options: ${a.tied_plans.map((p) => "Crew " + p.join(" + ")).join(" or ")}. A person must choose.`
    : a.single_hall_alternatives.filter((h) => !halls.includes(h)).length
      ? `Other crews may be complete on their own. Shared cartons cannot serve two crews at once.`
      : "";
  const next = $("next-check"),
    check = a.next_useful_check;
  next.replaceChildren();
  if (check) {
    next.append(
      node(
        "p",
        "check-target",
        check.unit_id || check.station || "Label unreadable",
      ),
      node("p", "check-copy", check.check),
      node(
        "small",
        "",
        check.station
          ? `Last recorded at ${check.station}`
          : check.reason === "unverified"
            ? "Not sighted yet: find the carton first"
            : "Confirm the current rack",
      ),
      node(
        "small",
        "",
        check.would_change_plan
          ? "Resolving this could change which crew is ready."
          : "Resolve this before counting the carton.",
      ),
    );
    if (check.source)
      next.append(sourceButton(check.source, "Why this check? ↗"));
  } else
    next.append(
      node(
        "p",
        "check-copy",
        a.tied_plans.length
          ? "Confirm the shift priority with the superintendent."
          : "No outstanding stock check. Review the evidence before collecting the materials.",
      ),
    );
  $("next-photo").classList.toggle("hidden", !check);
  $("simulation").classList.add("hidden");
  $("simulate-next").classList.toggle(
    "hidden",
    !(check && check.unit_id && check.reason !== "unreadable"),
  );
  $("simulate-next").dataset.unit = check?.unit_id || "";
  $("unit-count").textContent =
    `${a.eligible_units.length} verified units · ${a.findings.length} tracked`;
  $("findings").replaceChildren(
    ...a.findings.map((f) => {
      const row = node("tr");
      row.dataset.search = [f.unit_id, f.location, f.status]
        .join(" ")
        .toLowerCase();
      const unitCell = node("td", "", f.unit_id),
        rackCell = node("td", "", f.location || "Not verified");
      unitCell.dataset.label = "Unit";
      rackCell.dataset.label = "Rack";
      row.append(unitCell, rackCell);
      const status = node("td");
      status.dataset.label = "Evidence";
      status.append(
        node(
          "span",
          `pill ${f.status}`,
          f.status === "located" ? "Verified" : human(f.status),
        ),
        node(
          "small",
          "muted",
          `${Object.values(f.evidence_checks).filter(Boolean).length}/3 evidence checks`,
        ),
      );
      const sources = node("td"),
        links = node("div", "source-links");
      sources.dataset.label = "Proof";
      f.evidence.forEach((r, i) =>
        links.append(sourceButton(r, evidenceLabel(r, i))),
      );
      if (!["located", "issued", "quarantined"].includes(f.status)) {
        const sim = node("button", "text-button what-if", "What if verified?");
        sim.type = "button";
        sim.addEventListener("click", () => {
          setView("plan", true);
          simulate(f.unit_id);
        });
        links.append(sim);
      }
      sources.append(links);
      row.append(status, sources);
      return row;
    }),
  );
  filterEvidence();
  $("reviews").replaceChildren(
    ...a.review_requests.map((r) => {
      const p = node(
        "p",
        "review-item",
        `Check ${r.unit_id || r.station || "unknown label"}: ${r.check}`,
      );
      if (r.source) p.append(sourceButton(r.source, "View evidence ↗"));
      return p;
    }),
  );
  $("capture-list").replaceChildren(
    ...state.captures.map((c) => {
      const row = node("div", "capture-item"),
        image = node("img");
      image.src = assetURL(c.crop_ref);
      image.alt = "Saved evidence crop";
      image.tabIndex = 0;
      image.setAttribute("role", "button");
      image.setAttribute("aria-label", "Open saved evidence crop");
      image.addEventListener("click", () =>
        openSource(c.reading?.source || c.crop_ref),
      );
      image.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openSource(c.reading?.source || c.crop_ref);
        }
      });
      const info = node("div"),
        r = c.classification;
      info.append(
        node(
          "p",
          "",
          `${r.unit_id || human(r.evidence_quality)} · ${r.station || "rack unresolved"}`,
        ),
        node(
          "small",
          "",
          `${c.provenance.reading_method === "reviewed_demo" ? "Generated scene · reviewed demo reading" : c.provenance.input_kind === "synthetic_test_image" ? "Synthetic example" : "Uploaded photo"} · saved reading`,
        ),
      );
      const b = node("button", "secondary", "Reuse saved reading");
      b.type = "button";
      b.disabled = !c.reading;
      b.addEventListener("click", () => applyCapture(c.capture_id, true, b));
      const actions = node("div", "capture-actions");
      actions.append(b);
      if (state.ai?.connected) {
        const x = node(
          "button",
          "text-button",
          "Cross-check with a vision model",
        );
        x.type = "button";
        const out = node("div", "crosscheck hidden");
        x.addEventListener("click", () => crossCheck(c.capture_id, out, x));
        actions.append(x);
        info.append(out);
      }
      row.append(image, info, actions);
      return row;
    }),
  );
  if (!state.captures.length)
    $("capture-list").append(
      node(
        "p",
        "empty-state",
        "No photos added yet. Add a carton photo, check the reading, then save it to update the plan.",
      ),
    );
  renderAccount();
  renderAI();
  $("public-panel").classList.toggle("hidden", !state.public_demo);
  $("local-label").classList.toggle("hidden", !!state.public_demo);
  $("nav-history-count").textContent = state.snapshots.length;
  $("nav-checks-count").textContent = state.assessment
    ? state.assessment.review_requests.length
    : "—";
  $("checklist-link").href =
    `/checklist?${new URLSearchParams({ project: state.project, snapshot: state.snapshot || "" })}`;
  $("event-open").disabled = !state.assessment;
  $("fab-capture").disabled = !state.assessment;
  renderPriorityLab();
  if (currentView === "evidence") loadReconcile();
  if (currentView === "checks") loadChecks();
  $("ocr-note").textContent = state.ocr_available
    ? state.public_demo
      ? "Uploads are read on the server. Images are not sent to an external model service."
      : "The label reader runs on this computer. Your images are not sent to a model service."
    : "The local label reader is unavailable. The reading will stay unresolved until Tesseract is installed.";
}
async function simulate(unit) {
  const box = $("simulation");
  box.classList.remove("hidden");
  box.replaceChildren(
    node("p", "muted", `Simulating a passed check on ${unit}…`),
  );
  try {
    const r = await api(
      `/api/simulate?${new URLSearchParams({ project: state.project, snapshot: state.snapshot, unit })}`,
    );
    const crews = (list) =>
      list.length ? "Crew " + list.join(" + ") : "no crew";
    box.replaceChildren(
      node("p", "simulation-label", "Hypothetical · nothing saved"),
      node(
        "p",
        "simulation-result",
        r.would_change_plan
          ? `If ${unit} checks out, ${crews(r.after.promised_halls)} can be supplied instead of ${crews(r.before.promised_halls)}.`
          : r.simulable
            ? `Verifying ${unit} would not change who is supplied (${crews(r.after.promised_halls)}).`
            : `${unit} is already counted or out of stock; the plan cannot change through it.`,
      ),
    );
    const picks = Object.entries(r.after.assignments || {});
    if (r.would_change_plan && picks.length)
      box.append(
        node(
          "p",
          "footnote",
          picks.map(([h, u]) => `Crew ${h}: ${u.join(", ")}`).join(" · "),
        ),
      );
    box.append(
      node(
        "p",
        "footnote",
        "The carton still needs the real check before it is counted.",
      ),
    );
    box.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (e) {
    box.replaceChildren(node("p", "error", e.message));
  }
}
const roman = (n) => {
  const map = [
    [1000, "M"],
    [900, "CM"],
    [500, "D"],
    [400, "CD"],
    [100, "C"],
    [90, "XC"],
    [50, "L"],
    [40, "XL"],
    [10, "X"],
    [9, "IX"],
    [5, "V"],
    [4, "IV"],
    [1, "I"],
  ];
  let out = "";
  for (const [v, r] of map)
    while (n >= v) {
      out += r;
      n -= v;
    }
  return out;
};
async function loadTimeline() {
  if (!state?.project || !state.assessment) {
    $("timeline").replaceChildren(
      node("p", "empty-state", "Import a project to start its ledger."),
    );
    return;
  }
  $("timeline").replaceChildren(node("p", "muted", "Reading the ledger…"));
  try {
    const t = await api(
      `/api/timeline?${new URLSearchParams({ project: state.project })}`,
    );
    const labels = Object.fromEntries(
      state.snapshots.map((s) => [s.id, s.label]),
    );
    $("history-count").textContent =
      `${t.entries.length} saved plan${t.entries.length === 1 ? "" : "s"}`;
    $("timeline").replaceChildren(
      ...t.entries.map((e, i) => {
        const li = node(
          "li",
          `timeline-entry${e.snapshot === state.snapshot ? " current" : ""}`,
        );
        const mark = node("span", "timeline-mark", roman(i + 1));
        const body = node("div", "timeline-body");
        const title = node(
          "h3",
          "",
          e.promised_halls.length
            ? `Crew ${e.promised_halls.join(" + ")} supplied`
            : e.tied_plans.length
              ? "Priority needs a person"
              : "No complete kit",
        );
        const label =
          labels[e.snapshot] && sampleLabels[labels[e.snapshot]]
            ? `Prepared scenario · ${sampleLabels[labels[e.snapshot]]}`
            : e.origin === "photo_reading"
              ? "Photo reading saved"
              : "Imported records";
        const meter = node("span", "meter");
        const fill = node("span", "meter-fill");
        fill.style.width = `${Math.max(0, Math.min(100, e.evidence_completeness))}%`;
        meter.append(fill);
        const facts = node("p", "timeline-facts");
        facts.append(
          node(
            "span",
            "",
            `${e.verified_units} of ${e.tracked_units} units verified`,
          ),
          node(
            "span",
            "",
            `${e.open_checks} open check${e.open_checks === 1 ? "" : "s"}`,
          ),
          node("span", "", fmtTick(e.as_of_time)),
        );
        const actions = node("div", "timeline-actions");
        const open = node(
          "button",
          "secondary",
          e.snapshot === state.snapshot ? "Open now" : "Open this plan",
        );
        open.type = "button";
        open.disabled = e.snapshot === state.snapshot;
        open.addEventListener("click", () =>
          load(state.project, e.snapshot)
            .then(() => setView("plan", true))
            .catch((x) => notice(x.message, true)),
        );
        actions.append(open);
        const parentIndex = t.entries.findIndex((x) => x.snapshot === e.parent);
        if (parentIndex >= 0) {
          const diff = node(
            "button",
            "text-button",
            `What did this reading change from ${roman(parentIndex + 1)}?`,
          );
          diff.type = "button";
          diff.addEventListener("click", () =>
            compare(e.parent, e.snapshot, parentIndex + 1, i + 1),
          );
          actions.append(diff);
        }
        body.append(
          node("p", "eyebrow", label),
          title,
          facts,
          meter,
          node(
            "small",
            "muted",
            `Evidence completeness ${e.evidence_completeness}/100 · not a probability`,
          ),
          actions,
        );
        li.append(mark, body);
        return li;
      }),
    );
  } catch (e) {
    $("timeline").replaceChildren(node("p", "error", e.message));
  }
}
const prettyReason = (r) =>
  r
    .replace(/from None to/g, "from unsighted to")
    .replace(/\[([^\]]*)\]/g, (_, l) =>
      l.trim()
        ? "Crew " + l.replace(/'/g, "").split(/,\s*/).join(" + ")
        : "no crew",
    )
    .replace(/\bneither\b/g, "no crew");
async function compare(oldId, newId, fromN, toN) {
  const panel = $("compare-panel"),
    content = $("compare-content");
  panel.classList.remove("hidden");
  content.replaceChildren(node("p", "muted", "Comparing the two saved plans…"));
  try {
    const c = await api(
      `/api/change?${new URLSearchParams({ project: state.project, old: oldId, new: newId })}`,
    );
    const crews = (l) => (l.length ? "Crew " + l.join(" + ") : "No crew");
    const row = node("div", "compare-row");
    row.append(
      node(
        "div",
        "compare-side",
        `${roman(fromN)} · ${crews(c.before_proposal)}`,
      ),
      node("span", "compare-arrow", "→"),
      node(
        "div",
        "compare-side strong",
        `${roman(toN)} · ${crews(c.after_proposal)}`,
      ),
    );
    const list = node("ul", "compare-reasons");
    (c.reason === "no change"
      ? ["No change in eligibility or the proposal."]
      : c.reason.split("; ")
    ).forEach((r) =>
      list.append(
        node("li", "", prettyReason(r.charAt(0).toUpperCase() + r.slice(1))),
      ),
    );
    content.replaceChildren(row, list);
    if (c.changed_findings.length)
      content.append(
        node(
          "p",
          "footnote",
          `Findings that changed: ${c.changed_findings.join(", ")}`,
        ),
      );
    panel.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (e) {
    content.replaceChildren(node("p", "error", e.message));
  }
}
const pct = (n, d) => (d ? Math.round((100 * n) / d) : 0);
async function loadReconcile() {
  if (!state?.assessment) return;
  try {
    const r = await api(
      `/api/reconcile?${new URLSearchParams({ project: state.project, snapshot: state.snapshot })}`,
    );
    const s = r.summary;
    $("reconcile-summary").textContent =
      `${s.claimed} claimed · ${s.verified} verified · ${s.picked} picked`;
    const stages = [
      ["on_delivery_note", "Delivery note"],
      ["accepted", "Accepted tally"],
      ["sighted", "Readable sighting"],
      ["verified", "Verified"],
      ["picked", "On the pick list"],
    ];
    $("funnels").replaceChildren(
      ...r.items.map((row) => {
        const box = node("article", "funnel");
        const top = Math.max(1, ...stages.map(([k]) => row[k]), row.required);
        box.append(
          node("h3", "", itemLabel(row.item)),
          node("p", "muted", `Crews need ${row.required}`),
        );
        const list = node("div", "funnel-bars");
        stages.forEach(([key, label]) => {
          const line = node("div", "funnel-row");
          const bar = node("span", `funnel-bar ${key}`);
          bar.style.width = `${Math.max(row[key] ? 6 : 0, pct(row[key], top))}%`;
          const track = node("span", "funnel-track");
          track.append(bar);
          line.append(
            node("span", "funnel-label", label),
            track,
            node("b", "funnel-value", String(row[key])),
          );
          list.append(line);
        });
        box.append(list);
        const short = row.required - row.verified;
        box.append(
          node(
            "p",
            short > 0 ? "funnel-note bad" : "funnel-note ok",
            short > 0
              ? `${short} short of what the crews need`
              : "Enough verified units for every crew’s need",
          ),
        );
        return box;
      }),
    );
    const names = {
      not_on_tally: "Claim only",
      not_on_note: "Paperwork gap",
      never_sighted: "Not sighted",
      unknown_unit: "Unknown unit",
      quantity_mismatch: "Quantity mismatch",
      issued: "Issued",
      quarantined: "On hold",
      disputed_location: "Two racks",
      tally_quarantined: "Tally hold",
      tally_unknown: "Tally unknown",
    };
    $("reconcile-issues").replaceChildren(
      ...r.issues.map((i) => {
        const li = node("li", "reconcile-issue");
        li.append(
          node("span", `pill issue-${i.kind}`, names[i.kind] || human(i.kind)),
          node("b", "unit", i.unit_id),
          node("span", "", i.message),
        );
        if (i.source) li.append(sourceButton(i.source, "Open record ↗"));
        return li;
      }),
      ...(r.unreadable_sightings
        ? [
            node(
              "li",
              "reconcile-issue",
              `${r.unreadable_sightings} unreadable sighting(s) count as no stock until a clearer photo is read.`,
            ),
          ]
        : []),
    );
  } catch (e) {
    $("funnels").replaceChildren(node("p", "error", e.message));
  }
}
async function loadChecks() {
  if (!state?.assessment) {
    $("check-list").replaceChildren(
      node("p", "empty-state", "Import a project to see its checks."),
    );
    return;
  }
  $("check-list").replaceChildren(
    node("p", "muted shimmer", "Ranking the open checks…"),
  );
  try {
    const r = await api(
      `/api/checks?${new URLSearchParams({ project: state.project, snapshot: state.snapshot })}`,
    );
    if (!r.checks.length) {
      $("check-list").replaceChildren(
        node(
          "p",
          "empty-state",
          "No open checks. Every tracked carton is either verified or out of stock.",
        ),
      );
      return;
    }
    $("check-list").replaceChildren(
      ...r.checks.map((c) => {
        const li = node("li", `check-item status-${c.task.status}`);
        const head = node("div", "check-head");
        head.append(
          node("span", "check-rank", roman(c.rank)),
          node("b", "unit", c.unit_id || "Unreadable label"),
          node(
            "span",
            "muted",
            c.station
              ? `at ${c.station}`
              : c.reason === "unverified"
                ? "not sighted yet"
                : "",
          ),
        );
        if (c.would_change_plan)
          head.append(node("span", "pill impact", "Could change the plan"));
        li.append(head, node("p", "check-text", c.check));
        const form = node("form", "check-form");
        const status = node("select");
        [
          ["open", "Open"],
          ["in_progress", "In progress"],
          ["done", "Checked on the floor"],
          ["cannot_find", "Cannot find it"],
        ].forEach(([v, t]) => {
          const o = node("option", "", t);
          o.value = v;
          status.append(o);
        });
        status.value = c.task.status;
        status.setAttribute(
          "aria-label",
          `Status for ${c.unit_id || "this check"}`,
        );
        const who = node("input");
        who.placeholder = "Assigned to";
        who.maxLength = 60;
        who.value = c.task.assignee;
        who.setAttribute("aria-label", "Assigned to");
        const note = node("input");
        note.placeholder = "Floor note";
        note.maxLength = 300;
        note.value = c.task.note;
        note.setAttribute("aria-label", "Floor note");
        const save = node("button", "secondary", "Save");
        save.type = "submit";
        const saved = node(
          "small",
          "muted",
          c.task.updated_at
            ? `Updated ${new Date(c.task.updated_at * 1000).toLocaleString()}`
            : "",
        );
        form.append(status, who, note, save);
        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          save.disabled = true;
          try {
            const t = await api("/api/checks/update", {
              project: state.project,
              key: c.key,
              status: status.value,
              assignee: who.value,
              note: note.value,
            });
            li.className = `check-item status-${t.status}`;
            saved.textContent = `Saved ${new Date(t.updated_at * 1000).toLocaleTimeString()}`;
          } catch (x) {
            saved.textContent = x.message;
          } finally {
            save.disabled = false;
          }
        });
        const actions = node("div", "check-actions");
        if (c.unit_id && c.reason !== "unreadable") {
          const sim = node("button", "text-button", "What if it passes?");
          sim.type = "button";
          sim.addEventListener("click", () => {
            setView("plan", true);
            simulate(c.unit_id);
          });
          actions.append(sim);
        }
        const photo = node("button", "text-button", "Add its photo");
        photo.type = "button";
        photo.addEventListener("click", () => $("capture-open").click());
        actions.append(photo);
        if (c.source) actions.append(sourceButton(c.source, "Why? ↗"));
        li.append(form, saved, actions);
        return li;
      }),
    );
  } catch (e) {
    $("check-list").replaceChildren(node("p", "error", e.message));
  }
}
let priorityOrder = [];
function renderPriorityLab() {
  const crews = Object.keys(state.assessment?.halls || {});
  $("priority-lab").classList.toggle("hidden", crews.length < 2);
  const current = (state.records.priority || []).length
    ? state.records.priority
    : (state.records.priority_groups || []).flat();
  const base = [
    ...current.filter((h) => crews.includes(h)),
    ...crews.filter((h) => !current.includes(h)),
  ];
  if (
    priorityOrder.join() === "" ||
    priorityOrder.length !== base.length ||
    !priorityOrder.every((h) => base.includes(h))
  )
    priorityOrder = base;
  $("priority-result").classList.add("hidden");
  const box = $("priority-order");
  box.replaceChildren(
    ...priorityOrder.map((h, i) => {
      const chip = node("div", "order-chip");
      chip.append(
        node("span", "order-rank", roman(i + 1)),
        node("b", "", `Crew ${h}`),
      );
      const up = node("button", "icon-button", "↑");
      up.type = "button";
      up.disabled = i === 0;
      up.setAttribute("aria-label", `Move Crew ${h} earlier`);
      up.addEventListener("click", () => {
        [priorityOrder[i - 1], priorityOrder[i]] = [
          priorityOrder[i],
          priorityOrder[i - 1],
        ];
        renderPriorityLab();
      });
      chip.append(up);
      return chip;
    }),
  );
}
async function runPriority() {
  const box = $("priority-result");
  box.classList.remove("hidden");
  box.replaceChildren(node("p", "muted", "Planning with this order…"));
  try {
    const r = await api(
      `/api/simulate-priority?${new URLSearchParams({ project: state.project, snapshot: state.snapshot, order: priorityOrder.join(",") })}`,
    );
    const crews = (l) => (l.length ? "Crew " + l.join(" + ") : "no crew");
    box.replaceChildren(
      node("p", "simulation-label", "Hypothetical · nothing saved"),
      node(
        "p",
        "simulation-result",
        r.would_change_plan
          ? `With ${priorityOrder.map((h) => "Crew " + h).join(" before ")}, ${crews(r.after.promised_halls)} would be supplied instead of ${crews(r.before.promised_halls)}.`
          : `This order keeps the same plan: ${crews(r.after.promised_halls)}.`,
      ),
      node("p", "footnote", r.note),
    );
  } catch (e) {
    box.replaceChildren(node("p", "error", e.message));
  }
}
const ratio = (r) => (r.den ? `${r.num}/${r.den}` : "—");
async function loadProof(refresh = false) {
  $("scorecard").replaceChildren(
    node("p", "muted shimmer", "Running the 24 development scenes…"),
  );
  try {
    const [ev, sys] = await Promise.all([
      api(`/api/evaluation${refresh ? "?refresh=1" : ""}`),
      api("/api/system"),
    ]);
    $("proof-caveat").textContent = ev.caveat;
    const systems = [...ev.systems, ...ev.recorded_baselines];
    const titles = {
      kitproof: "KitProof (live)",
      slip_count: "Delivery-note count (live)",
    };
    const rows = [
      ["Exact decisions", (s) => ratio(s.exact), "higher"],
      [
        "False-ready halls (crew sent without materials)",
        (s) => ratio(s.false_ready),
        "lower",
      ],
      ["Correct decisive answers", (s) => ratio(s.decisive_coverage), "higher"],
      [
        "Ambiguous scenes sent to a person",
        (s) => ratio(s.sent_to_review),
        "higher",
      ],
      ["Useful next check named", (s) => ratio(s.next_check_ok), "higher"],
      [
        "Picked units without located evidence",
        (s) => String(s.unsupported_units),
        "lower",
      ],
      ["Invented crew IDs", (s) => String(s.invalid_promised_halls), "lower"],
      [
        "Mean decision time",
        (s) => `${s.latency_ms.cold_mean.toLocaleString()} ms`,
        "lower",
      ],
      [
        "Paid API cost per decision",
        (s) => `$${s.cost_per_run_usd.toFixed(2)}`,
        "lower",
      ],
    ];
    const table = node("table", "score-table");
    const head = node("tr");
    head.append(node("th", "", "Measure"));
    systems.forEach((s) =>
      head.append(
        node(
          "th",
          s.recorded ? "recorded" : s.system === "kitproof" ? "ours" : "",
          titles[s.system] || s.system,
        ),
      ),
    );
    const thead = node("thead");
    thead.append(head);
    const body = node("tbody");
    rows.forEach(([label, fn]) => {
      const tr = node("tr");
      tr.append(node("th", "", label));
      systems.forEach((s) =>
        tr.append(node("td", s.system === "kitproof" ? "ours" : "", fn(s))),
      );
      body.append(tr);
    });
    table.append(thead, body);
    const wrap = node("div", "table-scroll");
    wrap.append(table);
    const k = ev.systems.find((s) => s.system === "kitproof");
    const lead = node("div", "proof-lead");
    lead.append(
      node("div", "proof-stat", ratio(k.exact)),
      node("p", "", "exact decisions on the team’s development scenes"),
      node("div", "proof-stat zero", String(k.false_ready.num)),
      node(
        "p",
        "",
        `crews falsely sent to work, of ${k.false_ready.den} that were not ready`,
      ),
    );
    $("scorecard").replaceChildren(
      lead,
      wrap,
      node(
        "p",
        "footnote",
        `Manifest ${ev.manifest} · fingerprint ${ev.fingerprint.slice(0, 16)}… · commit ${ev.commit} · run ${new Date(ev.date).toLocaleString()} · Python ${ev.python}`,
      ),
    );
    const slip = ev.systems.find((s) => s.system === "slip_count");
    const slipRows = Object.fromEntries(slip.rows.map((r) => [r.id, r]));
    $("scene-grid").replaceChildren(
      node("h3", "", "Scene by scene"),
      ...k.rows.map((r) => {
        const card = node("article", `scene ${r.exact ? "pass" : "fail"}`);
        const sr = slipRows[r.id];
        card.append(
          node("p", "scene-id", `${r.id} · ${r.kind}`),
          node("p", "scene-desc", ev.descriptions[r.id] || ""),
          node(
            "p",
            "scene-answer",
            `Expected ${r.expected.length ? "Crew " + r.expected.join(" + ") : "no crew"}${r.needs_review ? " + a person’s review" : ""}`,
          ),
        );
        const verdicts = node("div", "scene-verdicts");
        verdicts.append(
          node(
            "span",
            `pill ${r.exact ? "ready" : "bad"}`,
            `KitProof ${r.exact ? "✓" : "✗"}`,
          ),
        );
        if (sr)
          verdicts.append(
            node(
              "span",
              `pill ${sr.exact ? "ready" : "bad"}`,
              `Note count ${sr.exact ? "✓" : "✗"}${sr.false_ready.length ? " · false ready " + sr.false_ready.join(",") : ""}`,
            ),
          );
        card.append(verdicts);
        return card;
      }),
    );
    renderSystem(sys);
  } catch (e) {
    $("scorecard").replaceChildren(node("p", "error", e.message));
  }
}
function renderSystem(sys) {
  const lat = (l) =>
    l
      ? `${l.mean} ms mean · ${l.p95} ms p95 · ${l.samples} run${l.samples === 1 ? "" : "s"}`
      : "No runs on this server yet";
  const card = (title, lines) => {
    const box = node("article", "system-item");
    box.append(node("h3", "", title));
    const dl = node("dl");
    lines.forEach(([k, v]) => {
      const row = node("div");
      row.append(node("dt", "", k), node("dd", "", v));
      dl.append(row);
    });
    box.append(dl);
    return box;
  };
  const endpoint = `${location.origin}${sys.mcp.endpoint}`;
  const mcp = card("Callable MCP server", [
    ["Endpoint", endpoint],
    ["Transport", sys.mcp.transport],
    ["Tools", sys.mcp.tools.join(", ")],
    ["Sample project", sys.mcp.project || "—"],
  ]);
  const copy = node("button", "secondary", "Copy MCP URL");
  copy.type = "button";
  copy.addEventListener("click", () =>
    navigator.clipboard
      ?.writeText(endpoint)
      .then(() => (copy.textContent = "Copied")),
  );
  const ids = node("details", "mcp-ids");
  ids.append(node("summary", "", "Sample snapshot IDs for tool calls"));
  Object.entries(sys.mcp.snapshots || {}).forEach(([k, v]) =>
    ids.append(node("p", "mono", `${k}: ${v}`)),
  );
  mcp.append(copy, ids);
  $("system").replaceChildren(
    card("Decision engine", [
      ["Method", sys.decision_engine.name],
      ["Schema", sys.decision_engine.schema],
      ["Speed", lat(sys.decision_engine.latency_ms)],
      ["Cost", "$0 · runs on this server"],
    ]),
    card("Label reader", [
      ["Engine", sys.label_reader.name],
      ["Settings", sys.label_reader.settings],
      ["Speed", lat(sys.label_reader.latency_ms)],
      ["Privacy", sys.label_reader.runs],
      ["Cost", "$0"],
    ]),
    card("Hugging Face models", [
      [
        "Status",
        sys.models.connected ? "Connected" : "Not connected (no HF_TOKEN)",
      ],
      ["Text", sys.models.text_model],
      ["Vision", sys.models.vision_model],
      ["Speed", lat(sys.models.latency_ms)],
      ["Cost", sys.models.cost],
      ["Role", sys.models.role],
    ]),
    mcp,
  );
}
function openEventDialog() {
  const units = new Set();
  (state.assessment?.findings || []).forEach((f) => units.add(f.unit_id));
  (state.records.tally || []).forEach((r) => units.add(r.unit_id));
  (state.records.slip || []).forEach((r) => units.add(r.unit_id));
  $("event-unit").replaceChildren(
    ...[...units].sort().map((u) => {
      const o = node("option", "", u);
      o.value = u;
      return o;
    }),
  );
  $("event-crew").replaceChildren(
    ...Object.keys(state.assessment.halls).map((h) => {
      const o = node("option", "", `Crew ${h}`);
      o.value = h;
      return o;
    }),
  );
  $("event-error").textContent = "";
  $("event-note").value = "";
  $("event-rack").value = "";
  syncEventFields();
  $("event-dialog").showModal();
}
function syncEventFields() {
  const type = $("event-type").value;
  $("event-crew-field").classList.toggle("hidden", type !== "reserved");
  $("event-rack-field").classList.toggle("hidden", type !== "transferred");
  $("event-crew-field").parentElement.classList.toggle(
    "hidden",
    !["reserved", "transferred"].includes(type),
  );
  $("event-help").textContent = {
    issued:
      "Issued stock leaves the available pool for good. A later release cannot bring it back.",
    quarantined: "Held stock is excluded until a newer release.",
    released: "Releases a hold. It does not undo an issue.",
    transferred: "The unit’s current rack becomes the new one.",
    reserved:
      "A confirmed reservation is protected in every later plan. A unit already owned by another crew is refused.",
  }[type];
}
async function loadLabels(test = "") {
  if (!state?.snapshot) return;
  try {
    const r = await api(
      `/api/settings?${new URLSearchParams({ project: state.project, snapshot: state.snapshot, ...(test ? { test } : {}) })}`,
    );
    $("known-count").textContent = r.known_units;
    if (!test) {
      $("unit-masks").value = r.unit_masks;
      $("station-masks").value = r.station_masks;
      $("unit-masks").placeholder = r.defaults.unit_masks;
      $("station-masks").placeholder = r.defaults.station_masks;
    }
    if (r.test) {
      const t = r.test;
      $("label-result").textContent = t.unit_id
        ? `Counts as carton ${t.unit_id} at ${t.station}.`
        : t.unit_candidates.length > 1
          ? `Ambiguous: ${t.unit_candidates.join(", ")} would all match. The reading would ask for a check.`
          : t.unit_candidates.length === 1
            ? `Carton ${t.unit_candidates[0]} recognised, but no rack: ${t.station_issue}`
            : `No carton label recognised${t.station ? ` (rack ${t.station} found)` : ""}. Add a mask or check the spelling.`;
    }
  } catch (e) {
    $("label-result").textContent = e.message;
  }
}
async function loadFieldResults() {
  const box = $("field-body");
  if (!state.projects.includes("field-test")) {
    const start = node("button", "primary", "Start the field test");
    start.type = "button";
    start.addEventListener("click", startFieldTest);
    box.replaceChildren(
      node(
        "p",
        "muted",
        "Not started yet. Print the kit, stick the labels on 12 boxes, then start the test here or from the kit page.",
      ),
      start,
    );
    $("field-csv").classList.add("hidden");
    return;
  }
  $("field-csv").classList.remove("hidden");
  try {
    const r = await api("/api/field-trials?project=field-test");
    const o = r.overall;
    if (!o.photos) {
      box.replaceChildren(
        node(
          "p",
          "muted",
          "The field-test project is ready. Open it, tap Photo, choose the carton and rack, then read the label.",
        ),
      );
      return;
    }
    const pct = (n, d) => (d ? `${Math.round((100 * n) / d)}%` : "—");
    const lead = node("div", "proof-lead");
    lead.append(
      node("div", "proof-stat", `${o.unit_correct}/${o.photos}`),
      node("p", "", "photos where the right carton was read"),
      node(
        "div",
        `proof-stat ${o.dangerous ? "bad-stat" : "zero"}`,
        String(o.dangerous),
      ),
      node("p", "", "photos where a wrong carton was read (dangerous)"),
    );
    const outcomes = [
      ["correct", "Carton and rack right"],
      ["unit_only", "Carton right, rack missing"],
      ["wrong_rack", "Rack wrong"],
      ["wrong_unit", "Wrong carton"],
      ["abstained", "Asked for a clearer photo"],
    ];
    const tables = Object.entries(r.by_condition)
      .filter(
        ([, groups]) =>
          !(Object.keys(groups).length === 1 && groups["not recorded"]),
      )
      .map(([key, groups]) => {
        const t = node("table", "score-table");
        const h = node("tr");
        h.append(node("th", "", key));
        outcomes.forEach(([, label]) => h.append(node("th", "", label)));
        h.append(node("th", "", "Median time"));
        const thead = node("thead");
        thead.append(h);
        const body = node("tbody");
        Object.entries(groups).forEach(([value, g]) => {
          const tr = node("tr");
          tr.append(node("th", "", `${human(value)} (${g.photos})`));
          outcomes.forEach(([k]) =>
            tr.append(
              node(
                "td",
                k === "wrong_unit" && g.counts[k] ? "bad-cell" : "",
                `${g.counts[k]} · ${pct(g.counts[k], g.photos)}`,
              ),
            ),
          );
          tr.append(
            node("td", "", g.median_ms ? `${Math.round(g.median_ms)} ms` : "—"),
          );
          body.append(tr);
        });
        t.append(thead, body);
        const wrap = node("div", "table-scroll");
        wrap.append(t);
        return wrap;
      });
    const recent = node("ul", "trial-list");
    r.trials
      .slice(-10)
      .reverse()
      .forEach((t) => {
        const li = node("li", `trial ${t.outcome}`);
        li.append(
          node("b", "unit", t.truth_unit),
          node(
            "span",
            "",
            `→ ${t.read_unit || "no read"}${t.read_rack ? " @ " + t.read_rack : ""}`,
          ),
          node(
            "span",
            "muted",
            Object.values(t.conditions).map(human).join(" · "),
          ),
        );
        recent.append(li);
      });
    box.replaceChildren(
      lead,
      ...tables,
      node(
        "p",
        "footnote",
        `QR or barcode decoded on ${r.codes.photos} photo(s). ${r.note}`,
      ),
      node("h3", "", "Latest attempts"),
      recent,
    );
  } catch (e) {
    box.replaceChildren(node("p", "error", e.message));
  }
}
async function startFieldTest() {
  try {
    const r = await api("/api/field-test/start", {});
    await load(r.project, r.snapshot);
    setView("plan", true);
    notice(
      "Field test ready. Tap Photo, choose the carton and rack in front of you, then read the label.",
    );
  } catch (e) {
    notice(e.message, true);
  }
}
async function loadRealPhotos() {
  const box = $("real-photo-body");
  try {
    const r = await api("/api/real-photos");
    const readers = Object.entries(r.readers);
    const table = node("table", "score-table");
    const head = node("tr");
    head.append(node("th", "", "Outcome on real photos"));
    readers.forEach(([name]) =>
      head.append(node("th", name.includes("now") ? "ours" : "", name)),
    );
    const thead = node("thead");
    thead.append(head);
    const body = node("tbody");
    const pctOf = (n) => `${n} (${((100 * n) / r.samples).toFixed(1)}%)`;
    [
      ["Read exactly", "exact"],
      ["Confidently wrong (dangerous)", "confident_wrong"],
      ["Ambiguous, asks for a check", "ambiguous"],
      ["No read, asks for a check", "no_read"],
    ].forEach(([label, key]) => {
      const tr = node("tr");
      tr.append(node("th", "", label));
      readers.forEach(([name, v]) =>
        tr.append(
          node("td", name.includes("now") ? "ours" : "", pctOf(v.counts[key])),
        ),
      );
      body.append(tr);
    });
    const prec = node("tr");
    prec.append(node("th", "", "Correct when it does read"));
    readers.forEach(([name, v]) =>
      prec.append(
        node(
          "td",
          name.includes("now") ? "ours" : "",
          `${(100 * v.precision_when_reading).toFixed(1)}%`,
        ),
      ),
    );
    const lat = node("tr");
    lat.append(node("th", "", "Time per crop"));
    readers.forEach(([name, v]) =>
      lat.append(
        node(
          "td",
          name.includes("now") ? "ours" : "",
          `${v.latency_ms.mean} ms`,
        ),
      ),
    );
    body.append(prec, lat);
    table.append(thead, body);
    const wrap = node("div", "table-scroll");
    wrap.append(table);
    box.replaceChildren(
      wrap,
      node(
        "p",
        "footnote",
        `${r.samples} real photographed words containing digits, from ${Object.values(r.datasets).join(" and ")} on Hugging Face (run ${r.date}, threshold ${r.threshold}). ${r.interpretation}`,
      ),
      node(
        "p",
        "footnote",
        "What this means: real photos are much harder than the sample cards. The reader prefers to ask for a check rather than guess, and on a site it only counts a label that matches the project’s own unit IDs or mask, so a misread still has to collide with a real ID to matter.",
      ),
    );
  } catch (e) {
    box.replaceChildren(node("p", "muted", e.message));
  }
}
function renderAccount() {
  const account = state.account;
  const show = !!state.public_demo;
  $("signin-link").classList.toggle("hidden", !show || !!account);
  $("account-open").classList.toggle("hidden", !show || !account);
  $("public-signup").classList.toggle("hidden", !!account);
  if (account) {
    $("account-initial").textContent = (account.name || account.email)
      .trim()
      .charAt(0)
      .toUpperCase();
    $("account-name").textContent = account.name || account.email;
    $("account-title").textContent = account.name || "Account";
    $("account-email").textContent = account.email;
    $("account-since").textContent = new Date(
      account.created_at * 1000,
    ).toLocaleDateString(undefined, {
      year: "numeric",
      month: "long",
      day: "numeric",
    });
    $("account-storage").textContent =
      state.storage === "vercel_blob"
        ? "Saved after every change (Vercel Blob, private)"
        : "Saved on this server";
    $("public-title").textContent = "Signed in";
    $("public-copy").textContent =
      `Your workspace is saved to your account. Restoring the sample replaces it.`;
  } else {
    $("public-title").textContent = "Guest workspace";
    $("public-copy").textContent =
      "You have a private copy of the sample for a day. Nothing you add is seen by anyone else.";
  }
}
function renderAI() {
  const ai = state.ai || {};
  const ready = !!ai.connected && !!state.assessment;
  const a = state.assessment;
  if (!ai.connected) {
    $("ai-status").textContent =
      "A summary of this saved plan · no model needed";
    $("ai-section").classList.remove("offline");
    for (const id of [
      "briefing-run",
      "ask-form",
      "ask-suggestions",
      "answers",
      "ai-disclosure",
    ])
      $(id).classList.add("hidden");
    const box = $("briefing");
    box.classList.remove("hidden");
    box.replaceChildren();
    if (!a) {
      box.append(
        node("p", "", "Add your project records to prepare a shift briefing."),
      );
      return;
    }
    const readyCrews = a.proposal.promised_halls;
    box.append(
      node(
        "p",
        "",
        readyCrews.length
          ? `Crew ${readyCrews.join(" + ")} can receive a complete kit from the verified stock. The pick list names the physical units and their racks.`
          : a.tied_plans.length
            ? "More than one complete plan is possible. Confirm the crew priority before issuing a pick list."
            : "No crew has a complete kit yet. Delivery notes alone do not establish available stock.",
      ),
    );
    const check = a.next_useful_check;
    if (check)
      box.append(
        node(
          "p",
          "",
          `Next: ${check.unit_id || check.station || "unreadable label"} — ${check.check.charAt(0).toLowerCase() + check.check.slice(1)}.`,
        ),
      );
    const sources = node("div", "briefing-sources");
    const refs = new Set();
    for (const h of Object.values(a.halls))
      for (const p of h.picks) {
        const ref =
          p.evidence.find((r) => r.startsWith("observation:")) || p.evidence[0];
        if (ref && !refs.has(ref)) {
          refs.add(ref);
          sources.append(sourceButton(ref, `${p.unit_id} evidence ↗`));
        }
      }
    if (check?.source && !refs.has(check.source))
      sources.append(sourceButton(check.source, "Next-check record ↗"));
    if (sources.children.length) box.append(sources);
    document
      .querySelectorAll(".ai-only")
      .forEach((el) => el.classList.add("hidden"));
    return;
  }
  for (const id of [
    "briefing-run",
    "ask-form",
    "ask-suggestions",
    "answers",
    "ai-disclosure",
  ])
    $(id).classList.remove("hidden");
  $("ai-status").textContent = ai.connected
    ? `Connected · ${ai.text_model.replace(/:.*$/, "")} for text, ${ai.vision_model.replace(/:.*$/, "")} for photos`
    : "Not connected yet: add a Hugging Face token (HF_TOKEN) on the server to turn these on.";
  $("ai-section").classList.toggle("offline", !ai.connected);
  $("briefing-run").disabled = !ready;
  $("ask-input").disabled = !ready;
  $("ask-submit").disabled = !ready;
  document
    .querySelectorAll(".ai-only")
    .forEach((el) => el.classList.toggle("hidden", !ai.connected));
  const crews = Object.keys(state.assessment?.halls || {});
  const blocked = crews.find(
    (h) => !state.assessment.proposal.promised_halls.includes(h),
  );
  const questions = [
    blocked ? `Why isn’t Crew ${blocked} ready?` : "Is every crew covered?",
    "What should the storekeeper check first?",
    "Which units are reserved, and for whom?",
    "Can I trust the delivery note for J19?",
  ];
  $("ask-suggestions").replaceChildren(
    ...questions.map((q) => {
      const chip = node("button", "chip", q);
      chip.type = "button";
      chip.disabled = !ready;
      chip.addEventListener("click", () => {
        $("ask-input").value = q;
        askPlan();
      });
      return chip;
    }),
  );
}
function groundedText(text) {
  // Unit references become marks: green if found in the plan, red if the model invented them.
  const wrap = node("div", "ai-text");
  const known = new Set();
  for (const f of state.assessment?.findings || []) known.add(f.unit_id);
  for (const h of Object.values(state.assessment?.halls || {}))
    for (const p of h.picks) known.add(p.unit_id);
  for (const r of state.records?.reservations || []) known.add(r.unit_id);
  text.split(/\n+/).forEach((line) => {
    if (!line.trim()) return;
    const p = node("p");
    const label = line.match(/^\s*(Ready|Blocked|Next check|Caution):/i);
    let rest = line;
    if (label) {
      p.append(node("b", "ai-label", label[1] + ":"));
      rest = line.slice(label[0].length);
    }
    let last = 0;
    for (const m of rest.matchAll(/\[([A-Za-z0-9_-]{1,24})\]/g)) {
      p.append(document.createTextNode(rest.slice(last, m.index)));
      const mark = node("mark", known.has(m[1]) ? "ref ok" : "ref bad", m[1]);
      mark.title = known.has(m[1])
        ? "Found in the plan's evidence"
        : "Not in this plan: the model invented it";
      p.append(mark);
      last = m.index + m[0].length;
    }
    p.append(document.createTextNode(rest.slice(last)));
    wrap.append(p);
  });
  return wrap;
}
function groundingNote(r) {
  const ok = r.verified_units.length,
    bad = r.unknown_units.length;
  return node(
    "p",
    `grounding ${bad ? "bad" : "ok"}`,
    bad
      ? `${bad} unit reference${bad > 1 ? "s" : ""} not found in the plan (${r.unknown_units.join(", ")}). Treat this answer with care.`
      : `${ok} unit reference${ok === 1 ? "" : "s"} checked against the plan · all found.`,
  );
}
async function writeBriefing(refresh = false) {
  const box = $("briefing"),
    button = $("briefing-run");
  box.classList.remove("hidden");
  box.replaceChildren(
    node("p", "muted shimmer", "Reading the plan and writing the briefing…"),
  );
  button.disabled = true;
  try {
    const r = await api("/api/ai/briefing", {
      project: state.project,
      snapshot: state.snapshot,
      refresh,
    });
    const head = node("div", "briefing-head");
    head.append(
      node("span", "seal-mini", "B"),
      node(
        "p",
        "briefing-meta",
        `${r.model.replace(/:.*$/, "")} · ${r.cached ? "saved" : r.elapsed_ms + " ms"} · advisory`,
      ),
    );
    const copy = node("button", "text-button", "Copy");
    copy.type = "button";
    copy.addEventListener("click", () =>
      navigator.clipboard
        ?.writeText(r.text)
        .then(() => (copy.textContent = "Copied")),
    );
    const again = node("button", "text-button", "Write again");
    again.type = "button";
    again.addEventListener("click", () => writeBriefing(true));
    head.append(copy, again);
    box.replaceChildren(head, groundedText(r.text), groundingNote(r));
  } catch (e) {
    box.replaceChildren(node("p", "error", e.message));
  } finally {
    button.disabled = false;
  }
}
async function askPlan() {
  const question = $("ask-input").value.trim();
  if (!question) return;
  const item = node("article", "answer");
  item.append(
    node("p", "question", question),
    node("p", "muted shimmer", "Thinking with the plan’s facts…"),
  );
  $("answers").prepend(item);
  $("ask-input").value = "";
  $("ask-submit").disabled = true;
  try {
    const r = await api("/api/ai/ask", {
      project: state.project,
      snapshot: state.snapshot,
      question,
    });
    item.replaceChildren(
      node("p", "question", r.question),
      groundedText(r.text),
      groundingNote(r),
      node(
        "small",
        "muted",
        `${r.model.replace(/:.*$/, "")} · ${r.elapsed_ms} ms`,
      ),
    );
  } catch (e) {
    item.replaceChildren(
      node("p", "question", question),
      node("p", "error", e.message),
    );
  } finally {
    $("ask-submit").disabled = false;
  }
}
async function crossCheck(captureId, box, button) {
  box.classList.remove("hidden");
  box.className = "crosscheck";
  box.replaceChildren(
    node("p", "muted shimmer", "A vision model is reading the crop…"),
  );
  if (button) button.disabled = true;
  try {
    const r = await api("/api/ai/crosscheck", {
      project: state.project,
      capture_id: captureId,
    });
    box.classList.add(r.verdict);
    box.replaceChildren(
      node(
        "p",
        "crosscheck-verdict",
        {
          agree: "Readers agree",
          disagree: "Readers disagree",
          needs_check: "Check by eye",
          model_unclear: "Model unsure",
        }[r.verdict],
      ),
      node("p", "", r.message),
      node(
        "small",
        "muted",
        `Local OCR: ${r.local.unit || "unreadable"} · ${r.local.rack || "no rack"}  |  ${r.model.replace(/:.*$/, "")}: ${r.vision.unit || "unreadable"} · ${r.vision.rack || "no rack"}. The plan is unchanged.`,
      ),
    );
  } catch (e) {
    box.replaceChildren(node("p", "error", e.message));
  } finally {
    if (button) button.disabled = false;
  }
}
function filterEvidence() {
  const query = $("evidence-search").value.trim().toLowerCase();
  $("findings")
    .querySelectorAll("tr")
    .forEach((r) =>
      r.classList.toggle("hidden", !r.dataset.search.includes(query)),
    );
}

async function load(project, snapshot) {
  const q = new URLSearchParams();
  if (project) q.set("project", project);
  if (snapshot) q.set("snapshot", snapshot);
  state = await api(`/api/state?${q}`);
  $("notice").classList.add("hidden");
  $("change-section").classList.add("hidden");
  previousSnapshot = null;
  render();
  if (state.snapshot)
    history.replaceState(
      null,
      "",
      `/?${new URLSearchParams({ project: state.project, snapshot: state.snapshot, view: currentView })}`,
    );
}
async function openSource(ref) {
  const dialog = $("source-dialog"),
    content = $("source-content");
  content.replaceChildren(node("p", "muted", "Opening the archived source…"));
  if (!dialog.open) dialog.showModal();
  try {
    const source = await api(
      `/api/source?${new URLSearchParams({ project: state.project, ref })}`,
    );
    $("source-title").textContent =
      source.kind === "observation"
        ? "Photo reading"
        : source.file || "Archived evidence";
    content.replaceChildren();
    if (source.kind === "asset") {
      const image = node("img", "source-image");
      image.src = assetURL(ref);
      image.alt = "Archived source image";
      content.append(image);
    }
    if (source.row) {
      for (const [k, v] of Object.entries(source.row)) {
        const p = node("div", "source-record");
        p.append(node("b", "", human(k)), node("span", "", String(v)));
        content.append(p);
      }
    }
    if (source.asset_ref) {
      const image = node("img", "source-image");
      image.src = assetURL(source.asset_ref);
      image.alt = "Archived evidence crop";
      content.append(image);
    }
    if (source.provenance) {
      const p = source.provenance;
      content.append(
        node(
          "p",
          "field-note",
          `${p.input_kind === "synthetic_test_image" ? "Synthetic test image" : "Uploaded image"} · ${p.ocr.engine} · minimum word score ${p.minimum_word_score}. This is a threshold, not a probability.`,
        ),
      );
      if (p.photo_ref) {
        const b = node(
          "button",
          "text-button",
          "Open the full metadata-free frame",
        );
        b.type = "button";
        b.addEventListener("click", () => openSource(p.photo_ref));
        content.append(b);
      }
      const details = node("details"),
        summary = node(
          "summary",
          "text-button",
          "OCR words, crop coordinates and provenance",
        );
      details.append(summary, node("pre", "", JSON.stringify(p, null, 2)));
      content.append(details);
    }
    content.append(
      node("p", "footnote mono", `Source ${ref}`),
      node("p", "footnote mono", `SHA-256 ${source.file_hash}`),
    );
  } catch (e) {
    content.replaceChildren(node("p", "error", e.message));
  }
}
function drawCrop() {
  if (!originalImage) return;
  const c = $("crop-canvas"),
    ctx = c.getContext("2d");
  ctx.clearRect(0, 0, c.width, c.height);
  ctx.drawImage(originalImage, 0, 0);
  if (cropBox) {
    ctx.strokeStyle = "#215cc5";
    ctx.lineWidth = Math.max(3, c.width / 180);
    ctx.strokeRect(
      cropBox[0],
      cropBox[1],
      cropBox[2] - cropBox[0],
      cropBox[3] - cropBox[1],
    );
  }
}
function point(event) {
  const c = $("crop-canvas"),
    r = c.getBoundingClientRect();
  return [
    Math.round(
      Math.max(
        0,
        Math.min(c.width, ((event.clientX - r.left) * c.width) / r.width),
      ),
    ),
    Math.round(
      Math.max(
        0,
        Math.min(c.height, ((event.clientY - r.top) * c.height) / r.height),
      ),
    ),
  ];
}
function resetPreview() {
  preview = null;
  $("read-photo").classList.remove("hidden");
  $("trial-outcome")?.classList.add("hidden");
  $("crosscheck-result")?.classList.add("hidden");
  $("reading-preview").classList.add("hidden");
  $("capture-error").textContent = "";
}
async function applyCapture(id, replay, button) {
  button.disabled = true;
  try {
    const old = state.snapshot;
    const oldHalls = [...state.assessment.proposal.promised_halls];
    const result = await api(replay ? "/api/replay" : "/api/observe", {
      project: state.project,
      snapshot: old,
      capture_id: id,
    });
    await load(state.project, result.snapshot);
    previousSnapshot = old;
    $("change-section").classList.remove("hidden");
    const changed =
      JSON.stringify(oldHalls) !==
      JSON.stringify(state.assessment.proposal.promised_halls);
    $("change-title").textContent = changed
      ? "The plan has been updated"
      : "The crew plan stays the same";
    $("change-text").textContent =
      result.change.reason === "no change"
        ? "This saved reading adds no new stock. Each physical carton still counts once."
        : prettyReason(
            result.change.reason.charAt(0).toUpperCase() +
              result.change.reason.slice(1),
          ).replaceAll("; ", ". ") + ".";
    notice(
      `${result.mode === "cached_replay" ? "Saved reading reused. The label reader did not run again." : result.mode === "reviewed_demo" ? "Reviewed demo reading saved. The crew plan is updated." : "Photo reading saved. The crew plan is updated."} ${result.input_kind === "synthetic_test_image" ? "Generated or synthetic example." : ""}`,
    );
    $("capture-dialog").close();
    setView("plan");
  } catch (e) {
    if ($("capture-dialog").open) $("capture-error").textContent = e.message;
    else notice(e.message, true);
  } finally {
    button.disabled = false;
  }
}
$("project-select").addEventListener("change", (e) =>
  load(e.target.value).catch((e) => notice(e.message, true)),
);
$("snapshot-select").addEventListener("change", (e) => {
  $("change-section").classList.add("hidden");
  $("versions-dialog").close();
  load(state.project, e.target.value)
    .then(() => setView("plan"))
    .catch((e) => notice(e.message, true));
});
$("context-form").addEventListener("submit", (e) => e.preventDefault());
function syncFieldTruth() {
  const on = state?.project === "field-test";
  $("field-truth").classList.toggle("hidden", !on);
  if (!on) return;
  const units = new Set();
  (state.records.tally || []).forEach((r) => units.add(r.unit_id));
  (state.records.slip || []).forEach((r) => units.add(r.unit_id));
  const current = $("truth-unit").value;
  $("truth-unit").replaceChildren(
    ...[
      ["", "Choose the carton…"],
      ...[...units].sort().map((u) => [u, u]),
    ].map(([v, t]) => {
      const o = node("option", "", t);
      o.value = v;
      return o;
    }),
  );
  if ([...units].includes(current)) $("truth-unit").value = current;
}
$("capture-open").addEventListener("click", () => {
  syncFieldTruth();
  resetPreview();
  fileData = null;
  originalImage = null;
  cropBox = null;
  $("photo-file").value = "";
  $("crop-area").classList.add("hidden");
  $("input-kind").value = "uploaded_image";
  $("checked-station").value = "";
  $("capture-time").value = state.assessment.as_of_time + 1;
  $("capture-dialog").showModal();
});
$("capture-close").addEventListener("click", () => $("capture-dialog").close());
$("source-close").addEventListener("click", () => $("source-dialog").close());
$("previous-snapshot").addEventListener("click", () => {
  if (previousSnapshot)
    load(state.project, previousSnapshot).catch((e) => notice(e.message, true));
});
$("photo-file").addEventListener("change", async (event) => {
  resetPreview();
  fileData = null;
  originalImage = null;
  cropBox = null;
  $("crop-area").classList.add("hidden");
  const file = event.target.files[0];
  if (!file) return;
  if (file.size > 12 * 1024 * 1024) {
    $("capture-error").textContent = "Choose an image under 12 MB.";
    return;
  }
  const reader = new FileReader();
  reader.onload = () => {
    const img = new Image();
    img.onload = () => {
      originalImage = img;
      fileData = String(reader.result).split(",")[1];
      const c = $("crop-canvas");
      c.width = img.naturalWidth;
      c.height = img.naturalHeight;
      $("crop-area").classList.remove("hidden");
      drawCrop();
    };
    img.onerror = () => {
      $("capture-error").textContent =
        "This image could not be opened. Choose JPEG, PNG or WebP.";
    };
    img.src = reader.result;
  };
  reader.readAsDataURL(file);
});
$("crop-canvas").addEventListener("pointerdown", (e) => {
  dragStart = point(e);
  e.target.setPointerCapture(e.pointerId);
  resetPreview();
});
$("crop-canvas").addEventListener("pointermove", (e) => {
  if (!dragStart) return;
  const end = point(e);
  cropBox = [
    Math.min(dragStart[0], end[0]),
    Math.min(dragStart[1], end[1]),
    Math.max(dragStart[0], end[0]),
    Math.max(dragStart[1], end[1]),
  ];
  drawCrop();
});
$("crop-canvas").addEventListener("pointerup", () => {
  dragStart = null;
  if (cropBox && (cropBox[2] - cropBox[0] < 32 || cropBox[3] - cropBox[1] < 32))
    cropBox = null;
  drawCrop();
});
$("crop-canvas").addEventListener("pointercancel", () => {
  dragStart = null;
  cropBox = null;
  drawCrop();
});
$("crop-reset").addEventListener("click", () => {
  cropBox = null;
  resetPreview();
  drawCrop();
});
for (const id of ["checked-station", "input-kind", "capture-time"])
  $(id).addEventListener("change", resetPreview);
function showReadingPreview() {
  $("reading-preview").classList.remove("hidden");
  $("reading-image").src = assetURL(preview.crop_ref);
  const c = preview.classification;
  const demo = preview.provenance.reading_method === "reviewed_demo";
  $("reading-summary").replaceChildren(
    node(
      "p",
      "reading-result",
      c.unit_id
        ? `${c.unit_id} at ${c.station}`
        : "Label unreadable: no stock counted",
    ),
    node(
      "p",
      "",
      c.station_issue ||
        c.check ||
        (demo
          ? "Reviewed sample label and rack. Save this example to see the allocation change."
          : "One complete label and one rack were read. Review the crop before saving."),
    ),
  );
  $("reading-basis").textContent = demo
    ? "Generated demo scene · reviewed sample reading · no OCR performed"
    : `${preview.provenance.input_kind === "synthetic_test_image" ? "Synthetic example" : "Uploaded image"} · ${preview.provenance.ocr.engine} · ${preview.ocr_elapsed_ms} ms. ${preview.provenance.ocr.reason || ""}`;
  $("save-reading").disabled = !preview.reading;
  $("save-reading").textContent = c.unit_id
    ? "Save & update plan"
    : "Save for a clearer check";
}

$("capture-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  resetPreview();
  if (!fileData) {
    $("capture-error").textContent = "Choose a photo first.";
    return;
  }
  const fieldMode = state.project === "field-test";
  if (fieldMode && !$("truth-unit").value) {
    $("capture-error").textContent =
      "Field test: choose the carton that is really in the photo first.";
    return;
  }
  const b = $("read-photo");
  b.disabled = true;
  b.textContent = "Reading the label and rack…";
  try {
    const checked = $("checked-station").value.trim().toUpperCase();
    preview = await api("/api/capture", {
      project: state.project,
      snapshot: state.snapshot,
      image: fileData,
      crop: cropBox,
      checked_station: checked || null,
      time: Number($("capture-time").value),
      input_kind: $("input-kind").value,
    });
    showReadingPreview();
    const c = preview.classification;
    if (fieldMode) {
      try {
        const t = await api("/api/field-trial", {
          project: state.project,
          capture_id: preview.capture_id,
          truth_unit: $("truth-unit").value,
          truth_rack: $("truth-rack").value,
          device: (
            navigator.userAgentData?.platform ||
            navigator.platform ||
            ""
          ).slice(0, 40),
          conditions: {
            light: $("cond-light").value,
            distance: $("cond-distance").value,
            angle: $("cond-angle").value,
            label: $("cond-label").value,
          },
        });
        const text = {
          correct: `Correct: read ${t.read_unit}${t.read_rack ? " at " + t.read_rack : ""}, as you said.`,
          unit_only: `Carton right (${t.read_unit}), but the rack card was not read.`,
          wrong_rack: `Carton right, rack wrong: read ${t.read_rack}, you said ${t.truth_rack}.`,
          wrong_unit: `Wrong carton: read ${t.read_unit}, you said ${t.truth_unit}. This is the dangerous case.`,
          abstained:
            "No carton read: KitProof asks for a clearer photo instead of guessing.",
        }[t.outcome];
        $("trial-outcome").textContent =
          `Field test · ${text}${t.code_read ? " (QR or barcode decoded)" : ""}`;
        $("trial-outcome").className = `trial-outcome ${t.outcome}`;
      } catch (x) {
        $("trial-outcome").textContent =
          `Field test not recorded: ${x.message}`;
        $("trial-outcome").className = "trial-outcome wrong_unit";
      }
    }
    $("save-reading").textContent = c.unit_id
      ? "Save & update plan"
      : "Save for a clearer check";
    $("reading-preview").scrollIntoView({
      behavior: "instant",
      block: "nearest",
    });
  } catch (e) {
    $("capture-error").textContent = e.message;
  } finally {
    b.disabled = false;
    b.textContent = "Read label & rack";
  }
});
$("save-reading").addEventListener("click", () => {
  if (preview) applyCapture(preview.capture_id, false, $("save-reading"));
});

document
  .querySelectorAll("[data-view]")
  .forEach((b) =>
    b.addEventListener("click", () => setView(b.dataset.view, true)),
  );
$("step-records").addEventListener("click", () => setView("records", true));
$("step-photos").addEventListener("click", () => $("capture-open").click());
$("step-picks").addEventListener("click", () =>
  $("decision-banner").scrollIntoView({ behavior: "smooth", block: "center" }),
);
$("next-photo").addEventListener("click", () => $("capture-open").click());
$("evidence-search").addEventListener("input", filterEvidence);
for (const [open, dialog, close] of [
  ["versions-open", "versions-dialog", "versions-close"],
  ["how-open", "how-dialog", "how-close"],
]) {
  $(open).addEventListener("click", () => $(dialog).showModal());
  $(close).addEventListener("click", () => $(dialog).close());
}
document.querySelectorAll(".import-open").forEach((b) =>
  b.addEventListener("click", () => {
    $("import-error").textContent = "";
    $("import-dialog").showModal();
  }),
);
$("import-close").addEventListener("click", () => $("import-dialog").close());
$("records-files").addEventListener("change", () => {
  $("import-file-list").replaceChildren(
    ...Array.from($("records-files").files).map((f) =>
      node("span", "", f.name),
    ),
  );
});
$("import-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const b = $("import-submit");
  b.disabled = true;
  b.textContent = "Checking and importing records…";
  $("import-error").textContent = "";
  try {
    const files = {};
    for (const file of $("records-files").files) {
      if (file.size > 1024 * 1024)
        throw new Error("Each CSV must be under 1 MB.");
      if (Object.hasOwn(files, file.name))
        throw new Error("Choose each CSV filename only once.");
      files[file.name] = await file.text();
    }
    const result = await api("/api/import", {
      project: $("import-project").value.trim(),
      files,
    });
    await load(result.project, result.snapshot);
    $("import-dialog").close();
    walkthrough = false;
    setView("records", true);
    notice(
      "Project records imported. Review the material lists, then add carton photos.",
    );
  } catch (e) {
    $("import-error").textContent = e.message;
  } finally {
    b.disabled = false;
    b.textContent = "Import & open project";
  }
});
async function startWalkthrough() {
  if ($("how-dialog").open) $("how-dialog").close();
  try {
    await load("two-halls");
    const start = state.snapshots.find((s) => s.label === "photo_start");
    if (!start)
      throw new Error(
        "The sample project is unavailable. Start the app in demo mode to try it.",
      );
    walkthrough = true;
    await load("two-halls", start.id);
    setView("plan", true);
    notice(
      "Sample started: the delivery note lists three cartons, but none has been sighted. Choose a sample photo to begin.",
    );
  } catch (e) {
    notice(e.message, true);
  }
}
$("walkthrough-start").addEventListener("click", startWalkthrough);
$("fab-capture").addEventListener("click", () => $("capture-open").click());
$("label-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await api("/api/settings", {
      project: state.project,
      unit_masks: $("unit-masks").value,
      station_masks: $("station-masks").value,
    });
    $("label-result").textContent =
      "Label formats saved. New photo readings use them.";
  } catch (x) {
    $("label-result").textContent = x.message;
  }
});
$("label-test").addEventListener("submit", (e) => {
  e.preventDefault();
  const sample = $("label-sample").value.trim();
  if (sample) loadLabels(sample);
});
const syncOnline = () =>
  $("offline-banner").classList.toggle("hidden", navigator.onLine);
window.addEventListener("online", syncOnline);
window.addEventListener("offline", syncOnline);
syncOnline();
if ("serviceWorker" in navigator && location.protocol === "https:") {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}
$("priority-run").addEventListener("click", runPriority);
$("proof-run").addEventListener("click", () => loadProof(true));
$("event-open").addEventListener("click", openEventDialog);
$("event-close").addEventListener("click", () => $("event-dialog").close());
$("event-type").addEventListener("change", syncEventFields);
$("event-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const button = $("event-submit");
  button.disabled = true;
  $("event-error").textContent = "";
  try {
    const type = $("event-type").value;
    const old = state.snapshot;
    const oldHalls = [...state.assessment.proposal.promised_halls];
    const r = await api("/api/event", {
      project: state.project,
      snapshot: old,
      type,
      unit_id: $("event-unit").value,
      hall:
        type === "reserved"
          ? $("event-crew").value
          : type === "transferred"
            ? $("event-rack").value.trim()
            : null,
      note: $("event-note").value,
    });
    await load(state.project, r.snapshot);
    previousSnapshot = old;
    $("event-dialog").close();
    setView("plan");
    $("change-section").classList.remove("hidden");
    const changed =
      JSON.stringify(oldHalls) !==
      JSON.stringify(state.assessment.proposal.promised_halls);
    $("change-title").textContent = changed
      ? "The plan has been updated"
      : "The crew plan stays the same";
    $("change-text").textContent =
      prettyReason(
        r.change.reason.charAt(0).toUpperCase() + r.change.reason.slice(1),
      ).replaceAll("; ", ". ") + ".";
    notice(
      `Stock event saved with its own source record (${human(type)} · ${r.event.unit_id}).`,
    );
  } catch (x) {
    $("event-error").textContent = x.message;
  } finally {
    button.disabled = false;
  }
});
$("briefing-run").addEventListener("click", () => writeBriefing(false));
$("ask-form").addEventListener("submit", (e) => {
  e.preventDefault();
  askPlan();
});
$("crosscheck-preview").addEventListener("click", (e) => {
  if (preview)
    crossCheck(preview.capture_id, $("crosscheck-result"), e.currentTarget);
});
$("account-open").addEventListener("click", () => {
  $("password-message").textContent = "";
  $("delete-message").textContent = "";
  $("account-dialog").showModal();
});
$("account-close").addEventListener("click", () => $("account-dialog").close());
$("signout").addEventListener("click", async () => {
  await api("/api/auth/logout", {}).catch(() => {});
  location.assign("/login");
});
$("signout-all").addEventListener("click", async () => {
  try {
    await api("/api/auth/logout-all", {});
    location.assign("/login");
  } catch (e) {
    notice(e.message, true);
  }
});
$("password-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = $("password-message");
  msg.className = "error";
  try {
    await api("/api/auth/password", {
      current: $("pw-current").value,
      new: $("pw-new").value,
    });
    $("pw-current").value = "";
    $("pw-new").value = "";
    msg.className = "success";
    msg.textContent = "Password updated. Other devices have been signed out.";
  } catch (x) {
    msg.textContent = x.message;
  }
});
$("delete-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await api("/api/auth/delete", { password: $("delete-password").value });
    location.assign("/login");
  } catch (x) {
    $("delete-message").textContent = x.message;
  }
});
$("simulate-next").addEventListener("click", (e) => {
  if (e.currentTarget.dataset.unit) simulate(e.currentTarget.dataset.unit);
});
$("compare-close").addEventListener("click", () =>
  $("compare-panel").classList.add("hidden"),
);
$("reset-demo").addEventListener("click", async (e) => {
  const b = e.currentTarget;
  b.disabled = true;
  try {
    await api("/api/reset", {});
    walkthrough = false;
    await load("two-halls");
    setView("plan", true);
    notice(
      "The original sample is restored. Your earlier readings were removed from this copy.",
    );
  } catch (x) {
    notice(x.message, true);
  } finally {
    b.disabled = false;
  }
});
document.addEventListener("keydown", (e) => {
  if (e.key === "/" && !e.target.closest("input, textarea, select, dialog")) {
    e.preventDefault();
    setView("evidence", false);
    $("evidence-search").focus();
  }
});
$("how-try").addEventListener("click", startWalkthrough);
$("walkthrough-close").addEventListener("click", () => {
  walkthrough = false;
  render();
});
for (const [name, title, description] of [
  ["j17-g1", "J17 at the gate", "One carton arrives"],
  ["j17-r1", "J17 at rack R1", "Same carton, new location"],
  ["j18-r2", "J18 at rack R2", "The second kit changes the plan"],
  ["unreadable-r2", "An unreadable label", "Ask for a clearer photo"],
]) {
  const b = node("button", "sample-photo");
  b.type = "button";
  const img = node("img");
  img.src = "/api/sample-photo?name=scene-" + name;
  img.alt = "Generated demo scene: " + title;
  b.append(img, node("b", "", title), node("small", "", description));
  b.addEventListener("click", async () => {
    b.disabled = true;
    try {
      resetPreview();
      fileData = null;
      $("photo-file").value = "";
      $("crop-area").classList.add("hidden");
      $("input-kind").value = "synthetic_test_image";
      $("checked-station").value = "";
      $("capture-time").value = state.assessment.as_of_time + 1;
      preview = await api("/api/demo-reading", {
        project: state.project,
        snapshot: state.snapshot,
        name,
        time: state.assessment.as_of_time + 1,
      });
      showReadingPreview();
      $("read-photo").classList.add("hidden");
      $("capture-dialog").showModal();
      document
        .querySelectorAll(".sample-photo")
        .forEach((x) => x.classList.remove("chosen"));
      b.classList.add("chosen");
    } catch (e) {
      notice(e.message, true);
    } finally {
      b.disabled = false;
    }
  });
  $("sample-photos").append(b);
}

const initialParams = new URLSearchParams(location.search);
load(initialParams.get("project"), initialParams.get("snapshot"))
  .then(() => {
    setView(initialParams.get("view") || "plan");
    if (initialParams.get("field") === "1" && state.project === "field-test")
      notice(
        "Field test ready. Tap Photo, choose the carton and rack in front of you, then read the label.",
      );
    const welcome = initialParams.get("welcome");
    if (welcome && state.account) {
      notice(
        welcome === "new"
          ? `Welcome, ${state.account.name}. Your sample workspace is now saved to your account.`
          : `Welcome back, ${state.account.name}. Your saved workspace is open.`,
      );
      history.replaceState(
        null,
        "",
        location.pathname +
          "?" +
          new URLSearchParams({
            project: state.project,
            snapshot: state.snapshot,
            view: currentView,
          }),
      );
    }
    if (location.pathname === "/capture") {
      $("capture-time").value = state.assessment.as_of_time + 1;
      $("capture-dialog").showModal();
    }
  })
  .catch((e) => notice(e.message, true));
