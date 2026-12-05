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
function evidenceLabel(ref, i) {
  return ref.startsWith("observation:")
    ? "Photo reading"
    : ref.startsWith("asset:")
      ? "Photo crop"
      : `Record ${i + 1}`;
}
function render() {
  $("project-select").replaceChildren(
    ...state.projects.map((p) => {
      const o = node("option", "", p);
      o.value = p;
      return o;
    }),
  );
  $("project-select").value = state.project;
  $("snapshot-select").replaceChildren(
    ...state.snapshots.map((s) => {
      const o = node("option", "", `${human(s.label)} · ${s.id.slice(5, 13)}`);
      o.value = s.id;
      return o;
    }),
  );
  $("snapshot-select").value = state.snapshot;
  $("print-link").href =
    `/print?${new URLSearchParams({ project: state.project, snapshot: state.snapshot || "" })}`;
  const a = state.assessment;
  if (!a) {
    $("decision-title").textContent = "Import project records to begin";
    $("decision-detail").textContent =
      "Follow the project import command in the README, then refresh this page.";
    $("capture-open").disabled = true;
    return;
  }
  const halls = a.proposal.promised_halls;
  $("decision-title").textContent = halls.length
    ? `Crew ${halls.join(" + ")} can be staged`
    : a.tied_plans.length
      ? "A person needs to choose the plan"
      : "No complete kit is ready";
  $("decision-detail").textContent = halls.length
    ? "Every proposed unit has a readable identity, an accepted tally and a current location. Existing reservations stay protected."
    : a.tied_plans.length
      ? "The best plans have equal priority. No crew is promised until a person resolves the tie."
      : "Keep the crew unpromised. Check the gaps and the evidence below.";
  $("evidence-mode").textContent = a.evidence_label;
  $("confidence-basis").textContent = `Evidence completeness ${a.confidence.score}/100 · not a probability`;
  $("as-of").textContent =
    `Project tick ${a.as_of_time} · ${Object.keys(a.revisions).length} BOM revision(s)`;
  $("snapshot-id").textContent = `Snapshot ${state.snapshot}`;
  $("halls").replaceChildren(
    ...Object.entries(a.halls).map(([id, h]) => {
      const card = node("article", `hall ${h.status}`),
        symbol = node("div", "hall-symbol", id),
        content = node("div"),
        title = node("div", "hall-title");
      title.append(
        node("h3", "", `Crew ${id}`),
        node(
          "span",
          `pill ${h.status}`,
          h.status === "ready"
            ? "Complete kit"
            : h.status === "review"
              ? "Human choice"
              : "Not promised",
        ),
      );
      content.append(title);
      if (h.picks.length)
        for (const p of h.picks) {
          const row = node("div", "pick");
          row.append(
            node("span", "unit", p.unit_id),
            node("span", "", `${p.quantity} × ${p.item_id}`),
            node("span", "rack", `Rack ${p.station}`),
          );
          if (p.evidence.length)
            row.append(sourceButton(p.evidence[0], "See proof"));
          content.append(row);
        }
      else {
        const gaps =
          typeof h.gap === "object"
            ? Object.entries(h.gap)
                .filter(([, q]) => q > 0)
                .map(([i, q]) => `${q} × ${i}`)
                .join(", ")
            : h.gap;
        content.append(
          node(
            "p",
            "hall-gap",
            typeof h.gap === "number"
              ? `${h.gap} required material unit(s) short in this simultaneous plan.`
              : `Missing from this simultaneous plan: ${gaps || "unresolved priority"}.`,
          ),
        );
      }
      const req =
        typeof h.required === "object"
          ? Object.entries(h.required)
              .map(([i, q]) => `${q} × ${i}`)
              .join(" + ")
          : h.required;
      content.append(node("p", "footnote", `Complete material list: ${req}.`));
      card.append(symbol, content);
      return card;
    }),
  );
  $("alternatives").textContent = a.tied_plans.length
    ? `Tied plans: ${a.tied_plans.map((p) => p.join(" + ")).join(" or ")}. These are alternatives.`
    : a.single_hall_alternatives.length
      ? `Individually feasible: ${a.single_hall_alternatives.join(", ")}. Alternatives are not simultaneous promises.`
      : "";
  const check = a.next_useful_check,
    next = $("next-check");
  next.replaceChildren();
  if (check) {
    next.append(
      node("p", "check-target", check.unit_id || check.station || "Evidence"),
      node("p", "check-copy", check.check),
      node(
        "small",
        "",
        check.station ? `Go to ${check.station}` : "Find the current rack",
      ),
      node(
        "small",
        "",
        check.would_change_plan
          ? "A successful check could change this proposal."
          : check.impact_basis ||
              "Resolve this evidence before counting the unit.",
      ),
    );
    if (check.source)
      next.append(sourceButton(check.source, "Open the supporting record"));
  } else
    next.append(
      node(
        "p",
        "check-copy",
        a.tied_plans.length
          ? "Ask the superintendent to resolve the equal-priority plans. No reservation is written here."
          : "No unresolved stock check is currently recorded. Review the pick evidence before staging.",
      ),
    );
  $("unit-count").textContent =
    `${a.eligible_units.length} eligible physical units`;
  $("findings").replaceChildren(
    ...a.findings.map((f) => {
      const row = node("tr");
      row.append(
        node("td", "", f.unit_id),
        node("td", "", f.location || "Unverified"),
      );
      const status = node("td");
      status.append(node("span", `pill ${f.status}`, human(f.status)));
      status.append(node("small", "muted", ` ${Object.values(f.evidence_checks).filter(Boolean).length}/3 evidence checks`));
      row.append(status);
      const sources = node("td"),
        links = node("div", "source-links");
      f.evidence.forEach((r, i) =>
        links.append(sourceButton(r, evidenceLabel(r, i))),
      );
      sources.append(links);
      row.append(sources);
      return row;
    }),
  );
  $("reviews").replaceChildren(
    ...a.review_requests.map((r) => {
      const p = node(
        "p",
        "review-item",
        `Check ${r.unit_id || r.station || "unknown label"}: ${r.check}`,
      );
      if (r.source)
        p.append(
          document.createTextNode(" "),
          sourceButton(r.source, "Open evidence"),
        );
      return p;
    }),
  );
  $("capture-list").replaceChildren(
    ...state.captures.map((c) => {
      const row = node("div", "capture-item"),
        image = node("img");
      image.src = assetURL(c.crop_ref);
      image.alt = "Saved evidence crop";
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
          `${c.provenance.input_kind === "synthetic_test_image" ? "Synthetic test image" : "Uploaded image"} · ${c.provenance.ocr.engine}`,
        ),
        node(
          "small",
          "",
          `${c.ocr_elapsed_ms} ms OCR · replay uses this saved reading`,
        ),
      );
      const b = node("button", "secondary", "Replay saved reading");
      b.type = "button";
      b.disabled = !c.reading;
      b.addEventListener("click", () => applyCapture(c.capture_id, true, b));
      row.append(image, info, b);
      return row;
    }),
  );
  if (!state.captures.length)
    $("capture-list").append(
      node(
        "p",
        "empty-state",
        "No uploaded photo readings yet. Add a photo to preview its label and rack.",
      ),
    );
  $("ocr-note").textContent = state.ocr_available
    ? "Local OCR runs on this computer. Images are not sent to a model service."
    : "Tesseract is not available. The reading will stay unresolved; install it using the README instructions.";
}
async function load(project, snapshot) {
  const q = new URLSearchParams();
  if (project) q.set("project", project);
  if (snapshot) q.set("snapshot", snapshot);
  state = await api(`/api/state?${q}`);
  render();
  if (state.snapshot)
    history.replaceState(
      null,
      "",
      `${location.pathname}?${new URLSearchParams({ project: state.project, snapshot: state.snapshot })}`,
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
  $("reading-preview").classList.add("hidden");
  $("capture-error").textContent = "";
}
async function applyCapture(id, replay, button) {
  button.disabled = true;
  try {
    const old = state.snapshot;
    const result = await api(replay ? "/api/replay" : "/api/observe", {
      project: state.project,
      snapshot: old,
      capture_id: id,
    });
    previousSnapshot = old;
    await load(state.project, result.snapshot);
    $("change-section").classList.remove("hidden");
    $("change-text").textContent = result.change.reason;
    notice(
      `${result.mode === "cached_replay" ? "Cached replay" : "New OCR observation"} saved. ${result.input_kind === "synthetic_test_image" ? "Synthetic test input. " : ""}The staging proposal has been reassessed.`,
    );
    $("capture-dialog").close();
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
  load(state.project, e.target.value).catch((e) => notice(e.message, true));
});
$("context-form").addEventListener("submit", (e) => e.preventDefault());
$("capture-open").addEventListener("click", () => {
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
        c.unit_id ? `${c.unit_id} at ${c.station}` : human(c.evidence_quality),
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
      ? "Save observation & reassess"
      : "Save unresolved observation";
    $("reading-preview").scrollIntoView({
      behavior: "instant",
      block: "nearest",
    });
  } catch (e) {
    $("capture-error").textContent = e.message;
  } finally {
    b.disabled = false;
    b.textContent = "Read photo";
  }
});
$("save-reading").addEventListener("click", () => {
  if (preview) applyCapture(preview.capture_id, false, $("save-reading"));
});
const initialParams = new URLSearchParams(location.search);
load(initialParams.get("project"), initialParams.get("snapshot"))
  .then(() => {
    if (location.pathname === "/capture") {
      $("capture-time").value = state.assessment.as_of_time + 1;
      $("capture-dialog").showModal();
    }
  })
  .catch((e) => notice(e.message, true));
