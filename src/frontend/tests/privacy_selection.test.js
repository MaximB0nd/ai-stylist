import assert from "node:assert/strict";
import test from "node:test";
import { choosePrivacySection } from "../public/js/pages/privacy_selection.js";

const sections = [
	{ id: "privacy-section-1", top: -699.625, offset: 100 },
	{ id: "privacy-section-13", top: 130.609375, offset: 100 },
	{ id: "privacy-section-17", top: 376.5625, offset: 100 },
	{ id: "privacy-section-21", top: 622.515625, offset: 100 },
];
const bottom = { scrollY: 987, height: 1080, documentHeight: 2067 };

test("clamped native anchor keeps the requested section 13", () => {
	assert.equal(choosePrivacySection(sections, { ...bottom, requestedId: "privacy-section-13" }), "privacy-section-13");
});
test("clamped native anchor keeps the requested section 17", () => {
	assert.equal(choosePrivacySection(sections, { ...bottom, requestedId: "privacy-section-17" }), "privacy-section-17");
});
test("manual scrolling at the bottom selects the last section", () => {
	assert.equal(choosePrivacySection(sections, { ...bottom, requestedId: null }), "privacy-section-21");
});
test("the normal last-section anchor remains selected", () => {
	assert.equal(choosePrivacySection(sections, { ...bottom, requestedId: "privacy-section-21" }), "privacy-section-21");
});
test("outside the document boundary CSS geometry determines the current section", () => {
	assert.equal(choosePrivacySection([{ id: "a", top: -40, offset: 100 }, { id: "b", top: 100, offset: 100 }],
		{ scrollY: 200, height: 768, documentHeight: 2067, requestedId: "a" }), "b");
});
test("empty section lists have no selection", () => {
	assert.equal(choosePrivacySection([], bottom), null);
});
