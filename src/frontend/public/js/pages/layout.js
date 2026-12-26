import { attachPrivacyDiagnostics } from "./privacy_diagnostics.js?v=front34-2";
import { choosePrivacySection } from "./privacy_selection.js?v=front34-2";
const SIDEBAR_STORAGE_KEY = "ai-stylist-sidebar-collapsed";
let privacyAnchorObserver = null;
let privacyAnchorCleanup = null;

function setSidebarState(collapsed) {
	document.documentElement.classList.toggle("is-sidebar-collapsed", collapsed);
	document.body.classList.toggle("is-sidebar-collapsed", collapsed);
	document.querySelectorAll("[data-sidebar-toggle]").forEach((button) => {
		button.setAttribute("aria-expanded", String(!collapsed));
		button.setAttribute("aria-label", collapsed ? "Раскрыть меню" : "Свернуть меню");
	});
}

function readStoredSidebarState() {
	try {
		return localStorage.getItem(SIDEBAR_STORAGE_KEY) === "true";
	} catch {
		return false;
	}
}

function storeSidebarState(collapsed) {
	try {
		localStorage.setItem(SIDEBAR_STORAGE_KEY, String(collapsed));
	} catch {
		// Ignore storage restrictions and keep the in-page state.
	}
}

function initializePrivacyAnchor() {
	privacyAnchorCleanup?.();
	privacyAnchorCleanup = null;
	privacyAnchorObserver?.disconnect();
	privacyAnchorObserver = null;
	const anchor = document.querySelector(".privacy-anchor");
	const links = [...document.querySelectorAll(".privacy-anchor a[href^='#']")];
	if (!anchor || links.length === 0) {
		return;
	}

	const sections = links
		.map((link) => {
			const id = link.hash.slice(1);
			const section = id ? document.getElementById(id) : null;
			return section ? { link, section } : null;
		})
		.filter(Boolean);

	if (sections.length === 0) {
		return;
	}

	const diagnostics = attachPrivacyDiagnostics(anchor, sections);
	let requestedSectionId = window.location.hash.slice(1);

	function setCurrent(sectionId) {
		for (const { link, section } of sections) {
			if (section.id === sectionId) {
				link.setAttribute("aria-current", "true");
			} else {
				link.removeAttribute("aria-current");
			}
		}
		diagnostics.select(sectionId);
	}

	function updateCurrent() {
		const geometry = sections.map(({ section }) => ({ id: section.id,
			top: section.getBoundingClientRect().top,
			offset: Number.parseFloat(getComputedStyle(section).scrollMarginTop) || 0 }));
		setCurrent(choosePrivacySection(geometry, { scrollY: window.scrollY,
			height: window.innerHeight, documentHeight: document.documentElement.scrollHeight,
			requestedId: requestedSectionId }));
	}
	let frame = null;
	function scheduleUpdate() {
		if (frame !== null) return;
		frame = requestAnimationFrame(() => {
			frame = null;
			updateCurrent();
		});
	}
	privacyAnchorObserver = new IntersectionObserver(scheduleUpdate, { threshold: [0, 1] });

	for (const { section } of sections) {
		privacyAnchorObserver.observe(section);
	}

	function onAnchorClick(event) {
		if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
		const link = event.target.closest("a[href^='#']");
		if (link && anchor.contains(link)) {
			requestedSectionId = link.hash.slice(1);
			scheduleUpdate();
		}
	}
	function onHashChange() {
		requestedSectionId = window.location.hash.slice(1);
		scheduleUpdate();
	}
	function onManualScroll() {
		requestedSectionId = null;
		scheduleUpdate();
	}
	function onScrollKey(event) {
		if (event.target.closest?.("input, textarea, select, [contenteditable='true']")) return;
		if (["ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End", " "].includes(event.key)) onManualScroll();
	}
	anchor.addEventListener("click", onAnchorClick);
	window.addEventListener("hashchange", onHashChange);
	window.addEventListener("wheel", onManualScroll, { passive: true });
	window.addEventListener("touchmove", onManualScroll, { passive: true });
	window.addEventListener("keydown", onScrollKey);
	window.addEventListener("scroll", scheduleUpdate, { passive: true });
	window.addEventListener("resize", scheduleUpdate);
	privacyAnchorCleanup = () => {
		diagnostics.dispose();
		anchor.removeEventListener("click", onAnchorClick);
		window.removeEventListener("hashchange", onHashChange);
		window.removeEventListener("wheel", onManualScroll);
		window.removeEventListener("touchmove", onManualScroll);
		window.removeEventListener("keydown", onScrollKey);
		window.removeEventListener("scroll", scheduleUpdate);
		window.removeEventListener("resize", scheduleUpdate);
		if (frame !== null) cancelAnimationFrame(frame);
	};
	updateCurrent();
}

export function initializeLayout() {
	setSidebarState(readStoredSidebarState());
	document.querySelectorAll("[data-sidebar-toggle]").forEach((button) => {
		if (button.dataset.sidebarReady === "true") {
			return;
		}
		button.dataset.sidebarReady = "true";
		button.addEventListener("click", () => {
			const collapsed = !document.documentElement.classList.contains("is-sidebar-collapsed");
			setSidebarState(collapsed);
			storeSidebarState(collapsed);
		});
	});
	initializePrivacyAnchor();
}
