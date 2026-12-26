const SECTION_ID = /^privacy-section-\d+$/;
const attachments = new WeakMap();

// Only numeric geometry and known section IDs are emitted; page content is excluded.
export function createPrivacyDiagnostics({ enabled = false, readState, write = console.info,
	wait = setTimeout, cancel = clearTimeout } = {}) {
	if (!enabled) return { begin() {}, select() {}, activity() {}, dispose() {} };
	let sequence = 0;
	let operation = null;
	let selectedId = null;
	let timer = null;
	let disposed = false;
	function record(stage) {
		if (!operation || disposed) return;
		const state = readState(operation.targetId, selectedId);
		write({ operation: operation.id, stage, targetId: operation.targetId,
			selectedId, targetTop: state.targetTop, selectedTop: state.selectedTop,
			offset: state.offset, scrollY: state.scrollY,
			remainingScroll: state.remainingScroll, targetGap: state.targetGap,
			matched: selectedId === operation.targetId });
	}
	function activity() {
		if (!operation || disposed) return;
		if (timer !== null) cancel(timer);
		timer = wait(() => {
			timer = null;
			record("settled");
			operation = null;
		}, 350);
	}
	return {
		begin(targetId) {
			if (disposed || !SECTION_ID.test(targetId)) return;
			operation = { id: `privacy-${++sequence}`, targetId };
			record("anchor");
			activity();
		},
		select(id) {
			if (disposed || !SECTION_ID.test(id)) return;
			const changed = id !== selectedId;
			selectedId = id;
			if (changed) record("selection");
			activity();
		},
		activity,
		dispose() {
			disposed = true;
			if (timer !== null) cancel(timer);
			timer = null;
			operation = null;
		},
	};
}

export function attachPrivacyDiagnostics(anchor, sections) {
	attachments.get(anchor)?.dispose();
	const enabled = new URLSearchParams(window.location.search).get("navigation_diagnostics") === "1";
	if (!enabled) return { select() {}, dispose() {} };
	const byId = new Map(sections.map(({ section }) => [section.id, section]));
	const rounded = (value) => Math.round(value * 1000) / 1000;
	const diagnostics = createPrivacyDiagnostics({ enabled,
		readState(targetId, selectedId) {
			const target = byId.get(targetId);
			const selected = byId.get(selectedId);
			const targetTop = target ? target.getBoundingClientRect().top : null;
			const offset = target ? Number.parseFloat(getComputedStyle(target).scrollMarginTop) || 0 : null;
			return {
				targetTop: target ? rounded(targetTop) : null,
				selectedTop: selected ? rounded(selected.getBoundingClientRect().top) : null,
				offset,
				scrollY: rounded(window.scrollY),
				remainingScroll: rounded(document.documentElement.scrollHeight - innerHeight - window.scrollY),
				targetGap: target ? rounded(targetTop - offset) : null,
			};
		},
		write: (entry) => console.info("[privacy-navigation] " + JSON.stringify(entry)),
	});
	const click = (event) => {
		const link = event.target.closest("a[href^='#']");
		if (link && anchor.contains(link) && byId.has(link.hash.slice(1))) {
			diagnostics.begin(link.hash.slice(1));
		}
	};
	anchor.addEventListener("click", click);
	window.addEventListener("scroll", diagnostics.activity, { passive: true });
	const attachment = {
		select: diagnostics.select,
		dispose() {
			anchor.removeEventListener("click", click);
			window.removeEventListener("scroll", diagnostics.activity);
			diagnostics.dispose();
			if (attachments.get(anchor) === attachment) attachments.delete(anchor);
		},
	};
	attachments.set(anchor, attachment);
	return attachment;
}
