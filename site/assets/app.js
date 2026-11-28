const ranges = {
  "1-30": [1, 30],
  "91-150": [91, 150],
};
const groups = {
  "1-30": "Pedagogy",
  "91-150": "Fine Arts",
};
const letters = ["A", "B", "C", "D", "E", "F"];

const elements = {
  status: document.querySelector("#status"),
  practice: document.querySelector("#practice"),
  paper: document.querySelector("#paper-select"),
  range: document.querySelector("#range-select"),
  language: document.querySelector("#language-select"),
  notice: document.querySelector("#key-notice"),
  score: document.querySelector("#score"),
  progressCopy: document.querySelector("#progress-copy"),
  progressBar: document.querySelector("#progress-bar"),
  nav: document.querySelector("#question-nav"),
  questionLabel: document.querySelector("#question-label"),
  group: document.querySelector("#group-label"),
  subject: document.querySelector("#subject-label"),
  question: document.querySelector("#question-text"),
  selectionHint: document.querySelector("#selection-hint"),
  passage: document.querySelector("#passage"),
  options: document.querySelector("#options"),
  feedback: document.querySelector("#feedback"),
  previous: document.querySelector("#previous-button"),
  next: document.querySelector("#next-button"),
  check: document.querySelector("#check-button"),
};

let papers = [];
let currentPaper;
let questions = [];
let answers = new Map();
let currentIndex = 0;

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

function selectedQuestion() {
  return questions[currentIndex];
}

function answerFor(number) {
  return answers.get(number);
}

function isCorrect(answer, selected) {
  if (answer?.option == null) return null;
  const expected = (Array.isArray(answer.option) ? answer.option : [answer.option])
    .map(Number)
    .sort((a, b) => a - b);
  const actual = [...selected].sort((a, b) => a - b);
  return expected.length === actual.length && expected.every((option, index) => option === actual[index]);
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
  const fragment = document.createDocumentFragment();
  questions.forEach((question, index) => {
    const button = document.createElement("button");
    const state = answerFor(question.number);
    button.type = "button";
    button.className = "question-jump";
    if (index === currentIndex) button.classList.add("current");
    if (state?.checked) button.classList.add(state.correct ? "correct" : "incorrect");
    button.textContent = String(question.number);
    button.setAttribute("aria-label", `Go to question ${question.number}${state?.checked ? (state.correct ? ", correct" : ", incorrect") : ""}`);
    button.setAttribute("aria-current", index === currentIndex ? "true" : "false");
    button.addEventListener("click", () => {
      currentIndex = index;
      renderQuestion();
    });
    fragment.append(button);
  });
  elements.nav.replaceChildren(fragment);
}

function renderQuestion() {
  const question = selectedQuestion();
  if (!question) return;
  const language = elements.language.value;
  const content = question[language] || question[language === "english" ? "hindi" : "english"];
  const languageFallback = !question[language];
  const state = answerFor(question.number);
  const answerEntry = currentPaper.answerMap.get(question.number);
  const correctOptions = Array.isArray(answerEntry?.option)
    ? answerEntry.option.map(Number)
    : answerEntry?.option == null ? [] : [Number(answerEntry.option)];
  const multipleCorrect = Array.isArray(answerEntry?.option);

  elements.questionLabel.textContent = `Question ${question.number}`;
  elements.subject.textContent = question.subject || "";
  elements.question.textContent = content?.question || "Question text is not available in this language.";
  if (languageFallback) elements.question.textContent += " (shown in the other available language)";
  elements.selectionHint.textContent = multipleCorrect
    ? (language === "hindi" ? "सभी सही उत्तर चुनें।" : "Select all correct answers.")
    : "";
  elements.selectionHint.hidden = !multipleCorrect;
  elements.passage.textContent = content?.passage || "";
  elements.passage.hidden = !content?.passage;

  const options = content?.options || [];
  const fragment = document.createDocumentFragment();
  options.forEach((option, index) => {
    const button = document.createElement("button");
    const letter = document.createElement("span");
    const text = document.createElement("span");
    const optionNumber = index + 1;
    button.type = "button";
    button.className = "option-button";
    letter.className = "option-letter";
    letter.textContent = letters[index] || String(optionNumber);
    text.textContent = option ?? "Option text unavailable";
    button.append(letter, text);
    if (state?.selected?.includes(optionNumber)) button.classList.add("selected");
    if (state?.checked && correctOptions.includes(optionNumber)) button.classList.add("is-correct");
    if (state?.checked && state.selected.includes(optionNumber) && state.correct === false && !correctOptions.includes(optionNumber)) button.classList.add("is-wrong");
    button.disabled = Boolean(state?.checked);
    if (multipleCorrect) button.setAttribute("aria-pressed", String(Boolean(state?.selected?.includes(optionNumber))));
    button.addEventListener("click", () => {
      if (state?.checked) return;
      const selected = state?.selected || [];
      const nextSelected = multipleCorrect
        ? selected.includes(optionNumber)
          ? selected.filter((number) => number !== optionNumber)
          : [...selected, optionNumber]
        : [optionNumber];
      answers.set(question.number, { selected: nextSelected, checked: false, correct: false });
      renderQuestion();
      refreshScore();
    });
    fragment.append(button);
  });
  elements.options.replaceChildren(fragment);

  elements.feedback.hidden = !state?.checked;
  const feedbackClass = state?.correct === null
    ? "unscored"
    : state?.correct ? "correct" : "incorrect";
  elements.feedback.className = `feedback mt-3 ${feedbackClass}`;
  if (state?.checked) {
    const correctText = correctOptions.length
      ? `Correct answer${multipleCorrect ? "s" : ""}: ${correctOptions.map((option) => letters[option - 1] || option).join(" / ")}.`
      : "The answer key does not specify an option.";
    const note = answerEntry?.note ? ` ${answerEntry.note}` : "";
    elements.feedback.textContent = state.correct === null
      ? `Unscored. ${correctText}${note}`
      : `${state.correct ? "Correct!" : "Not quite."} ${correctText}${note}`;
  }
  elements.check.disabled = !state || !state.selected.length || state.checked;
  elements.previous.disabled = currentIndex === 0;
  elements.next.disabled = currentIndex === questions.length - 1;
  renderNavigation();
}

async function selectPaper(id) {
  const paperInfo = papers.find((entry) => entry.id === id);
  if (!paperInfo) return;
  elements.status.className = "alert alert-info";
  elements.status.textContent = "Loading this question paper…";
  elements.status.hidden = false;
  elements.practice.hidden = true;
  try {
    const [paper, key] = await Promise.all([
      loadJson(paperInfo.questionPaper),
      loadJson(paperInfo.answerKey),
    ]);
    const answerMap = new Map((key.answers || []).map((entry) => [Number(entry.number), entry]));
    currentPaper = { ...paperInfo, paper, key, answerMap };
    elements.notice.textContent = key.answer_source
      ? `Answer key source: ${key.answer_source}`
      : "Check the answer key against an official source.";
    elements.notice.hidden = !key.answer_source;
    updateRange();
    elements.status.hidden = true;
    elements.practice.hidden = false;
  } catch (error) {
    showError(`Unable to load this paper: ${error.message}`);
  }
}

function updateRange() {
  if (!currentPaper) return;
  const range = elements.range.value;
  const [start, end] = ranges[range];
  elements.group.textContent = `${groups[range]} · Questions ${start}–${end}`;
  questions = (currentPaper.paper.questions || [])
    .filter((question) => question.number >= start && question.number <= end)
    .sort((a, b) => a.number - b.number);
  answers = new Map();
  currentIndex = 0;
  if (!questions.length) {
    showError(`No questions from ${start} to ${end} were found in this paper.`);
    return;
  }
  renderQuestion();
  refreshScore();
}

async function start() {
  try {
    const manifest = await loadJson("manifest.json");
    papers = manifest.filter((entry) =>
      typeof entry.id === "string" &&
      typeof entry.questionPaper === "string" &&
      typeof entry.answerKey === "string"
    );
    if (!papers.length) throw new Error("No matching question-paper and answer-key JSON pairs are available.");
    elements.paper.replaceChildren(...papers.map((entry) => {
      const option = document.createElement("option");
      option.value = entry.id;
      const [, year, level, set] = entry.id.match(/^(\d{4})-(\d+)-(.+)$/) || [];
      option.textContent = year ? `${year} · Level ${level} · Set ${set}` : entry.id;
      return option;
    }));
    elements.paper.disabled = false;
    elements.paper.addEventListener("change", () => selectPaper(elements.paper.value));
    elements.range.addEventListener("change", updateRange);
    elements.language.addEventListener("change", renderQuestion);
    elements.check.addEventListener("click", () => {
      const question = selectedQuestion();
      const state = answerFor(question.number);
      if (!state || state.checked) return;
      const entry = currentPaper.answerMap.get(question.number);
      answers.set(question.number, {
        ...state,
        checked: true,
        correct: isCorrect(entry, state.selected),
      });
      renderQuestion();
      refreshScore();
    });
    elements.previous.addEventListener("click", () => {
      if (currentIndex > 0) currentIndex -= 1;
      renderQuestion();
    });
    elements.next.addEventListener("click", () => {
      if (currentIndex < questions.length - 1) currentIndex += 1;
      renderQuestion();
    });
    await selectPaper(papers[0].id);
  } catch (error) {
    showError(`Unable to load practice data: ${error.message}`);
  }
}

start();
