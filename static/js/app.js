// Progressive enhancement only: every rule is enforced again on the server.
document.querySelectorAll("form[data-confirm]").forEach((form) =>
  form.addEventListener("submit", (e) => { if (!confirm(form.dataset.confirm)) e.preventDefault(); }));

const list = document.getElementById("passengers");
if (list) {
  const total = document.getElementById("id_p-TOTAL_FORMS");
  const template = document.getElementById("passenger-template");
  let active = null;
  const selects = () => [...list.querySelectorAll('select[name$="seat_number"]')];
  const activate = (box) => {
    active = box;
    [...list.children].forEach((b) => b.classList.toggle("active", b === box));
  };
  const paint = () => {
    const chosen = new Set(selects().map((s) => s.value));
    document.querySelectorAll(".fuselage button[data-seat]").forEach((b) => b.classList.toggle("selected", chosen.has(b.dataset.seat)));
    // Preview only: the server recalculates every price.
    let sum = 0;
    const items = selects().filter((sel) => sel.value).map((sel) => {
      const [seat, cls, price] = sel.selectedOptions[0].text.split(" - ");
      sum += Number(price);
      const li = document.createElement("li");
      li.textContent = `صندلی ${seat} (${cls}): ${price} دلار`;
      return li;
    });
    document.getElementById("summary-list").replaceChildren(...items);
    document.getElementById("summary-total").textContent = sum.toFixed(2);
  };
  // Django needs contiguous form indexes after a removal.
  const reindex = () => {
    [...list.children].forEach((box, i) => {
      box.querySelectorAll("[name],[id],[for]").forEach((el) => ["name", "id", "for"].forEach((attr) => {
        const value = el.getAttribute(attr);
        if (value) el.setAttribute(attr, value.replace(/p-(\d+|__prefix__)-/, `p-${i}-`));
      }));
      box.querySelector(".remove-passenger").hidden = list.children.length === 1;
    });
    total.value = list.children.length;
  };
  document.getElementById("add-passenger").addEventListener("click", () => {
    if (list.children.length >= 9) return;
    list.append(template.content.cloneNode(true));
    reindex();
    activate(list.lastElementChild);
  });
  list.addEventListener("click", (e) => {
    const box = e.target.closest(".passenger");
    if (e.target.classList.contains("remove-passenger")) {
      box.remove(); reindex(); activate(list.firstElementChild); paint();
    } else if (box) activate(box);
  });
  list.addEventListener("focusin", (e) => activate(e.target.closest(".passenger")));
  list.addEventListener("change", paint);
  document.querySelector(".fuselage").addEventListener("click", (e) => {
    const seat = e.target.dataset.seat;
    if (!seat || !active) return;
    if (selects().some((s) => s.value === seat && !active.contains(s))) return;
    active.querySelector('select[name$="seat_number"]').value = seat;
    paint();
    const next = [...list.children].find((b) => !b.querySelector('select[name$="seat_number"]').value);
    if (next) activate(next);
  });
  reindex(); activate(list.firstElementChild); paint();
}

const minutes = (el) => (new Date(el.dataset.arr) - new Date(el.dataset.dep)) / 60000;
document.querySelectorAll(".duration").forEach((el) => {
  const m = minutes(el);
  if (m > 0) el.textContent = `${Math.floor(m / 60)} ساعت${m % 60 ? ` و ${m % 60} دقیقه` : ""}`;
});
document.querySelectorAll(".free-seats").forEach((el) => {
  const free = Number(el.dataset.capacity) - Number(el.dataset.taken);
  if (el.dataset.capacity && free >= 0) el.textContent = `${free} صندلی آزاد`;
});
document.querySelector("[data-print]")?.addEventListener("click", () => window.print());
document.getElementById("swap")?.addEventListener("click", () => {
  const a = document.getElementById("id_origin"), b = document.getElementById("id_destination");
  [a.value, b.value] = [b.value, a.value];
});

const filters = document.getElementById("filters");
if (filters) {
  const results = document.getElementById("results");
  const cards = [...results.querySelectorAll(".flight-card")];
  const sort = document.getElementById("sort"), period = document.getElementById("period");
  const range = document.getElementById("max-price"), airlines = document.getElementById("airlines");
  const prices = cards.map((c) => Number(c.dataset.price));
  range.min = Math.floor(Math.min(...prices));
  range.max = Math.ceil(Math.max(...prices));
  range.value = range.max; // after max, otherwise the browser clamps it to 100
  new Set(cards.map((c) => c.dataset.airline)).forEach((name) => {
    const label = document.createElement("label"), box = document.createElement("input");
    label.className = "form-check d-block";
    box.type = "checkbox"; box.className = "form-check-input"; box.checked = true; box.value = name;
    label.append(box, ` ${name}`);
    airlines.append(label);
  });
  const key = {
    time: (c) => Date.parse(c.dataset.dep),
    price: (c) => Number(c.dataset.price),
    duration: minutes,
  };
  const apply = () => {
    const names = new Set([...airlines.querySelectorAll("input:checked")].map((i) => i.value));
    const [from, to] = (period.value || "0-24").split("-").map(Number);
    document.getElementById("max-price-label").textContent = range.value;
    cards.sort((a, b) => key[sort.value](a) - key[sort.value](b)).forEach((card) => {
      const hour = Number(card.dataset.dep.slice(11, 13));
      card.hidden = !(names.has(card.dataset.airline) && Number(card.dataset.price) <= Number(range.value) && hour >= from && hour < to);
      results.append(card);
    });
    document.getElementById("no-match").hidden = cards.some((c) => !c.hidden);
  };
  filters.addEventListener("input", apply);
  apply();
}
