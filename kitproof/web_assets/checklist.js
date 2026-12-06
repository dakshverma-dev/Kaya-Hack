"use strict";
const make = (tag, text, cls) => {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
};
document.getElementById("print-button")?.addEventListener("click", () => window.print());
(async () => {
  const content = document.getElementById("checklist-content");
  try {
    const query = new URLSearchParams(location.search);
    const response = await fetch(`/api/checks?${query}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error?.message || "Unable to load the checks");
    const meta = make("p", `Project: ${data.project} · Saved plan ${data.snapshot.slice(5, 17)} · Printed ${new Date().toLocaleString()}`, "print-meta");
    if (!data.checks.length) {
      content.replaceChildren(meta, make("p", "No open checks in this saved plan.", "print-status"));
      return;
    }
    const table = make("table");
    const head = make("tr");
    ["Done", "#", "Unit / rack", "Check", "Could change the plan", "Assigned", "Floor note"].forEach((t) => head.append(make("th", t)));
    const thead = make("thead");
    thead.append(head);
    const body = make("tbody");
    data.checks.forEach((c) => {
      const row = make("tr");
      row.append(
        make("td", c.task.status === "done" ? "☑" : "☐", "tick"),
        make("td", String(c.rank)),
        make("td", [c.unit_id || "Unreadable label", c.station].filter(Boolean).join(" · ")),
        make("td", c.check),
        make("td", c.would_change_plan ? "Yes" : "No"),
        make("td", c.task.assignee || ""),
        make("td", c.task.note || ""),
      );
      body.append(row);
    });
    table.append(thead, body);
    content.replaceChildren(meta, table, make("p", data.note, "print-meta"));
  } catch (e) {
    content.textContent = e.message;
  }
})();
