import { attachPrivacyDiagnostics } from "./privacy_diagnostics.js?v=front34-1";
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
		// Use the same offset as native anchor scrolling, including the final section.
		const atBottom = window.scrollY > 0 &&
			Math.ceil(window.scrollY + window.innerHeight) >= document.documentElement.scrollHeight - 2;
		const current = atBottom ? sections.at(-1) : sections.slice().reverse().find(({ section }) => {
			const offset = Number.parseFloat(getComputedStyle(section).scrollMarginTop) || 0;
			return section.getBoundingClientRect().top <= offset + 1;
		});
		setCurrent((current ?? sections[0]).section.id);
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

	window.addEventListener("scroll", scheduleUpdate, { passive: true });
	window.addEventListener("resize", scheduleUpdate);
	privacyAnchorCleanup = () => {
		diagnostics.dispose();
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
