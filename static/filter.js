"use strict";

const form = document.querySelector("#filters");
// Shuffle each group once, then keep that order while filtering.
for (const grid of document.querySelectorAll(".cards")) {
  const items = [...grid.children];
  for (let index = items.length - 1; index > 0; index--) {
    const other = Math.floor(Math.random() * (index + 1));
    [items[index], items[other]] = [items[other], items[index]];
  }
  grid.append(...items);
}
const cards = [...document.querySelectorAll(".card")];
const groups = document.querySelectorAll("[data-catalog-group]");
const count = document.querySelector("#count");
const empty = document.querySelector("#empty");
const query = new URLSearchParams(window.location.search);

for (const name of ["q", "category", "stage"]) {
  form.elements.namedItem(name).value = query.get(name) ?? "";
}

function filter() {
  const data = new FormData(form);
  const term = String(data.get("q")).trim().toLocaleLowerCase("zh-Hant");
  const category = data.get("category");
  const stage = data.get("stage");
  let shown = 0;

  for (const card of cards) {
    const contents = [card.textContent, card.dataset.keywords]
      .join(" ").toLocaleLowerCase("zh-Hant");
    card.hidden = !(contents.includes(term) &&
      (!category || card.dataset.category === category) &&
      (!stage || card.dataset.stage === stage));
    if (!card.hidden) shown += 1;
  }

  for (const group of groups) {
    group.hidden = !group.querySelector(".card:not([hidden])");
  }

  count.textContent = shown === cards.length ? `共 ${cards.length} 項工具` : `符合 ${shown}／共 ${cards.length} 項工具`;
  empty.hidden = shown !== 0;
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const params = new URLSearchParams();
  for (const [name, value] of new FormData(form)) {
    if (value) params.set(name, value);
  }
  const url = new URL(location.href);
  url.search = params.toString();
  url.hash = "catalog";
  history.replaceState(null, "", url);
  filter();
});

document.querySelector("#reset-filters").addEventListener("click", () => {
  form.reset();
  form.requestSubmit();
});

filter();
