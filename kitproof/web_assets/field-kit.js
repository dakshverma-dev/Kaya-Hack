"use strict";
const make = (tag, text, cls) => {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
};
const cartons = [
  ["KP-0101", "Cable tray kit"], ["KP-0102", "Cable tray kit"], ["KP-0103", "Cable tray kit"],
  ["KP-0104", "Cable tray kit"], ["KP-0105", "Cable tray kit"], ["KP-0106", "Cable tray kit"],
  ["KP-0107", "Breaker kit"], ["KP-0108", "Breaker kit"], ["KP-0109", "Breaker kit"],
  ["KP-0110", "Breaker kit"], ["KP-0111", "Breaker kit"], ["KP-0112", "Breaker kit"],
];
function render() {
  const withQr = document.getElementById("with-qr").checked;
  document.getElementById("carton-labels").replaceChildren(
    ...cartons.map(([id, item]) => {
      const card = make("article", null, "field-label");
      const text = make("div", null, "field-label-text");
      text.append(make("p", "Carton", "field-kind"), make("p", id, "field-id"), make("p", item, "field-item"));
      card.append(text);
      if (withQr) {
        const img = make("img", null, "field-qr");
        img.src = `/api/field-kit/qr?text=${encodeURIComponent(id)}`;
        img.alt = `QR code for ${id}`;
        card.append(img);
      }
      card.append(make("p", "KitProof field test · synthetic", "field-foot"));
      return card;
    }),
  );
  document.getElementById("rack-cards").replaceChildren(
    ...["R1", "R2", "R3", "R4"].map((rack) => {
      const card = make("article", null, "field-label rack");
      const text = make("div", null, "field-label-text");
      text.append(make("p", "Rack", "field-kind"), make("p", rack, "field-id rack-id"));
      card.append(text);
      if (withQr) {
        const img = make("img", null, "field-qr");
        img.src = `/api/field-kit/qr?text=${encodeURIComponent(rack)}`;
        img.alt = `QR code for rack ${rack}`;
        card.append(img);
      }
      card.append(make("p", "KitProof field test", "field-foot"));
      return card;
    }),
  );
}
document.getElementById("with-qr").addEventListener("change", render);
document.getElementById("print-button").addEventListener("click", () => window.print());
document.getElementById("start-test").addEventListener("click", async (e) => {
  const status = document.getElementById("kit-status");
  e.currentTarget.disabled = true;
  try {
    const response = await fetch("/api/field-test/start", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error?.message || "Could not start the field test");
    location.assign(`/?${new URLSearchParams({ project: result.project, snapshot: result.snapshot, view: "plan", field: "1" })}`);
  } catch (err) {
    status.textContent = err.message;
    e.currentTarget.disabled = false;
  }
});
render();
