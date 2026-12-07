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

/* Header: a menu on phones, and a shadow once the page has moved. */
(function () {
  "use strict";
  const nav = document.querySelector("#nav");
  const button = document.querySelector("#menu-button");
  const close = () => {
    nav.classList.remove("open");
    button.setAttribute("aria-expanded", "false");
  };
  button.addEventListener("click", () => {
    const open = nav.classList.toggle("open");
    button.setAttribute("aria-expanded", String(open));
  });
  nav.querySelectorAll("nav a").forEach((link) => link.addEventListener("click", close));
  document.addEventListener("keydown", (event) => event.key === "Escape" && close());
  const shade = () => nav.classList.toggle("scrolled", window.scrollY > 40);
  window.addEventListener("scroll", shade, { passive: true });
  shade();
})();

/* Scroll-driven motion. It stays off for people who ask for less; the page reads fine without it. */
(function () {
  "use strict";
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  document.documentElement.classList.add("motion");
  const $ = (selector) => document.querySelector(selector);
  const $$ = (selector) => Array.from(document.querySelectorAll(selector));
  const clamp = (value) => Math.max(0, Math.min(1, value));
  const set = (element, name, value) => element.style.setProperty(name, value);
  // 0 when a tall section reaches the top of the screen, 1 when it is about to leave.
  const through = (element) => {
    const rect = element.getBoundingClientRect();
    return clamp(-rect.top / Math.max(1, rect.height - window.innerHeight));
  };

  const narrow = window.matchMedia("(max-width: 700px)");
  const hero = $('[data-scroll="hero"]');
  const creed = $('[data-scroll="creed"]');
  const turns = $$(".turns p");
  const rules = $('[data-scroll="rules"]');
  const photos = $$(".rules .centre img");
  const cycles = $$("[data-cycle]");
  const paragraphs = $$("[data-words]").map((paragraph) => {
    const words = paragraph.textContent.trim().split(/\s+/);
    paragraph.textContent = "";
    const spans = words.map((word, index) => {
      const span = document.createElement("span");
      span.textContent = word;
      paragraph.append(span, index < words.length - 1 ? " " : "");
      return span;
    });
    return { paragraph, spans };
  });

  function update() {
    const height = window.innerHeight;

    // The hero only opens where there is room for columns.
    const opening = narrow.matches ? 0 : through(hero);
    set(hero, "--fade", clamp(1 - opening / 0.18));
    set(hero, "--grow", clamp((opening - 0.12) / 0.68));

    // Each line turns up into place, holds, and leaves as the next one starts. The last stays.
    const turn = through(creed) * turns.length;
    turns.forEach((line, index) => {
      const local = turn - index;
      const last = index === turns.length - 1;
      const enter = index === 0 ? 1 : clamp(local / 0.35);
      const leaving = !last && local >= 1;
      set(line, "--turn", (leaving ? -90 : (1 - enter) * 90) + "deg");
      set(line, "--o", leaving ? 0 : enter);
    });

    const rule = through(rules);
    set(rules, "--grow", clamp((rule - 0.1) / 0.7));
    photos.forEach((photo, index) => {
      if (index) set(photo, "opacity", clamp((rule - index * 0.25 + 0.05) / 0.1));
    });
    cycles.forEach((line, index) => {
      const local = rule * cycles.length - index;
      const last = index === cycles.length - 1;
      const enter = index === 0 ? 1 : clamp(local / 0.3);
      const leave = last ? 0 : clamp((local - 0.8) / 0.2);
      const shown = enter * (1 - leave);
      set(line, "--o", shown);
      set(line, "--blur", (1 - shown) * 18 + "px");
    });

    paragraphs.forEach(({ paragraph, spans }) => {
      const rect = paragraph.getBoundingClientRect();
      const read = clamp((height * 0.92 - rect.top) / (rect.height + height * 0.3));
      spans.forEach((span, index) => {
        const shown = clamp(read * (spans.length + 4) - index);
        set(span, "opacity", 0.12 + shown * 0.88);
        set(span, "filter", shown < 1 ? "blur(" + (1 - shown) * 5 + "px)" : "none");
      });
    });
  }

  let waiting = false;
  const schedule = () => {
    if (waiting) return;
    waiting = true;
    window.requestAnimationFrame(() => {
      waiting = false;
      update();
    });
  };
  window.addEventListener("scroll", schedule, { passive: true });
  window.addEventListener("resize", schedule);
  update();

  const watcher = new IntersectionObserver(
    (entries) =>
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("in");
        watcher.unobserve(entry.target);
      }),
    { rootMargin: "0px 0px -8% 0px" },
  );
  $$(".reveal").forEach((element) => watcher.observe(element));
})();
