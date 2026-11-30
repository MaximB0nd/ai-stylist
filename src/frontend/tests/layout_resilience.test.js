import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const source = fs.readFileSync(
  new URL("../public/js/pages/layout.js", import.meta.url), "utf8",
).replace("export function initializeLayout", "function initializeLayout");

function fixture({ observer = true, storageDenied = false, anchor = true, section = true } = {}) {
  const attributes = {};
  const target = { id: "section-1", getBoundingClientRect: () => ({ top: 0 }) };
  const link = {
    hash: "#section-1",
    setAttribute: (key, value) => { attributes[key] = value; },
    removeAttribute: (key) => { delete attributes[key]; },
  };
  let observed = 0;
  let disconnected = 0;
  const context = {
    localStorage: {
      getItem() {
        if (storageDenied) throw new Error("storage denied");
        return null;
      },
    },
    document: {
      documentElement: { classList: { toggle() {} } },
      body: { classList: { toggle() {} } },
      querySelector: () => anchor ? {} : null,
      querySelectorAll: (selector) => selector.includes("privacy-anchor") && anchor ? [link] : [],
      getElementById: () => section ? target : null,
    },
    window: { innerHeight: 1000 },
  };
  if (observer) {
    context.IntersectionObserver = class {
      observe(value) {
        assert.equal(value, target);
        observed += 1;
      }
      disconnect() { disconnected += 1; }
    };
  }
  vm.createContext(context);
  vm.runInContext(source, context);
  return {
    context, attributes,
    initialize: () => vm.runInContext("initializeLayout()", context),
    get observed() { return observed; },
    get disconnected() { return disconnected; },
  };
}

test("privacy anchor initializes when IntersectionObserver is unavailable", () => {
  const page = fixture({ observer: false });
  assert.doesNotThrow(page.initialize);
  assert.equal(page.attributes["aria-current"], "true");
  assert.equal(page.observed, 0);
});

test("privacy anchor retains normal observation and current section", () => {
  const page = fixture();
  page.initialize();
  assert.equal(page.observed, 1);
  assert.equal(page.attributes["aria-current"], "true");
});

test("privacy anchor survives restricted localStorage", () => {
  const page = fixture({ storageDenied: true });
  assert.doesNotThrow(page.initialize);
  assert.equal(page.attributes["aria-current"], "true");
});

for (const [label, options] of [
  ["missing anchor", { anchor: false }],
  ["missing target section", { section: false }],
]) {
  test("privacy navigation tolerates " + label, () => {
    const page = fixture(options);
    assert.doesNotThrow(page.initialize);
    assert.equal(page.observed, 0);
  });
}

test("privacy fallback disconnects the existing observer on reinitialization", () => {
  const page = fixture();
  page.initialize();
  delete page.context.IntersectionObserver;
  assert.doesNotThrow(page.initialize);
  assert.equal(page.disconnected, 1);
  assert.equal(page.observed, 1);
  assert.equal(page.attributes["aria-current"], "true");
});
