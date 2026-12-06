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
    ? { C: "Item C kit", RA: "A rail", RB: "B rail" }[item] || item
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
  currentView = ["plan", "evidence", "records", "history"].includes(view)
    ? view
    : "plan";
  for (const id of ["plan", "evidence", "records", "history"])
    $("view-" + id).classList.toggle("hidden", id !== currentView);
  document.querySelectorAll("[data-view]").forEach((b) => {
    b.classList.toggle("active", b.dataset.view === currentView);
    if (b.dataset.view === currentView) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  });
  const copy = {
    plan: [
      "Plan the next shift",
      "Know which crew has every material it needs. See the proof behind each pick.",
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
  };
  if (currentView === "history") loadTimeline();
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
    halls.length ? "m22 33 7 7 14-15" : a.tied_plans.length ? "M32 21v14M32 42v1" : "M22 32h20",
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
    `Capture order ${a.as_of_time} · ${Object.keys(a.revisions).length} material-list revision(s)`;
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
      row.append(
        node("td", "", f.unit_id),
        node("td", "", f.location || "Not verified"),
      );
      const status = node("td");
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
          `${c.provenance.input_kind === "synthetic_test_image" ? "Synthetic sample image" : "Uploaded photo"} · saved reading`,
        ),
      );
      const b = node("button", "secondary", "Reuse saved reading");
      b.type = "button";
      b.disabled = !c.reading;
      b.addEventListener("click", () => applyCapture(c.capture_id, true, b));
      const actions = node("div", "capture-actions");
      actions.append(b);
      if (state.ai?.connected) {
        const x = node("button", "text-button", "Cross-check with a vision model");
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
  $("ocr-note").textContent = state.ocr_available
    ? "The label reader runs on this computer. Your images are not sent to a model service."
    : "The local label reader is unavailable. The reading will stay unresolved until Tesseract is installed.";
}
async function simulate(unit) {
  const box = $("simulation");
  box.classList.remove("hidden");
  box.replaceChildren(node("p", "muted", `Simulating a passed check on ${unit}…`));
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
    box.append(node("p", "footnote", "The carton still needs the real check before it is counted."));
    box.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (e) {
    box.replaceChildren(node("p", "error", e.message));
  }
}
const roman = (n) => {
  const map = [[1000,"M"],[900,"CM"],[500,"D"],[400,"CD"],[100,"C"],[90,"XC"],[50,"L"],[40,"XL"],[10,"X"],[9,"IX"],[5,"V"],[4,"IV"],[1,"I"]];
  let out = "";
  for (const [v, r] of map) while (n >= v) { out += r; n -= v; }
  return out;
};
async function loadTimeline() {
  if (!state?.project || !state.assessment) {
    $("timeline").replaceChildren(node("p", "empty-state", "Import a project to start its ledger."));
    return;
  }
  $("timeline").replaceChildren(node("p", "muted", "Reading the ledger…"));
  try {
    const t = await api(`/api/timeline?${new URLSearchParams({ project: state.project })}`);
    const labels = Object.fromEntries(state.snapshots.map((s) => [s.id, s.label]));
    $("history-count").textContent = `${t.entries.length} saved plan${t.entries.length === 1 ? "" : "s"}`;
    $("timeline").replaceChildren(
      ...t.entries.map((e, i) => {
        const li = node("li", `timeline-entry${e.snapshot === state.snapshot ? " current" : ""}`);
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
        const label = labels[e.snapshot] && sampleLabels[labels[e.snapshot]]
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
          node("span", "", `${e.verified_units} of ${e.tracked_units} units verified`),
          node("span", "", `${e.open_checks} open check${e.open_checks === 1 ? "" : "s"}`),
          node("span", "", `capture order ${e.as_of_time}`),
        );
        const actions = node("div", "timeline-actions");
        const open = node("button", "secondary", e.snapshot === state.snapshot ? "Open now" : "Open this plan");
        open.type = "button";
        open.disabled = e.snapshot === state.snapshot;
        open.addEventListener("click", () =>
          load(state.project, e.snapshot).then(() => setView("plan", true)).catch((x) => notice(x.message, true)),
        );
        actions.append(open);
        const parentIndex = t.entries.findIndex((x) => x.snapshot === e.parent);
        if (parentIndex >= 0) {
          const diff = node("button", "text-button", `What did this reading change from ${roman(parentIndex + 1)}?`);
          diff.type = "button";
          diff.addEventListener("click", () => compare(e.parent, e.snapshot, parentIndex + 1, i + 1));
          actions.append(diff);
        }
        body.append(node("p", "eyebrow", label), title, facts, meter,
          node("small", "muted", `Evidence completeness ${e.evidence_completeness}/100 · not a probability`), actions);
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
      l.trim() ? "Crew " + l.replace(/'/g, "").split(/,\s*/).join(" + ") : "no crew",
    )
    .replace(/\bneither\b/g, "no crew");
async function compare(oldId, newId, fromN, toN) {
  const panel = $("compare-panel"), content = $("compare-content");
  panel.classList.remove("hidden");
  content.replaceChildren(node("p", "muted", "Comparing the two saved plans…"));
  try {
    const c = await api(`/api/change?${new URLSearchParams({ project: state.project, old: oldId, new: newId })}`);
    const crews = (l) => (l.length ? "Crew " + l.join(" + ") : "No crew");
    const row = node("div", "compare-row");
    row.append(
      node("div", "compare-side", `${roman(fromN)} · ${crews(c.before_proposal)}`),
      node("span", "compare-arrow", "→"),
      node("div", "compare-side strong", `${roman(toN)} · ${crews(c.after_proposal)}`),
    );
    const list = node("ul", "compare-reasons");
    (c.reason === "no change" ? ["No change in eligibility or the proposal."] : c.reason.split("; ")).forEach((r) =>
      list.append(node("li", "", prettyReason(r.charAt(0).toUpperCase() + r.slice(1)))),
    );
    content.replaceChildren(row, list);
    if (c.changed_findings.length)
      content.append(node("p", "footnote", `Findings that changed: ${c.changed_findings.join(", ")}`));
    panel.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (e) {
    content.replaceChildren(node("p", "error", e.message));
  }
}
function renderAccount() {
  const account = state.account;
  const show = !!state.public_demo;
  $("signin-link").classList.toggle("hidden", !show || !!account);
  $("account-open").classList.toggle("hidden", !show || !account);
  $("public-signup").classList.toggle("hidden", !!account);
  if (account) {
    $("account-initial").textContent = (account.name || account.email).trim().charAt(0).toUpperCase();
    $("account-name").textContent = account.name || account.email;
    $("account-title").textContent = account.name || "Account";
    $("account-email").textContent = account.email;
    $("account-since").textContent = new Date(account.created_at * 1000).toLocaleDateString(undefined, {
      year: "numeric", month: "long", day: "numeric",
    });
    $("account-storage").textContent =
      state.storage === "vercel_blob"
        ? "Saved after every change (Vercel Blob, private)"
        : "Saved on this server";
    $("public-title").textContent = "Signed in";
    $("public-copy").textContent = `Your workspace is saved to your account. Restoring the sample replaces it.`;
  } else {
    $("public-title").textContent = "Guest workspace";
    $("public-copy").textContent =
      "You have a private copy of the sample for a day. Nothing you add is seen by anyone else.";
  }
}
function renderAI() {
  const ai = state.ai || {};
  const ready = !!ai.connected && !!state.assessment;
  $("ai-status").textContent = ai.connected
    ? `Connected · ${ai.text_model.replace(/:.*$/, "")} for text, ${ai.vision_model.replace(/:.*$/, "")} for photos`
    : "Not connected yet: add a Hugging Face token (HF_TOKEN) on the server to turn these on.";
  $("ai-section").classList.toggle("offline", !ai.connected);
  $("briefing-run").disabled = !ready;
  $("ask-input").disabled = !ready;
  $("ask-submit").disabled = !ready;
  document.querySelectorAll(".ai-only").forEach((el) => el.classList.toggle("hidden", !ai.connected));
  const crews = Object.keys(state.assessment?.halls || {});
  const blocked = crews.find((h) => !state.assessment.proposal.promised_halls.includes(h));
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
  for (const h of Object.values(state.assessment?.halls || {})) for (const p of h.picks) known.add(p.unit_id);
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
      mark.title = known.has(m[1]) ? "Found in the plan's evidence" : "Not in this plan: the model invented it";
      p.append(mark);
      last = m.index + m[0].length;
    }
    p.append(document.createTextNode(rest.slice(last)));
    wrap.append(p);
  });
  return wrap;
}
function groundingNote(r) {
  const ok = r.verified_units.length, bad = r.unknown_units.length;
  return node(
    "p",
    `grounding ${bad ? "bad" : "ok"}`,
    bad
      ? `${bad} unit reference${bad > 1 ? "s" : ""} not found in the plan (${r.unknown_units.join(", ")}). Treat this answer with care.`
      : `${ok} unit reference${ok === 1 ? "" : "s"} checked against the plan · all found.`,
  );
}
async function writeBriefing(refresh = false) {
  const box = $("briefing"), button = $("briefing-run");
  box.classList.remove("hidden");
  box.replaceChildren(node("p", "muted shimmer", "Reading the plan and writing the briefing…"));
  button.disabled = true;
  try {
    const r = await api("/api/ai/briefing", { project: state.project, snapshot: state.snapshot, refresh });
    const head = node("div", "briefing-head");
    head.append(
      node("span", "seal-mini", "B"),
      node("p", "briefing-meta", `${r.model.replace(/:.*$/, "")} · ${r.cached ? "saved" : r.elapsed_ms + " ms"} · advisory`),
    );
    const copy = node("button", "text-button", "Copy");
    copy.type = "button";
    copy.addEventListener("click", () => navigator.clipboard?.writeText(r.text).then(() => (copy.textContent = "Copied")));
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
  item.append(node("p", "question", question), node("p", "muted shimmer", "Thinking with the plan’s facts…"));
  $("answers").prepend(item);
  $("ask-input").value = "";
  $("ask-submit").disabled = true;
  try {
    const r = await api("/api/ai/ask", { project: state.project, snapshot: state.snapshot, question });
    item.replaceChildren(
      node("p", "question", r.question),
      groundedText(r.text),
      groundingNote(r),
      node("small", "muted", `${r.model.replace(/:.*$/, "")} · ${r.elapsed_ms} ms`),
    );
  } catch (e) {
    item.replaceChildren(node("p", "question", question), node("p", "error", e.message));
  } finally {
    $("ask-submit").disabled = false;
  }
}
async function crossCheck(captureId, box, button) {
  box.classList.remove("hidden");
  box.className = "crosscheck";
  box.replaceChildren(node("p", "muted shimmer", "A vision model is reading the crop…"));
  if (button) button.disabled = true;
  try {
    const r = await api("/api/ai/crosscheck", { project: state.project, capture_id: captureId });
    box.classList.add(r.verdict);
    box.replaceChildren(
      node("p", "crosscheck-verdict", { agree: "Readers agree", disagree: "Readers disagree", needs_check: "Check by eye", model_unclear: "Model unsure" }[r.verdict]),
      node("p", "", r.message),
      node("small", "muted", `Local OCR: ${r.local.unit || "unreadable"} · ${r.local.rack || "no rack"}  |  ${r.model.replace(/:.*$/, "")}: ${r.vision.unit || "unreadable"} · ${r.vision.rack || "no rack"}. The plan is unchanged.`),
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
        : prettyReason(result.change.reason.charAt(0).toUpperCase() + result.change.reason.slice(1)).replaceAll("; ", ". ") + ".";
    notice(
      `${result.mode === "cached_replay" ? "Saved reading reused (cached). The label reader did not run again." : "Photo reading saved. The crew plan is updated."} ${result.input_kind === "synthetic_test_image" ? "Synthetic sample input." : ""}`,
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
$("capture-open").addEventListener("click", () => {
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
$("capture-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  resetPreview();
  if (!fileData) {
    $("capture-error").textContent = "Choose a photo first.";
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
    $("reading-preview").classList.remove("hidden");
    $("reading-image").src = assetURL(preview.crop_ref);
    const c = preview.classification,
      s = $("reading-summary");
    s.replaceChildren(
      node(
        "p",
        "reading-result",
        c.unit_id
          ? `${c.unit_id} at ${c.station}`
          : `Label ${human(c.evidence_quality)}: no stock counted`,
      ),
      node(
        "p",
        "",
        c.station_issue ||
          c.check ||
          "One complete label and one rack were read. Review the crop before saving.",
      ),
    );
    $("reading-basis").textContent =
      `${preview.provenance.input_kind === "synthetic_test_image" ? "Synthetic test image" : "Uploaded image"} · ${preview.provenance.ocr.engine} · ${preview.ocr_elapsed_ms} ms. ${preview.provenance.ocr.reason || ""}`;
    $("save-reading").disabled = !preview.reading;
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
$("briefing-run").addEventListener("click", () => writeBriefing(false));
$("ask-form").addEventListener("submit", (e) => {
  e.preventDefault();
  askPlan();
});
$("crosscheck-preview").addEventListener("click", (e) => {
  if (preview) crossCheck(preview.capture_id, $("crosscheck-result"), e.currentTarget);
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
    await api("/api/auth/password", { current: $("pw-current").value, new: $("pw-new").value });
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
$("compare-close").addEventListener("click", () => $("compare-panel").classList.add("hidden"));
$("reset-demo").addEventListener("click", async (e) => {
  const b = e.currentTarget;
  b.disabled = true;
  try {
    await api("/api/reset", {});
    walkthrough = false;
    await load("two-halls");
    setView("plan", true);
    notice("The original sample is restored. Your earlier readings were removed from this copy.");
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
  img.src = "/api/sample-photo?name=" + name;
  img.alt = "Synthetic " + title + " test card";
  b.append(img, node("b", "", title), node("small", "", description));
  b.addEventListener("click", async () => {
    b.disabled = true;
    try {
      const response = await fetch("/api/sample-photo?name=" + name);
      if (!response.ok)
        throw new Error("The sample image could not be loaded.");
      const file = new File([await response.blob()], name + ".png", {
        type: "image/png",
      });
      const transfer = new DataTransfer();
      transfer.items.add(file);
      $("photo-file").files = transfer.files;
      $("input-kind").value = "synthetic_test_image";
      $("checked-station").value = "";
      $("capture-time").value = state.assessment.as_of_time + 1;
      $("photo-file").dispatchEvent(new Event("change"));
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
    const welcome = initialParams.get("welcome");
    if (welcome && state.account) {
      notice(welcome === "new"
        ? `Welcome, ${state.account.name}. Your sample workspace is now saved to your account.`
        : `Welcome back, ${state.account.name}. Your saved workspace is open.`);
      history.replaceState(null, "", location.pathname + "?" + new URLSearchParams({ project: state.project, snapshot: state.snapshot, view: currentView }));
    }
    if (location.pathname === "/capture") {
      $("capture-time").value = state.assessment.as_of_time + 1;
      $("capture-dialog").showModal();
    }
  })
  .catch((e) => notice(e.message, true));
