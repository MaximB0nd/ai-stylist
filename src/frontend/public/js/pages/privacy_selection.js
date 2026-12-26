// Geometry uses the same CSS offset as native anchor scrolling.
export function choosePrivacySection(sections, { scrollY, height, documentHeight, requestedId }) {
	if (sections.length === 0) return null;
	const atBottom = scrollY > 0 && Math.ceil(scrollY + height) >= documentHeight - 2;
	const requested = sections.find((section) => section.id === requestedId);
	const cannotScrollFurther = atBottom || documentHeight <= height;
	if (cannotScrollFurther && requested && requested.top > requested.offset + 1 && requested.top < height) {
		return requested.id;
	}
	if (atBottom) return sections.at(-1).id;
	return sections.slice().reverse().find((section) => section.top <= section.offset + 1)?.id ?? sections[0].id;
}
