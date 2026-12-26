import assert from "node:assert/strict";
import test from "node:test";
import { createPrivacyDiagnostics } from "../public/js/pages/privacy_diagnostics.js";

function setup(enabled = true) {
	const records = [];
	const pending = new Map();
	let sequence = 0;
	const diagnostics = createPrivacyDiagnostics({ enabled,
		readState: () => ({ targetTop: 100, selectedTop: 263, offset: 100, scrollY: 187,
			secret: "must-not-be-emitted" }),
		write: (entry) => records.push(entry),
		wait: (callback) => { pending.set(++sequence, callback); return sequence; },
		cancel: (id) => pending.delete(id),
	});
	return { diagnostics, records, pending, flush() {
		const callbacks = [...pending.values()]; pending.clear();
		for (const callback of callbacks) callback();
	} };
}

test("disabled diagnostics emits nothing and starts no timers", () => {
	const s = setup(false);
	s.diagnostics.begin("privacy-section-1"); s.diagnostics.select("privacy-section-4");
	s.diagnostics.activity(); s.flush();
	assert.deepEqual(s.records, []); assert.equal(s.pending.size, 0);
});
test("settled selection distinguishes the historical mismatch", () => {
	const s = setup();
	s.diagnostics.begin("privacy-section-1"); s.diagnostics.select("privacy-section-4"); s.flush();
	assert.equal(s.records.at(-1).stage, "settled");
	assert.equal(s.records.at(-1).matched, false);
	assert.equal(s.records.at(-1).selectedId, "privacy-section-4");
});
test("a transient mismatch is superseded by a correct settled selection", () => {
	const s = setup();
	s.diagnostics.begin("privacy-section-1"); s.diagnostics.select("privacy-section-4");
	s.diagnostics.select("privacy-section-1");
	assert.equal(s.pending.size, 1); s.flush();
	assert.equal(s.records.at(-1).matched, true);
});
test("new anchor operation gets a new correlation ID", () => {
	const s = setup();
	s.diagnostics.begin("privacy-section-1"); s.diagnostics.select("privacy-section-1"); s.flush();
	s.diagnostics.begin("privacy-section-9"); s.diagnostics.select("privacy-section-9"); s.flush();
	assert.deepEqual(s.records.filter((r) => r.stage === "settled").map((r) => r.operation),
		["privacy-1", "privacy-2"]);
});
test("diagnostics allowlists output fields and rejects arbitrary section IDs", () => {
	const s = setup();
	s.diagnostics.begin("private@example.com"); s.flush(); assert.equal(s.records.length, 0);
	s.diagnostics.begin("privacy-section-1"); s.diagnostics.select("privacy-section-1"); s.flush();
	assert.equal(JSON.stringify(s.records).includes("must-not-be-emitted"), false);
	assert.deepEqual(Object.keys(s.records.at(-1)).sort(),
		["operation", "stage", "targetId", "selectedId", "targetTop", "selectedTop", "offset", "scrollY", "remainingScroll", "targetGap", "matched"].sort());
});
test("dispose cancels delayed output and ignores subsequent events", () => {
	const s = setup();
	s.diagnostics.begin("privacy-section-1"); s.diagnostics.dispose();
	const count = s.records.length;
	s.flush(); s.diagnostics.select("privacy-section-1"); s.diagnostics.begin("privacy-section-9");
	assert.equal(s.pending.size, 0); assert.equal(s.records.length, count);
});
