const ranges = {
  "1-30": [1, 30],
  "91-150": [91, 150],
};
const groups = {
  "1-30": "Pedagogy",
  "91-150": "Fine Arts",
};
const storageKey = "htet-practice-state-v1";
const defaultPreferences = {
  language: "hindi",
  theme: "light",
  level: "all",
  year: "all",
  paperId: null,
  range: "1-30",
  mode: "year",
  showAnswers: false,
  revisionPath: null,
  studyMaterialPath: null,
  revisionScrollY: 0,
  progress: {},
};
const letters = ["A", "B", "C", "D", "E", "F"];

const elements = {
  status: document.querySelector("#status"),
  practiceSettings: document.querySelector("#practice-settings"),
  progressPanel: document.querySelector(".progress-panel"),
  revisionSidebar: document.querySelector(".revision-sidebar"),
  topbarDisclosure: document.querySelector("#topbar-disclosure"),
  mobileControlDrawer: document.querySelector("#mobile-control-drawer"),
  mobileControlSummary: document.querySelector("#mobile-control-drawer > summary"),
  mobileControlContent: document.querySelector("#mobile-control-content"),
  yearLevelField: document.querySelector("#year-level-field"),
  yearFilterField: document.querySelector("#year-filter-field"),
  yearPaperField: document.querySelector("#year-paper-field"),
  rangeField: document.querySelector("#range-field"),
  practice: document.querySelector("#practice"),
  revision: document.querySelector("#revision-section"),
  studyMaterial: document.querySelector("#study-material-section"),
  studyMaterialMenu: document.querySelector("#study-material-menu"),
  studyMaterialMenuLabel: document.querySelector("#study-material-menu-label"),
  studyMaterialLibrary: document.querySelector("#study-material-library"),
  pdfReader: document.querySelector("#pdf-reader"),
  pdfDownload: document.querySelector("#pdf-download"),
  pdfPageContainer: document.querySelector("#pdf-page-container"),
  pdfCanvas: document.querySelector("#pdf-page-canvas"),
  pdfCanvasSecondary: document.querySelector("#pdf-page-canvas-secondary"),
  pdfToolbar: document.querySelector(".pdf-toolbar"),
  pdfPageNumber: document.querySelector("#pdf-page-number"),
  pdfPageCount: document.querySelector("#pdf-page-count"),
  pdfReaderStatus: document.querySelector("#pdf-reader-status"),
  pdfPreviousPage: document.querySelector("#pdf-previous-page"),
  pdfNextPage: document.querySelector("#pdf-next-page"),
  pdfZoomOut: document.querySelector("#pdf-zoom-out"),
  pdfFitPage: document.querySelector("#pdf-fit-page"),
  pdfBookMode: document.querySelector("#pdf-book-mode"),
  pdfZoomIn: document.querySelector("#pdf-zoom-in"),
  pdfFullscreen: document.querySelector("#pdf-fullscreen"),
  pdfPageScroll: document.querySelector("#pdf-page-scroll"),
  pdfReaderScroll: document.querySelector("#pdf-reader-scroll"),
  revisionNav: document.querySelector("#revision-nav"),
  revisionContent: document.querySelector("#revision-content"),
  modeButtons: [...document.querySelectorAll("[data-view]")],
  paper: document.querySelector("#paper-select"),
  level: document.querySelector("#level-select"),
  year: document.querySelector("#year-select"),
  range: document.querySelector("#range-select"),
  language: document.querySelector("#language-select"),
  theme: document.querySelector("#theme-select"),
  showAnswers: document.querySelector("#show-answers-toggle"),
  resetProgress: document.querySelector("#reset-progress-button"),
  storageStatus: document.querySelector("#storage-status"),
  score: document.querySelector("#score"),
  progressTitle: document.querySelector("#progress-title"),
  progressCopy: document.querySelector("#progress-copy"),
  progressBar: document.querySelector("#progress-bar"),
  navTitle: document.querySelector("#nav-title"),
  nav: document.querySelector("#question-nav"),
  shuffle: document.querySelector("#shuffle-button"),
  questionLabel: document.querySelector("#question-label"),
  question: document.querySelector("#question-text"),
  selectionHint: document.querySelector("#selection-hint"),
  passage: document.querySelector("#passage"),
  options: document.querySelector("#options"),
  feedback: document.querySelector("#feedback"),
  stickyNavigation: document.querySelector("#sticky-navigation"),
  stickyPrevious: document.querySelector("#sticky-previous-button"),
  stickyCheck: document.querySelector("#sticky-check-button"),
  stickyNext: document.querySelector("#sticky-next-button"),
};

let papers = [];
let papersById = new Map();
let paperCache = new Map();
let mode = "year";
let currentPaper;
let currentQuestionData;
let questions = [];
let answers = new Map();
let currentIndex = 0;
let preferences = { ...defaultPreferences, progress: {} };
let activeRange = "1-30";
let paperRequest = 0;
let questionRequest = 0;
let revisionRequest = 0;
let revisionLoaded = false;
let revisionDocs = [];
let revisionDocsByPath = new Map();
let revisionTextCache = new Map();
let visibleRevisionDocs = [];
let activeRevisionPath = null;
let studyMaterials = [];
let studyMaterialByPath = new Map();
let activeStudyMaterialPath = null;
let pdfDocument = null;
let pdfLoadingTask = null;
let pdfRenderTask = null;
let pdfPage = 1;
let pdfZoom = 1;
let pdfFitToView = true;
let pdfBookMode = false;
let pdfScrollMode = "page";
let pdfPageScrollY = 0;
let pdfRenderRequest = 0;
let revisionScrollTimer;
const mobileViewport = window.matchMedia("(max-width: 767.98px)");
const compactStudyMaterialViewport = window.matchMedia("(max-width: 1199.98px)");
const pdfBookModeViewport = window.matchMedia("(min-width: 768px), (orientation: landscape) and (min-width: 600px)");
const controlOrigins = [
  elements.practiceSettings,
  elements.progressPanel,
  elements.revisionSidebar,
].map((element) => ({
  element,
  parent: element.parentNode,
  nextSibling: element.nextSibling,
}));

function updateMobileControlAvailability() {
  const disabled = mode === "study-material";
  elements.mobileControlSummary.setAttribute("aria-disabled", String(disabled));
  elements.mobileControlSummary.tabIndex = disabled ? -1 : 0;
  if (disabled) elements.mobileControlDrawer.open = false;
}

function updateResponsiveLayout() {
  const isMobile = mobileViewport.matches;
  const isCompactStudyMaterial = compactStudyMaterialViewport.matches;
  elements.topbarDisclosure.open = !isMobile;
  elements.studyMaterialMenu.open = !isMobile || isCompactStudyMaterial;
  if (!isCompactStudyMaterial) elements.pdfReader.hidden = false;
  if (isCompactStudyMaterial) elements.pdfReader.hidden = true;

  for (const { element, parent, nextSibling } of controlOrigins) {
    if (isMobile) {
      elements.mobileControlContent.append(element);
    } else if (element.parentNode !== parent) {
      parent.insertBefore(element, nextSibling?.parentNode === parent ? nextSibling : null);
    }
  }

  elements.progressPanel.hidden = mode === "revision" || mode === "study-material";
  elements.revisionSidebar.hidden = mode !== "revision";
  updateMobileControlAvailability();
  updateStickyNavigation();
}

mobileViewport.addEventListener("change", updateResponsiveLayout);
compactStudyMaterialViewport.addEventListener("change", () => {
  updateResponsiveLayout();
  if (studyMaterials.length) {
    renderStudyMaterialLibrary();
    if (!compactStudyMaterialViewport.matches && activeStudyMaterialPath) {
      showStudyMaterial(activeStudyMaterialPath).catch((error) => {
        elements.pdfReaderStatus.textContent = `Unable to open this PDF: ${error.message}`;
      });
    }
  }
});
updateResponsiveLayout();

elements.topbarDisclosure.addEventListener("toggle", () => {
  if (elements.topbarDisclosure.open) elements.mobileControlDrawer.open = false;
});
elements.mobileControlSummary.addEventListener("click", (event) => {
  if (mode === "study-material") event.preventDefault();
});
elements.mobileControlDrawer.addEventListener("toggle", () => {
  if (elements.mobileControlDrawer.open) elements.topbarDisclosure.open = false;
});
document.addEventListener("change", (event) => {
  if (!mobileViewport.matches) return;
  const disclosure = event.target.closest("details");
  if (disclosure) disclosure.open = false;
});
document.addEventListener("click", (event) => {
  if (!mobileViewport.matches) return;
  const disclosure = event.target.closest("#topbar-disclosure, #mobile-control-drawer");
  if (!disclosure) {
    elements.topbarDisclosure.open = false;
    elements.mobileControlDrawer.open = false;
    return;
  }
  if (!event.target.closest("button")) return;
  const disclosureContainer = event.target.closest("details");
  if (disclosureContainer) disclosureContainer.open = false;
});

function setStorageWarning(message) {
  elements.storageStatus.textContent = message;
  elements.storageStatus.hidden = false;
}

function clearStorageWarning() {
  elements.storageStatus.textContent = "";
  elements.storageStatus.hidden = true;
}

function readPreferences() {
  try {
    const stored = JSON.parse(window.localStorage.getItem(storageKey) || "null");
    if (stored === null) return { ...defaultPreferences, progress: {} };
    if (typeof stored !== "object" || Array.isArray(stored)) {
      throw new Error("Saved state is not an object");
    }

    return {
      language: stored.language === "english" ? "english" : "hindi",
      theme: stored.theme === "dark" ? "dark" : "light",
      level: ["all", "2", "3"].includes(stored.level) ? stored.level : "all",
      year: typeof stored.year === "string" ? stored.year : "all",
      paperId: typeof stored.paperId === "string" ? stored.paperId : null,
      range: Object.hasOwn(ranges, stored.range) ? stored.range : "1-30",
      mode: ["year", "mixed", "revision", "study-material"].includes(stored.mode) ? stored.mode : "year",
      showAnswers: stored.showAnswers === true,
      revisionPath: typeof stored.revisionPath === "string" ? stored.revisionPath : null,
      studyMaterialPath: typeof stored.studyMaterialPath === "string" ? stored.studyMaterialPath : null,
      revisionScrollY: Number.isFinite(stored.revisionScrollY) && stored.revisionScrollY >= 0
        ? stored.revisionScrollY
        : 0,
      progress: stored.progress && typeof stored.progress === "object" && !Array.isArray(stored.progress)
        ? stored.progress
        : {},
    };
  } catch {
    setStorageWarning("Saved settings could not be read. Using the defaults for this visit.");
    return { ...defaultPreferences, progress: {} };
  }
}

function persistPreferences() {
  preferences.language = elements.language.value;
  preferences.theme = elements.theme.value;
  preferences.level = elements.level.value;
  preferences.year = elements.year.value;
  preferences.range = activeRange;
  preferences.mode = mode;
  preferences.showAnswers = elements.showAnswers.checked;
  if (mode === "year" && currentPaper) preferences.paperId = currentPaper.id;
  try {
    window.localStorage.setItem(storageKey, JSON.stringify(preferences));
    clearStorageWarning();
  } catch {
    setStorageWarning("Settings and progress could not be saved in this browser.");
  }
}

function saveRevisionPosition() {
  window.clearTimeout(revisionScrollTimer);
  if (mode === "revision") {
    preferences.revisionScrollY = window.scrollY;
    persistPreferences();
  }
}

window.addEventListener("scroll", () => {
  updateStickyNavigation();
  if (mode !== "revision") return;
  window.clearTimeout(revisionScrollTimer);
  revisionScrollTimer = window.setTimeout(saveRevisionPosition, 150);
}, { passive: true });
window.addEventListener("resize", updateStickyNavigation);
window.addEventListener("pagehide", saveRevisionPosition);

function updateStickyNavigation() {
  const isRevision = mode === "revision";
  const isStudyMaterial = mode === "study-material";
  const target = isRevision ? elements.revisionContent : document.querySelector(".question-card");
  elements.stickyNavigation.classList.toggle("is-revision", isRevision);
  elements.stickyNavigation.classList.toggle("is-practice", !isRevision && !isStudyMaterial);
  elements.stickyCheck.hidden = isRevision;

  if (isStudyMaterial || !target || (isRevision ? elements.revision.hidden : elements.practice.hidden)) {
    elements.stickyNavigation.hidden = true;
    return;
  }

  const start = target.getBoundingClientRect().top + window.scrollY;
  const end = start + target.offsetHeight - window.innerHeight;
  const atPageBottom = isRevision && window.scrollY > 0 &&
    window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 2;

  if (isRevision) {
    const index = visibleRevisionDocs.findIndex((entry) => entry.path === activeRevisionPath);
    const previous = visibleRevisionDocs[index - 1];
    const next = visibleRevisionDocs[index + 1];
    elements.stickyPrevious.disabled = !previous;
    elements.stickyPrevious.textContent = elements.language.value === "hindi" ? "← पिछला" : "← Previous";
    elements.stickyPrevious.title = previous?.title || "";
    elements.stickyNext.disabled = !next;
    elements.stickyNext.textContent = elements.language.value === "hindi" ? "अगला →" : "Next →";
    elements.stickyNext.title = next?.title || "";
  } else {
    const question = selectedQuestion();
    const state = question && answerFor(question);
    elements.stickyPrevious.disabled = currentIndex === 0;
    elements.stickyNext.disabled = currentIndex === questions.length - 1;
    elements.stickyCheck.disabled =
      elements.showAnswers.checked || !state || !state.selected.length || state.checked;
    elements.stickyPrevious.textContent = "← Previous";
    elements.stickyPrevious.title = "";
    elements.stickyNext.textContent = "Next →";
    elements.stickyNext.title = "";
  }
  elements.stickyNavigation.setAttribute(
    "aria-label",
    isRevision
      ? elements.language.value === "hindi" ? "रिवीजन पृष्ठ नेविगेशन" : "Revision page navigation"
      : elements.language.value === "hindi" ? "प्रश्न नेविगेशन" : "Question navigation",
  );
  elements.stickyNavigation.hidden = atPageBottom;
  if (elements.stickyNavigation.hidden) return;

  const midpoint = start + Math.max(0, end - start) / 2;
  elements.stickyNavigation.classList.toggle(
    "is-at-top",
    !isRevision && end > start && window.scrollY >= midpoint,
  );
}

function progressKey(range = activeRange, targetMode = mode) {
  return targetMode === "mixed"
    ? `mixed:all:${range}`
    : `${currentPaper.id}:${range}`;
}

function answerStateKey(number) {
  return mode === "mixed" ? `${currentPaper.id}:${number}` : String(number);
}

function saveCurrentProgress() {
  if (mode === "year" && !currentPaper) return;
  if (mode !== "year" && mode !== "mixed") return;
  const record = {
    currentIndex,
    answers: Object.fromEntries(answers),
  };
  if (mode === "year") record.currentQuestion = currentQuestionData?.number ?? null;
  if (mode === "mixed") {
    record.deck = questions.map(({ paperId, number }) => ({ paperId, number }));
  }
  preferences.progress[progressKey()] = record;
  persistPreferences();
}

async function resetProgress() {
  if (!window.confirm("Reset saved progress for all papers and practice modes? This cannot be undone.")) return;
  preferences.progress = {};
  answers = new Map();
  currentIndex = 0;

  if (mode === "year") {
    currentQuestionData = questions[0];
    renderQuestion();
    refreshScore();
    persistPreferences();
  } else if (mode === "mixed") {
    if (!await startMixed(false, true)) return;
  } else {
    persistPreferences();
  }

  elements.status.className = "alert alert-success";
  elements.status.textContent = "All saved practice progress has been reset.";
  elements.status.hidden = false;
}

function selectedQuestion() {
  return currentQuestionData;
}

function answerFor(question) {
  return answers.get(answerStateKey(question.number));
}

function isCorrect(answer, selected) {
  if (answer?.option == null) return null;
  const expected = (Array.isArray(answer.option) ? answer.option : [answer.option])
    .map(Number)
    .sort((a, b) => a - b);
  const actual = [...selected].sort((a, b) => a - b);
  return expected.length === actual.length && expected.every((option, index) => option === actual[index]);
}

function loadPaper(paperInfo) {
  if (!paperCache.has(paperInfo.id)) {
    const request = Promise.all([
      loadJson(paperInfo.questionPaper),
      loadJson(paperInfo.answerKey),
    ]).then(([paper, key]) => ({
      ...paperInfo,
      paper,
      key,
      answerMap: new Map((key.answers || []).map((entry) => [Number(entry.number), entry])),
    }));
    paperCache.set(paperInfo.id, request);
    request.catch(() => paperCache.delete(paperInfo.id));
  }
  return paperCache.get(paperInfo.id);
}

function levelFromPaperId(id) {
  return id.match(/^\d{4}-(\d+)-/)?.[1] || null;
}

function yearFromPaperId(id) {
  return id.match(/^(\d{4})-/)?.[1] || null;
}

function renderYearOptions() {
  const years = [...new Set(papers
    .filter((paper) => elements.level.value === "all" ||
      levelFromPaperId(paper.id) === elements.level.value)
    .map((paper) => yearFromPaperId(paper.id))
    .filter(Boolean))]
    .sort((a, b) => Number(b) - Number(a));
  const selectedYear = years.includes(elements.year.value)
    ? elements.year.value
    : years.includes(preferences.year) ? preferences.year : "all";
  elements.year.replaceChildren(
    new Option("All years", "all"),
    ...years.map((year) => new Option(year, year)),
  );
  elements.year.value = selectedYear;
  return years.length > 0;
}

function renderPaperOptions() {
  const selectedPaperId = papers.some((paper) => paper.id === elements.paper.value)
    ? elements.paper.value
    : preferences.paperId;
  const availablePapers = papers.filter((paper) =>
    (elements.level.value === "all" || levelFromPaperId(paper.id) === elements.level.value) &&
    (elements.year.value === "all" || yearFromPaperId(paper.id) === elements.year.value)
  );
  elements.paper.replaceChildren(...availablePapers.map((entry) => {
    const option = document.createElement("option");
    option.value = entry.id;
    const [, year, level, set] = entry.id.match(/^(\d{4})-(\d+)-(.+)$/) || [];
    option.textContent = year ? `${year} · Level ${level} · Set ${set}` : entry.id;
    return option;
  }));
  elements.paper.disabled = !availablePapers.length;
  elements.yearPaperField.hidden = mode !== "year" || availablePapers.length <= 1;
  const nextPaper = availablePapers.some((paper) => paper.id === selectedPaperId)
    ? selectedPaperId
    : availablePapers[0]?.id;
  if (nextPaper) elements.paper.value = nextPaper;
  return nextPaper;
}

function restoreYearProgress() {
  const saved = preferences.progress[progressKey()];
  answers = new Map();
  currentIndex = 0;
  if (!saved) return;
  if (typeof saved !== "object" || Array.isArray(saved) ||
      !saved.answers || typeof saved.answers !== "object" || Array.isArray(saved.answers)) {
    setStorageWarning("Some saved practice progress is invalid and was skipped.");
    return;
  }

  const questionMap = new Map(questions.map((question) => [question.number, question]));
  let invalidEntry = false;
  for (const [numberText, entry] of Object.entries(saved.answers)) {
    const number = Number(numberText);
    const question = questionMap.get(number);
    const optionCount = question
      ? Math.max(...["english", "hindi"].map((language) => question[language]?.options?.length || 0))
      : 0;
    if (!question || !isValidAnswerState(entry, optionCount)) {
      invalidEntry = true;
      continue;
    }
    answers.set(String(number), {
      selected: entry.selected,
      checked: entry.checked,
      correct: entry.checked ? isCorrect(currentPaper.answerMap.get(number), entry.selected) : false,
    });
  }

  const questionIndex = questions.findIndex((question) => question.number === saved.currentQuestion);
  if (questionIndex >= 0) currentIndex = questionIndex;
  if (invalidEntry) setStorageWarning("Some saved practice progress is invalid and was skipped.");
}

function isValidAnswerState(entry, optionCount) {
  return Boolean(entry && typeof entry === "object" && Array.isArray(entry.selected) &&
    typeof entry.checked === "boolean" &&
    entry.selected.every((option) => Number.isInteger(option) && option > 0 && option <= optionCount) &&
    new Set(entry.selected).size === entry.selected.length &&
    (!entry.checked || entry.selected.length > 0));
}

function buildMixedDeck(range) {
  const [start, end] = ranges[range];
  const deck = [];
  for (const paper of papers) {
    for (const number of paper.questionNumbers) {
      if (number >= start && number <= end) deck.push({ paperId: paper.id, number });
    }
  }
  for (let index = deck.length - 1; index > 0; index -= 1) {
    const swapIndex = Math.floor(Math.random() * (index + 1));
    [deck[index], deck[swapIndex]] = [deck[swapIndex], deck[index]];
  }
  return deck;
}

function isValidMixedDeck(deck, range) {
  if (!Array.isArray(deck) || deck.length === 0) return false;
  const [start, end] = ranges[range];
  const seen = new Set();
  for (const item of deck) {
    const paper = papersById.get(item?.paperId);
    const key = `${item?.paperId}:${item?.number}`;
    if (!paper || !Number.isInteger(item.number) || item.number < start || item.number > end ||
        !paper.questionNumbers.includes(item.number) || seen.has(key)) return false;
    seen.add(key);
  }
  return true;
}

function restoreMixedAnswers(saved) {
  answers = new Map();
  const deckIds = new Set(questions.map((item) => `${item.paperId}:${item.number}`));
  let invalidEntry = false;
  for (const [key, entry] of Object.entries(saved?.answers || {})) {
    if (!deckIds.has(key) || !isValidAnswerState(entry, 6) ||
        (entry.checked && typeof entry.correct !== "boolean" && entry.correct !== null)) {
      invalidEntry = true;
      continue;
    }
    answers.set(key, {
      selected: entry.selected,
      checked: entry.checked,
      correct: entry.checked ? entry.correct : false,
    });
  }
  if (invalidEntry) setStorageWarning("Some saved mixed-practice progress is invalid and was skipped.");
}

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
}

function showError(message) {
  elements.status.className = "alert alert-danger";
  elements.status.textContent = message;
  elements.status.hidden = false;
  elements.practice.hidden = true;
}

async function loadJson(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`Could not load ${path} (${response.status})`);
  return response.json();
}

async function loadText(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`Could not load ${path} (${response.status})`);
  return response.text();
}

async function loadStudyMaterialLibrary() {
  if (studyMaterials.length) return;
  const manifest = await loadJson("study-material.json");
  studyMaterials = manifest.filter((entry) =>
    typeof entry.file === "string" &&
    entry.file.endsWith(".pdf") &&
    !entry.file.includes("/") &&
    typeof entry.title === "string" &&
    typeof entry.category === "string" &&
    typeof entry.description === "string"
  ).map((entry) => ({
    ...entry,
    path: `study-material/${entry.file}`,
  }));
  if (!studyMaterials.length) throw new Error("No study material PDFs are available.");
  studyMaterialByPath = new Map(studyMaterials.map((entry) => [entry.path, entry]));
  renderStudyMaterialLibrary();
}

function renderStudyMaterialLibrary() {
  const fragment = document.createDocumentFragment();
  const compact = compactStudyMaterialViewport.matches;
  for (const entry of studyMaterials) {
    const card = document.createElement("article");
    card.className = "study-book-card";

    const category = document.createElement("span");
    category.className = "study-book-category";
    category.textContent = entry.category;
    const title = document.createElement("span");
    title.className = "study-book-title";
    title.textContent = entry.title;
    const description = document.createElement("span");
    description.className = "study-book-description";
    description.textContent = entry.description;

    if (compact) {
      const cardContent = document.createElement("div");
      cardContent.className = "study-book-card-content";
      cardContent.append(category, title, description);
      card.append(cardContent);

      const download = document.createElement("a");
      download.className = "btn btn-outline-primary study-material-download";
      download.href = new URL(entry.path, window.location.href).href;
      download.download = entry.file;
      download.textContent = "Download";
      download.setAttribute("aria-label", `Download ${entry.title}`);
      card.append(download);
    } else {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "study-book-button";
      button.dataset.studyPath = entry.path;
      button.setAttribute("aria-pressed", String(entry.path === activeStudyMaterialPath));
      button.append(category, title, description);
      button.addEventListener("click", () => showStudyMaterial(entry.path));
      card.append(button);
    }
    fragment.append(card);
  }
  elements.studyMaterialLibrary.replaceChildren(fragment);
}

async function showStudyMaterial(path) {
  const entry = studyMaterialByPath.get(path);
  if (!entry) return;
  activeStudyMaterialPath = path;
  preferences.studyMaterialPath = path;
  persistPreferences();
  if (compactStudyMaterialViewport.matches) {
    elements.pdfReader.hidden = true;
    return;
  }
  elements.studyMaterialMenuLabel.textContent = `Change material · ${entry.title}`;
  elements.studyMaterialMenu.open = false;
  elements.studyMaterialLibrary.querySelectorAll(".study-book-button").forEach((button) => {
    const active = button.dataset.studyPath === path;
    button.setAttribute("aria-pressed", String(active));
    button.classList.toggle("active", active);
  });
  elements.pdfReader.hidden = false;
  const documentUrl = new URL(path, window.location.href);
  elements.pdfDownload.href = documentUrl.href;
  elements.pdfDownload.download = entry.file;
  elements.pdfReaderStatus.textContent = "Loading PDF…";

  const request = ++pdfRenderRequest;
  if (pdfRenderTask) pdfRenderTask.cancel();
  if (pdfLoadingTask) await pdfLoadingTask.destroy();
  if (pdfDocument) await pdfDocument.destroy();
  pdfDocument = null;
  pdfPage = 1;
  pdfZoom = 1;
  pdfFitToView = true;
  elements.pdfPageNumber.value = "1";
  elements.pdfPageCount.textContent = "—";
  elements.pdfPageContainer.scrollTop = 0;

  try {
    if (!window.pdfjsLib) {
      throw new Error("The PDF reader could not load. Check your connection and reload.");
    }
    window.pdfjsLib.GlobalWorkerOptions.workerSrc =
      "https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/build/pdf.worker.min.js";
    pdfLoadingTask = window.pdfjsLib.getDocument(documentUrl.href);
    const loadedDocument = await pdfLoadingTask.promise;
    if (request !== pdfRenderRequest || mode !== "study-material") {
      await loadedDocument.destroy();
      return;
    }
    pdfDocument = loadedDocument;
    pdfLoadingTask = null;
    elements.pdfPageNumber.max = String(pdfDocument.numPages);
    elements.pdfPageCount.textContent = String(pdfDocument.numPages);
    elements.pdfReaderStatus.textContent = "";
    updatePdfControls();
    await renderPdfPage();
    if (!mobileViewport.matches) {
      elements.pdfReader.scrollIntoView({ block: "start", behavior: "smooth" });
    }
  } catch (error) {
    if (request === pdfRenderRequest) {
      elements.pdfReaderStatus.textContent = `Unable to open this PDF: ${error.message}`;
    }
  }
}

function updatePdfControls() {
  elements.pdfPageNumber.value = String(pdfPage);
  elements.pdfPreviousPage.disabled = !pdfDocument || pdfPage <= 1;
  elements.pdfNextPage.disabled = !pdfDocument
    || pdfPage + (pdfBookMode ? 1 : 0) >= pdfDocument.numPages;
  elements.pdfZoomOut.disabled = !pdfDocument || (!pdfFitToView && pdfZoom <= 0.6);
  elements.pdfZoomIn.disabled = !pdfDocument || (!pdfFitToView && pdfZoom >= 2.5);
}

function updatePdfBookMode() {
  elements.pdfBookMode.setAttribute("aria-pressed", String(pdfBookMode));
  elements.pdfBookMode.setAttribute("aria-label", pdfBookMode ? "Single-page mode" : "Book mode");
  elements.pdfBookMode.title = pdfBookMode ? "Show one page at a time" : "Show two pages at once";
  elements.pdfPageContainer.classList.toggle("is-book-mode", pdfBookMode);
}

function setPdfBookMode(enabled) {
  if (enabled && !pdfBookModeViewport.matches) return;
  if (pdfBookMode === enabled) return;
  pdfBookMode = enabled;
  updatePdfBookMode();
  if (pdfDocument) {
    renderPdfPage().catch((error) => {
      elements.pdfReaderStatus.textContent = `Unable to render this page: ${error.message}`;
    });
  }
}

function updatePdfScrollControls() {
  const pageScroll = pdfScrollMode === "page";
  elements.pdfPageScroll.setAttribute("aria-pressed", String(pageScroll));
  elements.pdfReaderScroll.setAttribute("aria-pressed", String(!pageScroll));
  elements.pdfPageScroll.classList.toggle("btn-primary", pageScroll);
  elements.pdfPageScroll.classList.toggle("btn-outline-primary", !pageScroll);
  elements.pdfReaderScroll.classList.toggle("btn-primary", !pageScroll);
  elements.pdfReaderScroll.classList.toggle("btn-outline-primary", pageScroll);
  document.body.classList.toggle(
    "study-material-pdf-scroll",
    mode === "study-material" && !pageScroll,
  );
}

function setPdfScrollMode(nextMode) {
  if (pdfScrollMode === nextMode) return;
  if (pdfScrollMode === "page") pdfPageScrollY = window.scrollY;
  pdfScrollMode = nextMode;
  updatePdfScrollControls();
  window.requestAnimationFrame(async () => {
    if (pdfScrollMode !== nextMode) return;
    if (pdfDocument) {
      try {
        await renderPdfPage();
      } catch (error) {
        elements.pdfReaderStatus.textContent = `Unable to render this page: ${error.message}`;
      }
    }
    if (pdfScrollMode === "page") {
      window.requestAnimationFrame(() => {
        if (pdfScrollMode === "page") {
          window.scrollTo({ top: pdfPageScrollY, behavior: "instant" });
        }
      });
    }
  });
}

async function renderPdfPage() {
  if (!pdfDocument || mode !== "study-material") return;
  if (pdfRenderTask) {
    pdfRenderTask.cancel();
    pdfRenderTask = null;
  }
  const request = ++pdfRenderRequest;
  const page = await pdfDocument.getPage(pdfPage);
  if (request !== pdfRenderRequest) {
    page.cleanup();
    return;
  }

  const baseViewport = page.getViewport({ scale: 1 });
  const containerStyle = window.getComputedStyle(elements.pdfPageContainer);
  const horizontalPadding = Number.parseFloat(containerStyle.paddingLeft)
    + Number.parseFloat(containerStyle.paddingRight);
  const verticalPadding = Number.parseFloat(containerStyle.paddingTop)
    + Number.parseFloat(containerStyle.paddingBottom);
  const spreadGap = pdfBookMode ? Number.parseFloat(containerStyle.columnGap || containerStyle.gap) : 0;
  const availableWidth = Math.max(1, elements.pdfPageContainer.clientWidth - horizontalPadding - spreadGap);
  const pageWidth = availableWidth / (pdfBookMode ? 2 : 1);
  const fitScale = Math.min(pageWidth / baseViewport.width, 2.5);
  const availableHeight = pdfScrollMode === "pdf" || document.fullscreenElement
    ? elements.pdfPageContainer.clientHeight
    : window.innerHeight - elements.pdfToolbar.getBoundingClientRect().height - 48;
  const fitHeight = pdfScrollMode === "pdf" || document.fullscreenElement || pdfFitToView
    ? Math.max(1, availableHeight - verticalPadding) / baseViewport.height
    : Number.POSITIVE_INFINITY;
  const scale = pdfFitToView
    ? Math.min(fitScale, fitHeight)
    : pdfZoom;
  pdfZoom = scale;
  const outputScale = Math.min(window.devicePixelRatio || 1, 2);
  const canvases = [elements.pdfCanvas, elements.pdfCanvasSecondary];
  const pages = pdfBookMode ? [pdfPage, pdfPage + 1] : [pdfPage];
  elements.pdfCanvasSecondary.hidden = !pdfBookMode || pdfPage + 1 > pdfDocument.numPages;

  for (const [index, pageNumber] of pages.entries()) {
    if (pageNumber > pdfDocument.numPages) continue;
    const renderedPage = index === 0 ? page : await pdfDocument.getPage(pageNumber);
    if (request !== pdfRenderRequest) {
      renderedPage.cleanup();
      return;
    }
    const viewport = renderedPage.getViewport({ scale });
    const canvas = canvases[index];
    const context = canvas.getContext("2d", { alpha: false });
    canvas.width = Math.floor(viewport.width * outputScale);
    canvas.height = Math.floor(viewport.height * outputScale);
    canvas.style.width = `${Math.floor(viewport.width)}px`;
    canvas.style.height = `${Math.floor(viewport.height)}px`;

    pdfRenderTask = renderedPage.render({
      canvasContext: context,
      viewport,
      transform: outputScale === 1 ? null : [outputScale, 0, 0, outputScale, 0, 0],
    });
    try {
      await pdfRenderTask.promise;
    } catch (error) {
      if (error.name !== "RenderingCancelledException") throw error;
      return;
    } finally {
      if (request === pdfRenderRequest) pdfRenderTask = null;
      renderedPage.cleanup();
    }
  }
  const lastPage = Math.min(pdfPage + (pdfBookMode ? 1 : 0), pdfDocument.numPages);
  elements.pdfReaderStatus.textContent = pdfBookMode
    ? `Pages ${pdfPage}–${lastPage} of ${pdfDocument.numPages}`
    : `Page ${pdfPage} of ${pdfDocument.numPages}`;
  updatePdfControls();
}

function changePdfPage(pageNumber) {
  if (!pdfDocument) return;
  pdfPage = Math.max(1, Math.min(pdfDocument.numPages, pageNumber));
  elements.pdfPageContainer.scrollTop = 0;
  renderPdfPage().catch((error) => {
    elements.pdfReaderStatus.textContent = `Unable to render this page: ${error.message}`;
  });
}

function refreshScore() {
  const checked = [...answers.values()].filter((entry) => entry.checked);
  const scored = checked.filter((entry) => entry.correct !== null);
  const correct = scored.filter((entry) => entry.correct).length;
  const unscored = checked.length - scored.length;
  const total = questions.length;
  const percent = total ? (checked.length / total) * 100 : 0;
  elements.score.textContent = `${correct} / ${scored.length}`;
  elements.progressCopy.textContent = `${checked.length} of ${total} checked${unscored ? ` · ${unscored} unscored` : ""}`;
  elements.progressBar.style.width = `${percent}%`;
  elements.progressBar.parentElement.setAttribute("aria-valuenow", String(Math.round(percent)));
  renderNavigation();
}

function renderNavigation() {
  if (mode !== "year") return;
  const fragment = document.createDocumentFragment();
  questions.forEach((question, index) => {
    const button = document.createElement("button");
    const state = answerFor(question);
    button.type = "button";
    button.className = "question-jump";
    if (index === currentIndex) button.classList.add("current");
    if (state?.checked) {
      button.classList.add(state.correct === null ? "unscored" : state.correct ? "correct" : "incorrect");
    }
    button.textContent = String(question.number);
    const result = state?.checked
      ? state.correct === null ? ", unscored" : state.correct ? ", correct" : ", incorrect"
      : "";
    button.setAttribute("aria-label", `Go to question ${question.number}${result}`);
    button.setAttribute("aria-current", index === currentIndex ? "true" : "false");
    button.addEventListener("click", () => {
      currentIndex = index;
      currentQuestionData = questions[currentIndex];
      renderQuestion();
      saveCurrentProgress();
    });
    fragment.append(button);
  });
  elements.nav.replaceChildren(fragment);
}

function renderQuestion() {
  const question = selectedQuestion();
  if (!question || !currentPaper) return;
  const language = elements.language.value;
  const content = question[language] || question[language === "english" ? "hindi" : "english"];
  const languageFallback = !question[language];
  const state = answerFor(question);
  const answerEntry = currentPaper.answerMap.get(question.number);
  const correctOptions = Array.isArray(answerEntry?.option)
    ? answerEntry.option.map(Number)
    : answerEntry?.option == null ? [] : [Number(answerEntry.option)];
  const multipleCorrect = Array.isArray(answerEntry?.option);
  const showAnswers = elements.showAnswers.checked;

  const questionNumber = mode === "mixed"
    ? `Mixed ${currentIndex + 1}/${questions.length}`
    : `Question ${question.number}`;
  const subject = question.subject ? ` · ${question.subject}` : "";
  const source = mode === "mixed"
    ? ` · ${currentPaper.paper.year} · Level ${currentPaper.paper.level} · Set ${currentPaper.paper.set}`
    : "";
  elements.questionLabel.textContent = `${questionNumber} · ${groups[activeRange]}${subject}${source}`;
  elements.question.textContent = content?.question || "Question text is not available in this language.";
  if (languageFallback) elements.question.textContent += " (shown in the other available language)";
  elements.selectionHint.textContent = multipleCorrect
    ? (language === "hindi" ? "सभी सही उत्तर चुनें।" : "Select all correct answers.")
    : "";
  elements.selectionHint.hidden = !multipleCorrect || showAnswers;
  elements.passage.textContent = content?.passage || "";
  elements.passage.hidden = !content?.passage;

  const fragment = document.createDocumentFragment();
  (content?.options || []).forEach((option, index) => {
    const optionNumber = index + 1;
    const button = document.createElement("button");
    const letter = document.createElement("span");
    const text = document.createElement("span");
    button.type = "button";
    button.className = "option-button";
    letter.className = "option-letter";
    letter.textContent = letters[index] || String(optionNumber);
    text.textContent = option ?? "Option text unavailable";
    button.append(letter, text);
    if (state?.selected?.includes(optionNumber)) button.classList.add("selected");
    if ((showAnswers || state?.checked) && correctOptions.includes(optionNumber)) button.classList.add("is-correct");
    if (state?.checked && state.selected.includes(optionNumber) &&
        state.correct === false && !correctOptions.includes(optionNumber)) button.classList.add("is-wrong");
    button.disabled = showAnswers || Boolean(state?.checked);
    if (multipleCorrect) button.setAttribute("aria-pressed", String(Boolean(state?.selected?.includes(optionNumber))));
    button.addEventListener("click", () => {
      if (state?.checked) return;
      const selected = state?.selected || [];
      const nextSelected = multipleCorrect
        ? selected.includes(optionNumber)
          ? selected.filter((number) => number !== optionNumber)
          : [...selected, optionNumber]
        : [optionNumber];
      answers.set(answerStateKey(question.number), { selected: nextSelected, checked: false, correct: false });
      renderQuestion();
      refreshScore();
      saveCurrentProgress();
    });
    fragment.append(button);
  });
  elements.options.replaceChildren(fragment);

  elements.feedback.hidden = !showAnswers && !state?.checked;
  const feedbackClass = showAnswers && correctOptions.length
    ? "correct"
    : state?.correct === null
      ? "unscored"
      : state?.correct ? "correct" : "incorrect";
  elements.feedback.className = `feedback mt-3 ${feedbackClass}`;
  if (showAnswers) {
    elements.feedback.textContent = correctOptions.length
      ? `Correct answer${multipleCorrect ? "s" : ""}: ${correctOptions.map((option) => letters[option - 1] || option).join(" / ")}.`
      : "The answer key does not specify an option.";
  } else if (state?.checked) {
    const correctText = correctOptions.length
      ? `Correct answer${multipleCorrect ? "s" : ""}: ${correctOptions.map((option) => letters[option - 1] || option).join(" / ")}.`
      : "The answer key does not specify an option.";
    const note = answerEntry?.note ? ` ${answerEntry.note}` : "";
    elements.feedback.textContent = state.correct === null
      ? `Unscored. ${correctText}${note}`
      : `${state.correct ? "Correct!" : "Not quite."} ${correctText}${note}`;
  }
  renderNavigation();
  updateStickyNavigation();
}

async function loadCurrentMixedQuestion() {
  const request = ++questionRequest;
  const item = questions[currentIndex];
  if (!item) return false;
  try {
    const paperInfo = papersById.get(item.paperId);
    const loadedPaper = await loadPaper(paperInfo);
    if (request !== questionRequest || mode !== "mixed") return false;
    currentPaper = loadedPaper;
    currentQuestionData = loadedPaper.paper.questions.find((question) => question.number === item.number);
    if (!currentQuestionData) throw new Error(`Question ${item.number} is missing from ${item.paperId}`);
    const state = answerFor(currentQuestionData);
    if (state?.checked) {
      state.correct = isCorrect(currentPaper.answerMap.get(currentQuestionData.number), state.selected);
    }
    renderQuestion();
    return true;
  } catch (error) {
    if (request === questionRequest) showError(`Unable to load a mixed question: ${error.message}`);
    return false;
  }
}

async function selectPaper(id, savePrevious = true) {
  const paperInfo = papersById.get(id);
  if (!paperInfo || mode !== "year") return;
  if (savePrevious) saveCurrentProgress();
  const request = ++paperRequest;
  elements.status.className = "alert alert-info";
  elements.status.textContent = "Loading this question paper…";
  elements.status.hidden = false;
  elements.practice.hidden = true;
  try {
    const loadedPaper = await loadPaper(paperInfo);
    if (request !== paperRequest || mode !== "year") return;
    currentPaper = loadedPaper;
    updateYearQuestions(false);
    elements.status.hidden = true;
    elements.practice.hidden = false;
    updateStickyNavigation();
  } catch (error) {
    if (request === paperRequest) showError(`Unable to load this paper: ${error.message}`);
  }
}

function updateYearQuestions(savePrevious = true) {
  if (mode !== "year" || !currentPaper) return;
  if (savePrevious) saveCurrentProgress();
  activeRange = elements.range.value;
  const [start, end] = ranges[activeRange];
  questions = currentPaper.paper.questions
    .filter((question) => question.number >= start && question.number <= end)
    .sort((a, b) => a.number - b.number);
  restoreYearProgress();
  currentQuestionData = questions[currentIndex];
  if (!questions.length) {
    showError(`No questions from ${start} to ${end} were found in this paper.`);
    return;
  }
  renderQuestion();
  refreshScore();
  persistPreferences();
}

function restoreMixedProgress(saved) {
  answers = new Map();
  const validIds = new Set(questions.map((item) => `${item.paperId}:${item.number}`));
  let invalidEntry = false;
  for (const [key, entry] of Object.entries(saved?.answers || {})) {
    if (!validIds.has(key) || !isValidAnswerState(entry, 6) ||
        (entry.checked && typeof entry.correct !== "boolean" && entry.correct !== null)) {
      invalidEntry = true;
      continue;
    }
    answers.set(key, {
      selected: entry.selected,
      checked: entry.checked,
      correct: entry.checked ? entry.correct : false,
    });
  }
  if (invalidEntry) setStorageWarning("Some saved mixed-practice progress is invalid and was skipped.");
}

async function startMixed(savePrevious = true, newDeck = false) {
  if (savePrevious) saveCurrentProgress();
  activeRange = elements.range.value;
  const saved = preferences.progress[progressKey(activeRange, "mixed")];
  const canResume = !newDeck && isValidMixedDeck(saved?.deck, activeRange);
  questions = canResume ? saved.deck : buildMixedDeck(activeRange);
  if (!canResume && saved?.deck) setStorageWarning("Saved mixed questions were invalid; a new random set was created.");
  if (canResume) restoreMixedProgress(saved);
  else answers = new Map();
  currentIndex = canResume && Number.isInteger(saved.currentIndex) &&
    saved.currentIndex >= 0 && saved.currentIndex < questions.length ? saved.currentIndex : 0;
  currentQuestionData = null;
  elements.progressTitle.textContent = "Mixed progress";
  elements.navTitle.hidden = true;
  elements.nav.hidden = true;
  elements.shuffle.hidden = false;
  elements.nav.replaceChildren();
  if (!questions.length) {
    showError(`No questions from ${ranges[activeRange][0]} to ${ranges[activeRange][1]} were found.`);
    return false;
  }
  elements.status.className = "alert alert-info";
  elements.status.textContent = "Preparing a shuffled set from all paired papers…";
  elements.status.hidden = false;
  elements.practice.hidden = true;
  const loaded = await loadCurrentMixedQuestion();
  if (!loaded || mode !== "mixed") return false;
  elements.status.hidden = true;
  elements.practice.hidden = false;
  updateStickyNavigation();
  refreshScore();
  saveCurrentProgress();
  return true;
}

async function activateView(nextMode, { savePrevious = true } = {}) {
  if (savePrevious && ["year", "mixed"].includes(mode)) saveCurrentProgress();
  mode = nextMode;
  updateMobileControlAvailability();
  preferences.mode = mode;
  persistPreferences();
  const isRevision = mode === "revision";
  const isStudyMaterial = mode === "study-material";
  const isPractice = mode === "year" || mode === "mixed";
  document.body.classList.toggle("study-material-mode", isStudyMaterial);
  updatePdfScrollControls();
  elements.modeButtons.forEach((button) => {
    const active = button.dataset.view === mode;
    button.classList.toggle("active", active);
    button.setAttribute("aria-current", active ? "page" : "false");
  });
  elements.rangeField.hidden = !isPractice;
  elements.yearLevelField.hidden = mode !== "year";
  elements.yearFilterField.hidden = mode !== "year";
  elements.yearPaperField.hidden = mode !== "year";
  elements.practice.hidden = !isPractice;
  elements.revision.hidden = !isRevision;
  elements.studyMaterial.hidden = !isStudyMaterial;
  elements.progressPanel.hidden = isRevision || isStudyMaterial;
  elements.revisionSidebar.hidden = !isRevision;
  elements.practiceSettings.hidden = !isPractice;
  elements.status.hidden = true;

  if (isRevision) {
    activeRevisionPath = preferences.revisionPath;
    elements.revisionContent.replaceChildren(document.createTextNode("Loading revision notes…"));
    try {
      await loadRevisionLibrary();
      if (mode === "revision") renderRevisionNavigation({ openActive: true, restorePosition: true });
    } catch (error) {
      elements.revisionContent.textContent = `Unable to load revision notes: ${error.message}`;
    }
    return;
  }

  if (isStudyMaterial) {
    try {
      await loadStudyMaterialLibrary();
      if (mode === "study-material") {
        const preferred = studyMaterialByPath.has(preferences.studyMaterialPath)
          ? preferences.studyMaterialPath
          : studyMaterials[0]?.path;
        if (preferred) await showStudyMaterial(preferred);
      }
    } catch (error) {
      elements.studyMaterialLibrary.textContent = `Unable to load study material: ${error.message}`;
    }
    return;
  }

  elements.practiceSettings.hidden = false;
  elements.nav.hidden = mode !== "year";
  elements.navTitle.hidden = mode !== "year";
  elements.shuffle.hidden = mode !== "mixed";
  elements.progressTitle.textContent = mode === "mixed" ? "Mixed progress" : "Your progress";
  if (mode === "year") {
    await selectPaper(elements.paper.value || preferences.paperId || papers[0].id, false);
  } else {
    await startMixed(false);
  }
  persistPreferences();
}

async function loadRevisionLibrary() {
  if (revisionLoaded) return;
  const manifest = await loadJson("revision-manifest.json");
  revisionDocs = manifest.filter((entry) =>
    typeof entry.path === "string" &&
    entry.path.startsWith("parsed/revision/") &&
    entry.path.endsWith(".md") &&
    ["all", "english", "hindi"].includes(entry.language) &&
    typeof entry.category === "string" &&
    typeof entry.title === "string"
  );
  if (!revisionDocs.length) throw new Error("No revision Markdown files are available.");
  revisionDocsByPath = new Map(revisionDocs.map((entry) => [entry.path, entry]));
  revisionLoaded = true;
}

function renderRevisionNavigation({ openActive = false, restorePosition = false } = {}) {
  const language = elements.language.value;
  let docs = revisionDocs.filter((entry) => entry.language === "all" || entry.language === language);
  const hasLocalizedOverview = docs.some(
    (entry) => entry.category === "Overview" && entry.language === language,
  );
  if (hasLocalizedOverview) {
    docs = docs.filter((entry) => entry.category !== "Overview" || entry.language !== "all");
  }
  const categories = ["Overview", "Pedagogy", "General Studies", "Fine Arts"];
  const categoryFolders = {
    Pedagogy: "pedagogy",
    "General Studies": "gk",
    "Fine Arts": "fine-arts",
  };
  const fragment = document.createDocumentFragment();
  const orderedDocs = [];

  for (const category of categories) {
    const items = docs.filter((entry) => entry.category === category);
    if (!items.length) continue;
    const heading = document.createElement("h3");
    heading.className = "revision-category";
    heading.textContent = category === "Overview" && language === "hindi" ? "अवलोकन" : category;
    fragment.append(heading);

    const folder = categoryFolders[category];
    if (!folder) {
      items.forEach((entry) => {
        orderedDocs.push(entry);
        fragment.append(createRevisionLink(entry));
      });
      continue;
    }

    const mainTopic = items.find((entry) => entry.path.endsWith(`/${folder}.md`));
    if (mainTopic) {
      orderedDocs.push(mainTopic);
      fragment.append(createRevisionLink(mainTopic, language === "hindi" ? "अवलोकन" : "Overview"));
    }

    const subtopics = items.filter((entry) => entry.path.includes(`/${folder}/`));
    if (subtopics.length) {
      const disclosure = document.createElement("details");
      disclosure.className = "revision-subtopics";
      disclosure.open = subtopics.some((entry) => entry.path === activeRevisionPath);

      const summary = document.createElement("summary");
      summary.textContent = "Explore subtopics";
      disclosure.append(summary);

      for (const entry of subtopics) {
        const label = entry.path.endsWith("/README.md") ? "Chapter index" : entry.title;
        orderedDocs.push(entry);
        disclosure.append(createRevisionLink(entry, label));
      }
      fragment.append(disclosure);
    }
  }
  visibleRevisionDocs = orderedDocs;
  elements.revisionNav.replaceChildren(fragment);

  if (!visibleRevisionDocs.some((entry) => entry.path === activeRevisionPath)) {
    const first = visibleRevisionDocs[0];
    if (first) showRevisionDocument(first.path);
  } else if (openActive) {
    showRevisionDocument(activeRevisionPath, { restorePosition });
  }
}

function createRevisionLink(entry, label = entry.title) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "revision-link";
  button.dataset.revisionPath = entry.path;
  button.textContent = label;
  button.title = entry.title;
  button.classList.toggle("active", entry.path === activeRevisionPath);
  if (entry.path === activeRevisionPath) button.setAttribute("aria-current", "page");
  button.addEventListener("click", () => showRevisionDocument(entry.path));
  return button;
}

async function showRevisionDocument(path, { restorePosition = false } = {}) {
  const entry = revisionDocsByPath.get(path);
  if (!entry) return;
  if (mobileViewport.matches && !restorePosition) elements.mobileControlDrawer.open = false;
  activeRevisionPath = path;
  preferences.revisionPath = path;
  if (!restorePosition) preferences.revisionScrollY = 0;
  persistPreferences();
  elements.revisionNav.querySelectorAll(".revision-link").forEach((button) => {
    button.classList.toggle("active", button.dataset.revisionPath === path);
    if (button.dataset.revisionPath === path) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
    if (button.dataset.revisionPath === path && button.closest(".revision-subtopics")) {
      button.closest(".revision-subtopics").open = true;
    }
  });
  const request = ++revisionRequest;
  try {
    let markdown = revisionTextCache.get(path);
    if (!markdown) {
      markdown = await loadText(path);
      revisionTextCache.set(path, markdown);
    }
    if (request !== revisionRequest || mode !== "revision") return;
    if (!window.marked || !window.DOMPurify) {
      throw new Error("Markdown display support did not load. Check your connection and reload.");
    }
    elements.revisionContent.innerHTML = window.DOMPurify.sanitize(window.marked.parse(markdown));
    prepareRevisionLinks(entry);
    renderRevisionPagination(path);
    updateStickyNavigation();
    if (restorePosition) {
      window.requestAnimationFrame(() => {
        if (request === revisionRequest && mode === "revision") {
          window.scrollTo(0, preferences.revisionScrollY);
        }
      });
    } else {
      elements.revisionContent.scrollIntoView({ block: "start", behavior: "smooth" });
    }
    elements.revisionNav.querySelectorAll(".revision-link").forEach((button) => {
      button.classList.toggle("active", button.dataset.revisionPath === path);
    });
  } catch (error) {
    if (request === revisionRequest) {
      elements.revisionContent.textContent = `Unable to display this note: ${error.message}`;
    }
  }
}

function renderRevisionPagination(path) {
  const index = visibleRevisionDocs.findIndex((entry) => entry.path === path);
  if (index < 0) return;

  const language = elements.language.value;
  const previous = visibleRevisionDocs[index - 1];
  const next = visibleRevisionDocs[index + 1];
  const navigation = document.createElement("nav");
  navigation.className = "revision-pagination";
  navigation.setAttribute("aria-label", language === "hindi" ? "रिवीजन पृष्ठ नेविगेशन" : "Revision page navigation");

  const previousButton = document.createElement("button");
  previousButton.type = "button";
  previousButton.className = "btn btn-outline-secondary";
  previousButton.textContent = language === "hindi" ? "← पिछला" : "← Previous";
  previousButton.disabled = !previous;
  if (previous) {
    previousButton.title = previous.title;
    previousButton.addEventListener("click", () => showRevisionDocument(previous.path));
  }

  const nextButton = document.createElement("button");
  nextButton.type = "button";
  nextButton.className = "btn btn-outline-primary";
  nextButton.textContent = language === "hindi" ? "अगला →" : "Next →";
  nextButton.disabled = !next;
  if (next) {
    nextButton.title = next.title;
    nextButton.addEventListener("click", () => showRevisionDocument(next.path));
  }

  navigation.append(previousButton, nextButton);
  elements.revisionContent.append(navigation);
}

function prepareRevisionLinks(entry) {
  const siteRoot = new URL("./", window.location.href);
  const documentUrl = new URL(entry.path, siteRoot);
  elements.revisionContent.querySelectorAll("a[href]").forEach((anchor) => {
    const href = anchor.getAttribute("href");
    if (href.startsWith("#")) return;
    try {
      const target = new URL(href, documentUrl);
      if (target.origin !== siteRoot.origin || !target.pathname.startsWith(siteRoot.pathname)) return;
      let targetPath = decodeURIComponent(target.pathname.slice(siteRoot.pathname.length));
      if (href.endsWith("/")) targetPath = `${targetPath}README.md`;
      if (!revisionDocsByPath.has(targetPath)) return;
      anchor.href = "#";
      anchor.dataset.revisionPath = targetPath;
    } catch {
      return;
    }
  });
}

async function start() {
  try {
    preferences = readPreferences();
    activeRange = preferences.range;
    elements.language.value = preferences.language;
    elements.level.value = preferences.level;
    elements.year.value = preferences.year;
    elements.range.value = preferences.range;
    elements.theme.value = preferences.theme;
    elements.showAnswers.checked = preferences.showAnswers;
    applyTheme(preferences.theme);

    const manifest = await loadJson("manifest.json");
    papers = manifest.filter((entry) =>
      typeof entry.id === "string" &&
      typeof entry.questionPaper === "string" &&
      typeof entry.answerKey === "string" &&
      Array.isArray(entry.questionNumbers)
    );
    if (!papers.length) throw new Error("No matching question-paper and answer-key JSON pairs are available.");
    papersById = new Map(papers.map((paper) => [paper.id, paper]));
    if (!renderYearOptions()) throw new Error("No question-paper years are available for the selected type level.");
    if (!renderPaperOptions()) throw new Error("No question papers are available for the selected type level.");

    elements.modeButtons.forEach((button) => {
      button.addEventListener("click", () => {
        if (mobileViewport.matches) elements.topbarDisclosure.open = false;
        activateView(button.dataset.view);
      });
    });
    elements.level.addEventListener("change", () => {
      if (!renderYearOptions()) {
        showError("No question-paper years are available for the selected type level.");
        return;
      }
      const selectedPaper = renderPaperOptions();
      if (!selectedPaper) {
        showError("No question papers are available for the selected type level and year.");
        return;
      }
      selectPaper(selectedPaper);
    });
    elements.year.addEventListener("change", () => {
      const selectedPaper = renderPaperOptions();
      if (!selectedPaper) {
        showError("No question papers are available for the selected type level and year.");
        return;
      }
      selectPaper(selectedPaper);
    });
    elements.paper.addEventListener("change", () => selectPaper(elements.paper.value));
    elements.range.addEventListener("change", () => {
      if (mode === "year") updateYearQuestions();
      else if (mode === "mixed") startMixed();
    });
    elements.language.addEventListener("change", () => {
      persistPreferences();
      if (mode === "revision") renderRevisionNavigation();
      else if (mode === "year" || mode === "mixed") renderQuestion();
    });
    elements.theme.addEventListener("change", () => {
      applyTheme(elements.theme.value);
      persistPreferences();
    });
    elements.showAnswers.addEventListener("change", () => {
      persistPreferences();
      if (mode !== "revision") renderQuestion();
    });
    elements.resetProgress.addEventListener("click", resetProgress);
    elements.stickyCheck.addEventListener("click", () => {
      const question = selectedQuestion();
      const state = question && answerFor(question);
      if (!question || !state || state.checked) return;
      const entry = currentPaper.answerMap.get(question.number);
      const result = isCorrect(entry, state.selected);
      answers.set(answerStateKey(question.number), { ...state, checked: true, correct: result });
      renderQuestion();
      refreshScore();
      saveCurrentProgress();
    });
    elements.stickyPrevious.addEventListener("click", () => {
      if (mode === "revision") {
        const index = visibleRevisionDocs.findIndex((entry) => entry.path === activeRevisionPath);
        const previous = visibleRevisionDocs[index - 1];
        if (previous) showRevisionDocument(previous.path);
      } else {
        navigateTo(currentIndex - 1);
      }
    });
    elements.stickyNext.addEventListener("click", () => {
      if (mode === "revision") {
        const index = visibleRevisionDocs.findIndex((entry) => entry.path === activeRevisionPath);
        const next = visibleRevisionDocs[index + 1];
        if (next) showRevisionDocument(next.path);
      } else {
        navigateTo(currentIndex + 1);
      }
    });
    elements.shuffle.addEventListener("click", () => startMixed(true, true));
    elements.revisionContent.addEventListener("click", (event) => {
      const link = event.target.closest("a[data-revision-path]");
      if (!link) return;
      event.preventDefault();
      showRevisionDocument(link.dataset.revisionPath);
    });
    elements.pdfPreviousPage.addEventListener("click", () => changePdfPage(pdfPage - (pdfBookMode ? 2 : 1)));
    elements.pdfNextPage.addEventListener("click", () => changePdfPage(pdfPage + (pdfBookMode ? 2 : 1)));
    elements.pdfBookMode.addEventListener("click", () => setPdfBookMode(!pdfBookMode));
    elements.pdfPageScroll.addEventListener("click", () => setPdfScrollMode("page"));
    elements.pdfReaderScroll.addEventListener("click", () => setPdfScrollMode("pdf"));
    elements.pdfPageNumber.addEventListener("change", () => {
      const requestedPage = Number(elements.pdfPageNumber.value);
      if (Number.isInteger(requestedPage)) changePdfPage(requestedPage);
      else elements.pdfPageNumber.value = String(pdfPage);
    });
    elements.pdfZoomOut.addEventListener("click", () => {
      pdfFitToView = false;
      pdfZoom = Math.max(0.6, (pdfZoom || 1) - 0.2);
      renderPdfPage().catch((error) => {
        elements.pdfReaderStatus.textContent = `Unable to render this page: ${error.message}`;
      });
    });
    elements.pdfZoomIn.addEventListener("click", () => {
      pdfFitToView = false;
      pdfZoom = Math.min(2.5, (pdfZoom || 1) + 0.2);
      renderPdfPage().catch((error) => {
        elements.pdfReaderStatus.textContent = `Unable to render this page: ${error.message}`;
      });
    });
    elements.pdfFitPage.addEventListener("click", () => {
      pdfFitToView = true;
      renderPdfPage().catch((error) => {
        elements.pdfReaderStatus.textContent = `Unable to render this page: ${error.message}`;
      });
    });
    elements.pdfFullscreen.addEventListener("click", async () => {
      try {
        if (document.fullscreenElement) await document.exitFullscreen();
        else await elements.pdfReader.requestFullscreen();
      } catch (error) {
        elements.pdfReaderStatus.textContent = `Unable to change full-screen mode: ${error.message}`;
      }
    });
    document.addEventListener("fullscreenchange", () => {
      const label = document.fullscreenElement ? "Exit full screen" : "Open the reader full screen";
      elements.pdfFullscreen.setAttribute("aria-label", label);
      elements.pdfFullscreen.title = label;
      if (pdfDocument && mode === "study-material") {
        renderPdfPage().catch((error) => {
          elements.pdfReaderStatus.textContent = `Unable to render this page: ${error.message}`;
        });
      }
    });
    window.addEventListener("resize", () => {
      if (pdfDocument && mode === "study-material") {
        if (pdfFitToView) {
          renderPdfPage().catch((error) => {
            elements.pdfReaderStatus.textContent = `Unable to render this page: ${error.message}`;
          });
        }
      }
    });
    pdfBookModeViewport.addEventListener("change", () => {
      if (!pdfBookModeViewport.matches) setPdfBookMode(false);
    });

    await activateView(preferences.mode, { savePrevious: false });
  } catch (error) {
    showError(`Unable to load practice data: ${error.message}`);
  }
}

async function navigateTo(index) {
  if (index < 0 || index >= questions.length) return;
  currentIndex = index;
  if (mode === "mixed") {
    const loaded = await loadCurrentMixedQuestion();
    if (!loaded) return;
  } else {
    currentQuestionData = questions[currentIndex];
    renderQuestion();
  }
  if (mode !== "revision") {
    refreshScore();
    saveCurrentProgress();
  }
}

start();
