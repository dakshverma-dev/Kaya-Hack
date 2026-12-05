"use strict";
document
  .getElementById("print-button")
  ?.addEventListener("click", () => window.print());
const make = (tag, text, cls) => {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
};
async function sheet() {
  const content = document.getElementById("print-content");
  if (!content) return;
  try {
    const response = await fetch(
        `/api/state?${new URLSearchParams(location.search)}`,
      ),
      state = await response.json();
    if (!response.ok || state.error)
      throw new Error(state.error?.message || "Unable to load the snapshot");
    const a = state.assessment;
    if (!a)
      throw new Error("Import a project before printing a staging sheet.");
    content.replaceChildren(
      make(
        "p",
        `Project: ${state.project} · Project tick: ${a.as_of_time}`,
        "print-meta",
      ),
      make("p", `Snapshot: ${state.snapshot}`, "print-meta mono"),
      make("p", `BOM revisions: ${JSON.stringify(a.revisions)}`, "print-meta"),
      make("p", a.evidence_label, "print-meta"),
      make(
        "div",
        a.proposal.promised_halls.length
          ? `Complete kits proposed for crew ${a.proposal.promised_halls.join(" + ")}`
          : a.tied_plans.length
            ? "Human choice required: equally ranked plans"
            : "No complete kit can be promised",
        "print-status",
      ),
    );
    for (const [id, h] of Object.entries(a.halls)) {
      const section = make("section", undefined, "print-section");
      section.append(
        make(
          "h2",
          `Crew ${id} · ${h.status === "ready" ? "Complete kit" : h.status === "review" ? "Human choice" : "Not promised"}`,
        ),
      );
      const req =
        typeof h.required === "object"
          ? Object.entries(h.required)
              .map(([item, n]) => `${n} × ${item}`)
              .join(" + ")
          : h.required;
      section.append(make("p", `Complete material list: ${req}`, "print-meta"));
      if (h.picks.length) {
        const table = make("table"),
          head = make("tr");
        for (const label of [
          "Physical unit",
          "Item",
          "Quantity",
          "Current rack",
          "Evidence",
        ])
          head.append(make("th", label));
        const thead = make("thead");
        thead.append(head);
        table.append(thead);
        const body = make("tbody");
        for (const p of h.picks) {
          const row = make("tr");
          for (const value of [
            p.unit_id,
            p.item_id,
            p.quantity,
            p.station,
            p.evidence
              .map((r) =>
                r.startsWith("observation:")
                  ? `Photo ${r.slice(12, 24)}`
                  : `Record ${r.slice(-16)}`,
              )
              .join("; "),
          ])
            row.append(make("td", value));
          body.append(row);
        }
        table.append(body);
        section.append(table);
      } else
        section.append(
          make(
            "p",
            `Gap in this simultaneous plan: ${
              typeof h.gap === "object"
                ? Object.entries(h.gap)
                    .map(([item, n]) => `${n} × ${item}`)
                    .join(", ")
                : h.gap
            }.`,
          ),
        );
      content.append(section);
    }
    if (a.next_useful_check) {
      const check = a.next_useful_check,
        s = make("section", undefined, "print-section");
      s.append(
        make("h2", "Next useful check"),
        make(
          "p",
          `${check.unit_id || "Unknown label"} · ${check.station || "Current rack to confirm"}: ${check.check}`,
        ),
      );
      content.append(s);
    }
    if (a.review_requests.length) {
      const s = make("section", undefined, "print-section");
      s.append(make("h2", "Unresolved checks"));
      for (const r of a.review_requests)
        s.append(
          make(
            "p",
            `${r.unit_id || "Unknown label"} · ${r.station || "Rack unverified"}: ${r.check}`,
            "print-meta",
          ),
        );
      content.append(s);
    }
    if (a.tied_plans.length)
      content.append(
        make(
          "p",
          `Alternative tied plans: ${a.tied_plans.map((p) => p.join(" + ")).join(" or ")}. They are not simultaneous promises.`,
        ),
      );
    content.append(
      make(
        "p",
        "Use this saved snapshot for review. Reassess after new evidence, a transfer or a reservation change. The same unit may appear in only one simultaneous allocation.",
        "footnote",
      ),
    );
    document.title = `KitProof · ${state.project} · ${state.snapshot.slice(5, 13)}`;
  } catch (error) {
    content.replaceChildren(make("p", error.message, "error"));
  }
}
sheet();
