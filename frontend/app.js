const API_BASE = localStorage.getItem("PEBLO_API_BASE") || "http://localhost:8000";

function writeToBox(id, value) {
  const el = document.getElementById(id);
  if (el) {
    el.textContent = typeof value === "string" ? value : JSON.stringify(value, null, 2);
  }
}

async function callApi(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.detail || "API request failed");
  }
  return payload;
}

function initHomePage() {
  const ingestForm = document.getElementById("ingest-form");
  const generateBtn = document.getElementById("generate-btn");
  const startBtn = document.getElementById("start-btn");

  if (ingestForm) {
    ingestForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        const fileInput = document.getElementById("pdf-file");
        const grade = document.getElementById("grade").value.trim();
        const subject = document.getElementById("subject").value.trim();
        const file = fileInput.files[0];
        if (!file) {
          writeToBox("status", "Please select a PDF before uploading.");
          return;
        }

        const formData = new FormData();
        formData.append("file", file);
        formData.append("grade", grade || "unknown");
        formData.append("subject", subject || "general");

        const data = await callApi("/ingest", { method: "POST", body: formData });
        localStorage.setItem("PEBLO_SOURCE_ID", String(data.source_id));
        writeToBox(
          "status",
          `PDF uploaded successfully.\nSource ID: ${data.source_id}\nChunks created: ${data.chunks_created}`
        );
      } catch (error) {
        writeToBox("status", `Ingest error: ${error.message}`);
      }
    });
  }

  if (generateBtn) {
    generateBtn.addEventListener("click", async () => {
      try {
        const sourceId = localStorage.getItem("PEBLO_SOURCE_ID");
        if (!sourceId) {
          writeToBox("status", "Upload a PDF first, then generate questions.");
          return;
        }

        const payload = {
          source_id: Number(sourceId),
          max_chunks: 5
        };

        const data = await callApi("/generate-quiz", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });

        writeToBox(
          "status",
          `Questions generated successfully.\nGenerated count: ${data.generated_count}`
        );
      } catch (error) {
        writeToBox("status", `Generate error: ${error.message}`);
      }
    });
  }

  if (startBtn) {
    startBtn.addEventListener("click", () => {
      const topic = document.getElementById("topic-filter").value.trim();
      const difficulty = document.getElementById("difficulty-filter").value;
      const query = new URLSearchParams();
      if (topic) query.set("topic", topic);
      if (difficulty) query.set("difficulty", difficulty);
      window.location.href = `/frontend/quiz.html?${query.toString()}`;
    });
  }
}

function initQuizPage() {
  let currentQuestion = null;
  const params = new URLSearchParams(window.location.search);
  const topic = params.get("topic") || "";
  let difficulty = params.get("difficulty") || "medium";

  const questionText = document.getElementById("question-text");
  const optionsBox = document.getElementById("options");
  const metaBox = document.getElementById("meta");

  function renderQuestion(question) {
    currentQuestion = question;
    questionText.textContent = question.question;
    metaBox.textContent = `Question ID: ${question.question_id} | Topic: ${question.topic || "General"} | Difficulty: ${question.difficulty}`;
    optionsBox.innerHTML = "";

    if ((question.options || []).length > 0) {
      question.options.forEach((option) => {
        const wrapper = document.createElement("label");
        wrapper.className = "option";
        wrapper.innerHTML = `<input type="radio" name="quiz-option" value="${option}" /> ${option}`;
        optionsBox.appendChild(wrapper);
      });
    } else {
      optionsBox.innerHTML = `<input id="fill-answer" type="text" placeholder="Type your answer" />`;
    }
  }

  async function loadQuestion() {
    try {
      const query = new URLSearchParams();
      query.set("limit", "1");
      if (topic) query.set("topic", topic);
      if (difficulty) query.set("difficulty", difficulty);

      const data = await callApi(`/quiz?${query.toString()}`);
      if (!data.items || data.items.length === 0) {
        writeToBox("result", `No questions found for topic="${topic || "any"}" and difficulty="${difficulty}".`);
        return;
      }
      renderQuestion(data.items[0]);
      writeToBox("result", "Question loaded.");
    } catch (error) {
      writeToBox("result", `Load error: ${error.message}`);
    }
  }

  async function submitCurrentAnswer() {
    if (!currentQuestion) {
      writeToBox("result", "Load a question first.");
      return;
    }
    const studentId = (document.getElementById("student-id").value || "S001").trim();

    let selectedAnswer = "";
    const selectedRadio = document.querySelector('input[name="quiz-option"]:checked');
    if (selectedRadio) {
      selectedAnswer = selectedRadio.value;
    } else {
      const fillAnswer = document.getElementById("fill-answer");
      selectedAnswer = fillAnswer ? fillAnswer.value.trim() : "";
    }

    if (!selectedAnswer) {
      writeToBox("result", "Select or enter an answer first.");
      return;
    }

    try {
      const data = await callApi("/submit-answer", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          student_id: studentId,
          question_id: currentQuestion.question_id,
          selected_answer: selectedAnswer
        })
      });
      difficulty = data.next_difficulty;
      writeToBox("result", {
        result: data.correct ? "Correct" : "Incorrect",
        next_difficulty: data.next_difficulty
      });
      await loadQuestion();
    } catch (error) {
      writeToBox("result", `Submit error: ${error.message}`);
    }
  }

  const nextBtn = document.getElementById("next-btn");
  if (nextBtn) nextBtn.addEventListener("click", loadQuestion);

  const submitBtn = document.getElementById("submit-btn");
  if (submitBtn) submitBtn.addEventListener("click", submitCurrentAnswer);
}

const page = document.body.dataset.page;
if (page === "home") {
  initHomePage();
}
if (page === "quiz") {
  initQuizPage();
}
