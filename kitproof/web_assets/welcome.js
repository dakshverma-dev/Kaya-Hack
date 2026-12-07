/* The landing page's "Try the plan" ticket. It replays the guided demo's two-crew story with the
   sample project's real rules: Crew A needs two electrical modules (J17 and J18), Crew B needs one,
   both rails are already verified, and one carton can serve only one crew. */
(function () {
  "use strict";
  const sightings = { J17: 0, J18: 0, COVER: 0 };
  const rack = { J17: "R1", J18: "R2" };
  const $ = (selector) => document.querySelector(selector);
  const $$ = (selector) => Array.from(document.querySelectorAll(selector));

  function plan() {
    const seen = ["J17", "J18"].filter((id) => sightings[id] > 0);
    if (seen.length === 2) {
      // Both crews could be complete alone, but they share cartons. Project priority picks Crew A.
      return {
        A: { status: "ready", count: "2 / 2", picks: ["J17", "J18", "RA1"], stamp: "Complete kit" },
        B: { status: "held", count: "1 / 1", picks: [], stamp: "Waits" },
      };
    }
    if (seen.length === 1) {
      return {
        A: { status: "short", count: "1 / 2", picks: [], stamp: "Needs 1 more" },
        B: { status: "ready", count: "1 / 1", picks: [seen[0], "RB1"], stamp: "Complete kit" },
      };
    }
    return {
      A: { status: "waiting", count: "0 / 2", picks: [], stamp: "No proof yet" },
      B: { status: "waiting", count: "0 / 1", picks: [], stamp: "No proof yet" },
    };
  }

  function message(clicked) {
    const seen = ["J17", "J18"].filter((id) => sightings[id] > 0);
    if (clicked === "COVER")
      return "The label at R2 is covered, so there is no readable ID. It adds no stock. Next check: ask for a clearer photo.";
    if (sightings[clicked] > 1)
      return clicked + " seen again. It is the same carton, so it still counts once.";
    if (seen.length === 2)
      return "Crew A can now be complete, but only with J17 and J18 together. Crew B needs one of them. One carton serves one crew, so the plan follows the project's priority order and tells Crew B why it waits.";
    if (seen.length === 1)
      return seen[0] + " read at " + rack[seen[0]] + ". Crew B now has a complete kit. Crew A still needs one more electrical module.";
    return "Start with J17. A photo of its label and rack card is all it takes.";
  }

  function render(clicked) {
    const result = plan();
    ["J17", "J18", "COVER"].forEach((id) => {
      const button = $('[data-sight="' + id + '"]');
      const state = $('[data-state="' + id + '"]');
      const count = sightings[id];
      button.setAttribute("aria-pressed", count > 0 ? "true" : "false");
      state.textContent =
        id === "COVER"
          ? count ? "Counted as nothing" : "Label covered"
          : count === 0 ? "Not seen" : count === 1 ? "Seen" : "Seen " + count + "×, counted once";
    });
    ["A", "B"].forEach((crew) => {
      const card = $('[data-crew="' + crew + '"]');
      const data = result[crew];
      const stamp = $('[data-stamp="' + crew + '"]');
      const changed = card.dataset.status !== data.status;
      card.dataset.status = data.status;
      stamp.textContent = data.stamp;
      $('[data-count="' + crew + '"]').textContent = data.count;
      const picks = $('[data-picks="' + crew + '"]');
      picks.textContent = "";
      if (data.picks.length) {
        const label = document.createElement("span");
        label.textContent = "Pick: ";
        picks.append(label);
        data.picks.forEach((id) => {
          const chip = document.createElement("b");
          chip.textContent = id;
          picks.append(chip);
        });
      } else {
        picks.textContent =
          data.status === "held"
            ? "Complete on its own, but J17 is allocated to Crew A."
            : "Pick list appears when the kit is complete.";
      }
      if (changed && clicked) {
        stamp.classList.remove("pulse");
        void stamp.offsetWidth;
        stamp.classList.add("pulse");
      }
    });
    $("#verdict").textContent = message(clicked);
  }

  $$("[data-sight]").forEach((button) =>
    button.addEventListener("click", () => {
      const id = button.dataset.sight;
      sightings[id] += 1;
      render(id);
    }),
  );
  $("#reset-ticket").addEventListener("click", () => {
    Object.keys(sightings).forEach((id) => (sightings[id] = 0));
    render(null);
  });
  render(null);
})();

/* Motion shows how a reading happens. It stays off for people who ask for less. */
(function () {
  "use strict";
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  document.documentElement.classList.add("motion");
  const reader = document.querySelector("#reader");
  const play = (element) => {
    element.classList.remove("play");
    void element.offsetWidth;
    element.classList.add("play");
  };
  play(reader);
  document.querySelector("#replay").addEventListener("click", () => play(reader));
  const slip = document.querySelector("#slip");
  const watcher = new IntersectionObserver(
    (entries) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        slip.classList.add("play");
        watcher.disconnect();
      }
    },
    { threshold: 0.35 },
  );
  watcher.observe(slip);
})();
