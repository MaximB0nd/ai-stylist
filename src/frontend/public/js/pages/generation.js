import { readSession } from "./auth.js?v=front31-1";
import { rememberPendingGeneration } from "./generation-pending.js";

const API_BASE = globalThis.AI_STYLIST_API_BASE ?? "/api/v1";

const PHOTO_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);
const MAX_PHOTO_BYTES = 10 * 1024 * 1024;

export function photoFileError(file) {
  if (!PHOTO_TYPES.has(file.type)) return "Выберите JPG, PNG или WebP.";
  if (file.size > MAX_PHOTO_BYTES) return "Размер фото не должен превышать 10 МБ.";
  if (!file.size) return "Файл пуст. Выберите другую фотографию.";
  return "";
}

export function measurementError(input, required = true) {
  const names = { age: "возраст", height: "рост" };
  if (input.validity.badInput) return "Введите число.";
  if (input.validity.valueMissing) return required ? `Укажите ${names[input.name]}.` : "";
  if (input.validity.rangeUnderflow || input.validity.rangeOverflow) {
    return `Укажите ${names[input.name]} от ${input.min} до ${input.max}.`;
  }
  if (input.validity.stepMismatch) {
    return "Введите целое число.";
  }
  return "";
}

export function photoSelectionError(files) {
  if (files.length > 1) return "Выберите одну фотографию для этой области.";
  return files.length ? photoFileError(files[0]) : "";
}

/**
 * Decide whether the page may decode a selected photo through a supplied rule.
 * @param {ArrayLike<File>} files - A snapshot of the selected files.
 * @param {(files: ArrayLike<File>) => string} validate - Selection contract.
 * @returns {{file: File | null, error: string}} A file only when accepted.
 * Does not mutate the input, retain a file, create URLs, or perform I/O.
 * @example resolvePhotoSelection([file], photoSelectionError);
 */
export function resolvePhotoSelection(files, validate = photoSelectionError) {
  const error = validate(files);
  return { file: error || !files.length ? null : files[0], error };
}

/**
 * Mount the generation form with an interchangeable photo-selection rule.
 * @param {HTMLFormElement} form - The existing page form; ownership stays with the caller.
 * @param {{photoSelectionError?: (files: ArrayLike<File>) => string}} options
 * @returns {() => void} Releases listeners and preview URLs.
 * The validator returns an empty string for an accepted selection or a user-visible error.
 * A thrown validator error propagates; accepted photos are retained for submission.
 * @example mountGeneration(form, { photoSelectionError });
 */
export function mountGeneration(form, { photoSelectionError: validatePhotoSelection = photoSelectionError } = {}) {
  const page = form.closest(".generation-page");
  const events = new AbortController();
  const status = page.querySelector(".generation-status");
  const submitButton = page.querySelector(".generation-submit");
  const launchNotice = page.querySelector(".generation-launch-notice");
  let noticeTimer;
  let noticeHideTimer;

  function hideLaunchNotice() {
    if (!launchNotice || launchNotice.hidden) return;
    clearTimeout(noticeTimer);
    launchNotice.classList.remove("is-visible");
    clearTimeout(noticeHideTimer);
    noticeHideTimer = setTimeout(() => { launchNotice.hidden = true; }, 360);
  }

  function scheduleNoticeHide() {
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(hideLaunchNotice, 4000);
  }

  function showLaunchNotice() {
    if (!launchNotice) return;
    clearTimeout(noticeHideTimer);
    launchNotice.hidden = false;
    requestAnimationFrame(() => launchNotice.classList.add("is-visible"));
    scheduleNoticeHide();
  }

  launchNotice?.addEventListener("mouseenter", () => clearTimeout(noticeTimer), { signal: events.signal });
  launchNotice?.addEventListener("mouseleave", scheduleNoticeHide, { signal: events.signal });
  launchNotice?.addEventListener("focusin", () => clearTimeout(noticeTimer), { signal: events.signal });
  launchNotice?.addEventListener("focusout", (event) => {
    if (!launchNotice.contains(event.relatedTarget)) scheduleNoticeHide();
  }, { signal: events.signal });
  const numbers = [...form.querySelectorAll('input[type="number"]')];
  const groups = [...form.querySelectorAll("[data-question]")];
  const personalGroups = [...form.querySelectorAll("[data-personal-question]")];
  const layout = page.querySelector(".generation-layout");
  const summary = layout?.querySelector(".generation-summary");
  const styleGroup = form.querySelector('[data-question="style"]');
  let alignmentFrame = 0;
  const alignmentObserver = layout && summary && styleGroup && typeof ResizeObserver !== "undefined"
    ? new ResizeObserver(() => {
      cancelAnimationFrame(alignmentFrame);
      alignmentFrame = requestAnimationFrame(alignSummary);
    })
    : null;

  function alignSummary() {
    if (!layout || !summary || !styleGroup) return;
    if (window.innerWidth <= 1100) {
      summary.style.removeProperty("--generation-summary-offset");
      return;
    }
    const offset = Math.max(0, styleGroup.getBoundingClientRect().top - layout.getBoundingClientRect().top);
    summary.style.setProperty("--generation-summary-offset", `${offset}px`);
  }

  alignSummary();
  alignmentObserver?.observe(form);
  alignmentObserver?.observe(styleGroup);
  window.addEventListener("resize", alignSummary, { signal: events.signal });
  const photos = [...form.querySelectorAll("[data-photo]")].map((element) => ({
    element,
    input: element.querySelector('input[type="file"]'),
    preview: element.querySelector(".generation-preview"),
    url: null,
    file: null,
    request: 0,
    pending: false,
  }));
  const liveUrls = new Set();
  let disposed = false;
  let submitted = false;

  function revoke(url) {
    if (liveUrls.delete(url)) URL.revokeObjectURL(url);
  }

  function error(control, key, message) {
    const text = form.querySelector(`#${key}-error`);
    text.textContent = message;
    text.hidden = !message;
    if (message) control.setAttribute("aria-invalid", "true");
    else control.removeAttribute("aria-invalid");
  }

  function validateNumber(input, required = submitted) {
    const message = measurementError(input, required);
    error(input, input.name, message);
    return !message;
  }

  function pulseInvalidSections() {
    const sections = new Set(
      [...form.querySelectorAll('[aria-invalid="true"]')]
        .map((control) => control.closest("[data-question], .generation-about"))
        .filter(Boolean),
    );
    for (const section of sections) {
      section.classList.remove("is-pulsing");
      void section.offsetWidth;
      section.classList.add("is-pulsing");
    }
  }

  function updateSummary() {
    const measurements = numbers.filter((input) => input.validity.valid).length;
    const personalChoices = personalGroups.filter((group) => group.querySelector("input:checked")).length;
    const photoCount = photos.filter((photo) => photo.url && !photo.pending).length;
    let choices = 0;
    for (const group of groups) {
      const selected = group.querySelector("input:checked");
      const value = selected?.closest("label").querySelector(".generation-choice-card > span").textContent;
      const output = page.querySelector(`[data-selection="${group.dataset.question}"]`);
      const image = page.querySelector(`[data-selection-image="${group.dataset.question}"]`);
      const clear = page.querySelector(`[data-clear-selection="${group.dataset.question}"]`);
      const item = output.closest("dl > div");
      output.textContent = value || "Не выбрано";
      item.classList.toggle("is-empty", !selected);
      image.hidden = !selected;
      clear.hidden = !selected;
      if (selected) image.src = selected.closest("label").querySelector("img").src;
      else image.removeAttribute("src");
      if (selected) choices++;
    }
    const total = measurements + personalChoices + photoCount + choices;
    const maximum = numbers.length + personalGroups.length + photos.length + groups.length;
    page.querySelector('[data-count="total"]').textContent = `${total} / ${maximum}`;
    const progress = page.querySelector("progress");
    progress.max = maximum;
    progress.value = total;
    progress.textContent = `${total} из ${maximum}`;
    status.textContent = "";
    delete status.dataset.state;
  }

  const toggleRadios = [...form.querySelectorAll(
    '.generation-choice input[type="radio"], .generation-gender-option input[type="radio"]',
  )];
  const checkedBeforeActivation = new WeakMap(
    toggleRadios.map((radio) => [radio, radio.checked]),
  );
  const syncRadioGroup = (radio) => {
    for (const candidate of toggleRadios) {
      if (candidate.name === radio.name) checkedBeforeActivation.set(candidate, candidate.checked);
    }
  };
  for (const radio of toggleRadios) {
    radio.closest("label").addEventListener("click", (event) => {
      if (event.target === radio || !radio.checked) return;
      event.preventDefault();
      radio.checked = false;
      radio.dispatchEvent(new Event("change", { bubbles: true }));
    }, { signal: events.signal });
    radio.addEventListener("keydown", (event) => {
      if (event.key !== " " || !radio.checked) return;
      event.preventDefault();
      radio.checked = false;
      radio.dispatchEvent(new Event("change", { bubbles: true }));
    }, { signal: events.signal });
    radio.addEventListener("click", (event) => {
      if (!checkedBeforeActivation.get(radio)) return;
      event.preventDefault();
      setTimeout(() => {
        if (disposed) return;
        radio.checked = false;
        radio.dispatchEvent(new Event("change", { bubbles: true }));
      }, 0);
    }, { capture: true, signal: events.signal });
  }

  for (const button of page.querySelectorAll("[data-clear-selection]")) {
    button.addEventListener("click", () => {
      const group = groups.find((candidate) => candidate.dataset.question === button.dataset.clearSelection);
      const selected = group?.querySelector("input:checked");
      if (!selected) return;
      selected.checked = false;
      selected.dispatchEvent(new Event("change", { bubbles: true }));
    }, { signal: events.signal });
  }

  function renderPhoto(photo) {
    const hasPhoto = Boolean(photo.url);
    if (hasPhoto) photo.preview.src = photo.url;
    else photo.preview.removeAttribute("src");
    photo.preview.hidden = !hasPhoto;
    photo.element.querySelector(".generation-photo-empty").hidden = hasPhoto;
    photo.element.querySelector("[data-replace-photo]").hidden = !hasPhoto;
    photo.element.querySelector("[data-remove-photo]").hidden = !hasPhoto;
    photo.element.setAttribute("aria-busy", String(photo.pending));
    photo.element.querySelector("[data-photo-status]").textContent = photo.pending
      ? "Открываем фото…" : hasPhoto ? "Фото добавлено" : "";
  }

  function photoError(photo, message) {
    const preserved = message && photo.url ? " Предыдущее фото сохранено." : "";
    error(photo.input, photo.input.name, message + preserved);
  }

  async function acceptPhotos(photo, files) {
    if (!files.length) return;
    // A newer selection, including an invalid one, supersedes an in-flight decode.
    const request = ++photo.request;
    photo.pending = false;
    photo.input.value = "";
    const selection = resolvePhotoSelection(files, validatePhotoSelection);
    const message = selection.error;
    photoError(photo, message);
    if (message) {
      renderPhoto(photo);
      updateSummary();
      return;
    }

    const url = URL.createObjectURL(selection.file);
    liveUrls.add(url);
    photo.pending = true;
    renderPhoto(photo);
    updateSummary();
    try {
      const image = new Image();
      image.src = url;
      await image.decode();
      if (disposed || request !== photo.request) return;
      revoke(photo.url);
      photo.url = url;
      photo.file = selection.file;
    } catch {
      if (!disposed && request === photo.request) {
        photoError(photo, "Не удалось открыть фото. Выберите другой файл.");
      }
    } finally {
      if (photo.url !== url) revoke(url);
      if (!disposed && request === photo.request) {
        photo.pending = false;
        renderPhoto(photo);
        updateSummary();
      }
    }
  }

  for (const photo of photos) {
    photo.input.addEventListener("change", () => acceptPhotos(photo, [...photo.input.files]), { signal: events.signal });
    photo.element.addEventListener("dragover", (event) => {
      if (!event.dataTransfer?.types.includes("Files")) return;
      event.preventDefault();
      event.dataTransfer.dropEffect = "copy";
      photo.element.classList.add("is-dragover");
    }, { signal: events.signal });
    photo.element.addEventListener("dragleave", (event) => {
      if (!photo.element.contains(event.relatedTarget)) photo.element.classList.remove("is-dragover");
    }, { signal: events.signal });
    photo.element.addEventListener("drop", (event) => {
      event.preventDefault();
      photo.element.classList.remove("is-dragover");
      acceptPhotos(photo, [...(event.dataTransfer?.files || [])]);
    }, { signal: events.signal });
    photo.element.querySelector("[data-replace-photo]").addEventListener("click", () => photo.input.click(), { signal: events.signal });
    photo.element.querySelector("[data-remove-photo]").addEventListener("click", () => {
      photo.request++;
      photo.pending = false;
      revoke(photo.url);
      photo.url = null;
      photo.file = null;
      photo.input.value = "";
      error(photo.input, photo.input.name, submitted ? "Добавьте фотографию." : "");
      renderPhoto(photo);
      updateSummary();
      photo.input.focus();
    }, { signal: events.signal });
  }

  // Prevent dropped files outside the photo areas from replacing the current page.
  for (const name of ["dragover", "drop"]) {
    page.addEventListener(name, (event) => {
      if (event.dataTransfer?.types.includes("Files")) event.preventDefault();
    }, { signal: events.signal });
  }

  form.addEventListener("input", (event) => {
    const input = event.target;
    if (numbers.includes(input) && (submitted || input.hasAttribute("aria-invalid"))) validateNumber(input);
    updateSummary();
  }, { signal: events.signal });
  form.addEventListener("change", (event) => {
    if (toggleRadios.includes(event.target)) syncRadioGroup(event.target);
    const group = event.target.closest("[data-question]");
    if (group) error(group, group.dataset.question,
      submitted && !group.querySelector("input:checked") ? "Выберите один вариант." : "");
    const personalGroup = event.target.closest("[data-personal-question]");
    if (personalGroup) error(personalGroup, personalGroup.dataset.personalQuestion,
      submitted && !personalGroup.querySelector("input:checked") ? "Выберите один вариант." : "");
    updateSummary();
  }, { signal: events.signal });
  form.addEventListener("blur", (event) => {
    if (numbers.includes(event.target)) validateNumber(event.target);
  }, { capture: true, signal: events.signal });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (submitButton.disabled) return;
    submitted = true;
    if (photos.some((photo) => photo.pending)) {
      status.textContent = "Подождите, фотографии ещё открываются.";
      status.dataset.state = "error";
      return;
    }
    const invalid = numbers.filter((input) => !validateNumber(input, true));
    for (const photo of photos) {
      error(photo.input, photo.input.name, photo.url ? "" : "Добавьте фотографию.");
      if (!photo.url) invalid.push(photo.input);
    }
    for (const group of personalGroups) {
      const selected = group.querySelector("input:checked");
      error(group, group.dataset.personalQuestion, selected ? "" : "Выберите один вариант.");
      if (!selected) invalid.push(group.querySelector("input"));
    }
    for (const group of groups) {
      const selected = group.querySelector("input:checked");
      error(group, group.dataset.question, selected ? "" : "Выберите один вариант.");
      if (!selected) invalid.push(group.querySelector("input"));
    }
    if (invalid.length) {
      status.textContent = "Заполните подсвеченные блоки.";
      status.dataset.state = "error";
      pulseInvalidSections();
      // Follow the visible form order when sections are rearranged.
      [...form.querySelectorAll("input")].find((input) => invalid.includes(input))?.focus();
      return;
    }
    const session = readSession();
    if (!session) {
      status.textContent = "Войдите в аккаунт, чтобы создать альбом.";
      status.dataset.state = "error";
      return;
    }
    const data = new FormData();
    const values = new FormData(form);
    for (const key of ["age", "height", "occasion", "style", "shoe", "mood"]) {
      const apiKey = { occasion: "situation", style: "styles", shoe: "shoes", mood: "impressions" }[key] || key;
      data.set(apiKey, values.get(key));
    }
    data.set("gender", values.get("gender") === "female" ? "f" : "m");
    data.set("face_photo", photos.find((photo) => photo.input.name === "face").file);
    data.set("body_photo", photos.find((photo) => photo.input.name === "body").file);
    submitButton.disabled = true;
    submitButton.textContent = "Отправляем…";
    status.textContent = "Отправляем фотографии и анкету…";
    delete status.dataset.state;
    try {
      const response = await fetch(`${API_BASE}/generations`, {
        method: "POST",
        headers: { Authorization: `Bearer ${session.access_token}` },
        body: data,
        signal: events.signal,
      });
      const result = await response.json().catch(() => null);
      if (!response.ok) {
        const detail = result?.detail;
        throw new Error(response.status === 401
          ? "Сессия завершилась. Войдите снова."
          : typeof detail === "string" ? detail : "Не удалось запустить генерацию. Попробуйте ещё раз.");
      }
      if (!result?.generation_id) throw new Error("Сервер не вернул номер задачи. Проверьте альбомы перед повторной отправкой.");
      rememberPendingGeneration(result.generation_id, session.user?.id);
      status.textContent = "Генерация запущена.";
      status.dataset.state = "success";
      showLaunchNotice();
    } catch (requestError) {
      if (events.signal.aborted) return;
      status.textContent = requestError.message || "Не удалось связаться с сервером. Попробуйте ещё раз.";
      status.dataset.state = "error";
    } finally {
      submitButton.disabled = false;
      submitButton.textContent = "Сгенерировать";
    }
  }, { signal: events.signal });

  photos.forEach(renderPhoto);
  form.dataset.ready = "true";
  updateSummary();
  return () => {
    disposed = true;
    events.abort();
    clearTimeout(noticeTimer);
    clearTimeout(noticeHideTimer);
    alignmentObserver?.disconnect();
    cancelAnimationFrame(alignmentFrame);
    summary?.style.removeProperty("--generation-summary-offset");
    photos.forEach((photo) => {
      photo.request++;
      photo.pending = false;
      photo.url = null;
      photo.file = null;
      photo.input.value = "";
      renderPhoto(photo);
    });
    [...liveUrls].forEach(revoke);
    delete form.dataset.ready;
  };
}

let currentForm;
let dispose;

export function initializeGeneration() {
  const form = document.querySelector("#generation-form");
  if (form === currentForm) return;
  dispose?.();
  currentForm = form;
  dispose = form ? mountGeneration(form) : undefined;
}

export function releaseGeneration() {
  dispose?.();
  dispose = undefined;
  currentForm = undefined;
}
// Temporary lab gate probe: this branch must fail the no-undef rule.
function lab03GateProbe() {
  return missingLab03GateName;
}
