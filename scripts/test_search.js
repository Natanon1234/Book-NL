"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

class FakeElement {
  constructor(tagName = "div") {
    this.tagName = tagName;
    this.children = [];
    this.textContent = "";
    this.value = "";
    this.href = "";
    this.className = "";
    this.listeners = {};
    this.type = "";
  }
  addEventListener(type, callback) {
    this.listeners[type] = callback;
  }
  append(...nodes) {
    this.children.push(...nodes);
  }
  replaceChildren(...nodes) {
    this.children = [...nodes];
  }
}

async function main() {
  const form = new FakeElement("form");
  const input = new FakeElement("input");
  const status = new FakeElement("p");
  const results = new FakeElement("ol");
  const elements = {
    "search-form": form,
    "search-query": input,
    "search-status": status,
    "search-results": results,
  };
  const documents = [
    {
      url: "chapter1.html",
      title: "Renal physiology",
      headings: ["Glomerular filtration"],
      text: "The kidney filters plasma and regulates acid base balance.",
      terms: ["renal function"],
    },
    {
      url: "chapter2.html",
      title: "Cardiology",
      headings: ["Cardiac output"],
      text: "The heart pumps blood through the circulation.",
      terms: ["cardiac output"],
    },
  ];
  const historyCalls = [];
  const context = {
    document: {
      getElementById(id) {
        return elements[id] || null;
      },
      createElement(tagName) {
        return new FakeElement(tagName);
      },
    },
    fetch(url) {
      assert.equal(url, "search-index.json");
      return Promise.resolve({ ok: true, json: () => Promise.resolve(documents) });
    },
    URLSearchParams,
    setTimeout,
    clearTimeout,
    location: { search: "", pathname: "/search.html" },
    history: {
      replaceState(_state, _title, url) {
        historyCalls.push(url);
      },
    },
  };

  const searchPath = process.argv[2]
    ? path.resolve(process.argv[2])
    : path.join(__dirname, "search.js");
  vm.runInNewContext(
    fs.readFileSync(searchPath, "utf8"),
    context,
    { filename: "search.js" }
  );
  await new Promise((resolve) => setImmediate(resolve));
  assert.match(status.textContent, /Ready to search 2 sections\./);

  input.value = "renal";
  let prevented = false;
  form.listeners.submit({ preventDefault() { prevented = true; } });
  assert.equal(prevented, true, "search form should not navigate away");
  assert.equal(historyCalls.at(-1), "?q=renal");
  assert.equal(results.children.length, 1, "only the matching page should be shown");
  assert.equal(results.children[0].children[0].children[0].href, "chapter1.html");
  assert.match(status.textContent, /1 result for/);

  input.value = "kidney circulation";
  form.listeners.submit({ preventDefault() {} });
  assert.equal(results.children.length, 2, "without a full match, sections with some of the words are offered");
  assert.match(status.textContent, /No single section contains all those words/);
  assert.match(status.textContent, /match only part of your search/);

  input.value = "kidney";
  form.listeners.submit({ preventDefault() {} });
  assert.equal(results.children.length, 1, "ordinary body words must be searchable across the full content");
  assert.equal(results.children[0].children[0].children[0].href, "chapter1.html");

  input.value = "cardiac";
  form.listeners.submit({ preventDefault() {} });
  assert.equal(results.children.length, 1, "curated index terms should be searchable");

  input.value = "renl";
  form.listeners.submit({ preventDefault() {} });
  assert.equal(results.children.length, 1, "a one-letter typo should still match");
  assert.match(status.textContent, /No exact match for/);
  assert.match(status.textContent, /closest wording/);

  input.value = "no-such-topic";
  form.listeners.submit({ preventDefault() {} });
  assert.equal(results.children.length, 0);
  assert.match(status.textContent, /No close match/);
  assert.match(status.textContent, /different spelling, a shorter phrase, or a broader topic/);

  const engine = vm.runInNewContext(fs.readFileSync(searchPath, "utf8") + ";BookSearch", {});
  const index = engine.build([
    { url: "a#1", title: "Haemoglobin", headings: ["Blood"], text: "Oxygen binds haemoglobin in tumours.", terms: [] },
    { url: "a#2", title: "Edema", headings: ["Blood"], text: "Fluid leaves the vessel. ADH retains H2O.", terms: [] },
    { url: "a#3", title: "Diabetes", headings: ["Endocrine"], text: "Insulin lowers glucose. Diabets is a typing slip.", terms: [] },
    { url: "a#4", title: "Glomerular filtration", headings: ["Renal"], text: "Filtration of plasma.", terms: [] },
  ]);
  const first = (query) => engine.search(index, query).hits[0]?.d.title;
  for (const [query, title] of [
    ["hemoglobin", "Haemoglobin"], ["tumor", "Haemoglobin"], ["oedema", "Edema"], ["vasopressin", "Edema"],
    ["diabetis", "Diabetes"], ["diabtes", "Diabetes"], ["the role of insulin", "Diabetes"], ["h2o", "Edema"],
    ["GFR", "Glomerular filtration"], ["glomerular filtraton", "Glomerular filtration"], ["insul", "Diabetes"],
  ]) assert.equal(first(query), title, `search for "${query}"`);
  const found = engine.search(index, "insulin");
  assert.ok(engine.snippet("Insulin lowers glucose.", found.marks).some(([t, on]) => on && t === "Insulin"));

  console.log("Offline search browser-behavior tests passed.");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
