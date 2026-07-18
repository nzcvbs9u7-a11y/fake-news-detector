<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Fake News Detector</title>

  <!-- Google Fonts: Space Grotesk for display, Inter for body -->
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Inter:wght@400;500&display=swap" rel="stylesheet" />

  <style>
    /* ─── Design Tokens ──────────────────────────────────────────── */
    :root {
      --bg:         #0d0f14;       /* near-black background          */
      --surface:    #161a23;       /* card / panel surface           */
      --border:     #252b38;       /* subtle borders                 */
      --text:       #e8eaf0;       /* primary text                   */
      --muted:      #5a6278;       /* labels, secondary text         */
      --real:       #3ecf8e;       /* green  → Real news             */
      --fake:       #f0526a;       /* red    → Fake news             */
      --accent:     #6c8ef5;       /* blue   → neutral accent        */
      --accent-dim: #6c8ef518;
      --radius:     10px;
      --font-head:  'Space Grotesk', sans-serif;
      --font-body:  'Inter', sans-serif;
    }

    /* ─── Reset & Base ───────────────────────────────────────────── */
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    body {
      background: var(--bg);
      color: var(--text);
      font-family: var(--font-body);
      font-size: 15px;
      line-height: 1.6;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 48px 16px 80px;
    }

    /* ─── Header ─────────────────────────────────────────────────── */
    header {
      text-align: center;
      margin-bottom: 40px;
    }

    .eyebrow {
      font-family: var(--font-body);
      font-size: 11px;
      font-weight: 500;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: var(--muted);
      margin-bottom: 10px;
    }

    h1 {
      font-family: var(--font-head);
      font-size: clamp(28px, 5vw, 46px);
      font-weight: 700;
      letter-spacing: -0.02em;
      line-height: 1.1;
    }

    /* The "DETECTOR" word gets the signature treatment: split coloring */
    h1 span.real-word { color: var(--real); }
    h1 span.fake-word { color: var(--fake); }

    .subtitle {
      margin-top: 12px;
      color: var(--muted);
      font-size: 14px;
      max-width: 480px;
    }

    /* ─── Main Card ───────────────────────────────────────────────── */
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 28px;
      width: 100%;
      max-width: 680px;
    }

    /* ─── Textarea ────────────────────────────────────────────────── */
    label.field-label {
      display: block;
      font-size: 12px;
      font-weight: 500;
      color: var(--muted);
      letter-spacing: 0.06em;
      text-transform: uppercase;
      margin-bottom: 8px;
    }

    textarea {
      width: 100%;
      min-height: 180px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      color: var(--text);
      font-family: var(--font-body);
      font-size: 14px;
      padding: 14px 16px;
      resize: vertical;
      transition: border-color 0.15s;
      outline: none;
    }

    textarea::placeholder { color: var(--muted); }
    textarea:focus { border-color: var(--accent); }

    /* ─── Button ──────────────────────────────────────────────────── */
    .btn-row {
      display: flex;
      gap: 10px;
      margin-top: 14px;
    }

    button {
      font-family: var(--font-head);
      font-size: 14px;
      font-weight: 500;
      border: none;
      border-radius: var(--radius);
      cursor: pointer;
      transition: opacity 0.15s, transform 0.1s;
      padding: 11px 24px;
    }

    button:active { transform: scale(0.98); }

    #analyzeBtn {
      background: var(--accent);
      color: #fff;
      flex: 1;
    }

    #analyzeBtn:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }

    #clearBtn {
      background: var(--border);
      color: var(--muted);
      padding: 11px 18px;
    }

    /* ─── Status / Error Message ──────────────────────────────────── */
    #statusMsg {
      margin-top: 12px;
      font-size: 13px;
      color: var(--fake);
      min-height: 18px;
    }

    /* ─── Results Section ─────────────────────────────────────────── */
    #results {
      width: 100%;
      max-width: 680px;
      margin-top: 24px;
      display: none;          /* hidden until we have results */
    }

    /* Verdict banner */
    .verdict-banner {
      border-radius: var(--radius);
      padding: 18px 24px;
      display: flex;
      align-items: center;
      gap: 14px;
      margin-bottom: 20px;
      border: 1px solid;
    }

    .verdict-banner.real { border-color: var(--real); background: #3ecf8e12; }
    .verdict-banner.fake { border-color: var(--fake); background: #f0526a12; }

    .verdict-icon { font-size: 28px; line-height: 1; }

    .verdict-label {
      font-size: 11px;
      font-weight: 500;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      color: var(--muted);
    }

    .verdict-text {
      font-family: var(--font-head);
      font-size: 22px;
      font-weight: 700;
    }

    .verdict-banner.real .verdict-text { color: var(--real); }
    .verdict-banner.fake .verdict-text { color: var(--fake); }

    /* Model cards grid */
    .models-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
      gap: 12px;
      margin-bottom: 20px;
    }

    .model-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px;
    }

    .model-name {
      font-size: 11px;
      font-weight: 500;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: 0.08em;
      margin-bottom: 8px;
    }

    .model-prediction {
      font-family: var(--font-head);
      font-size: 20px;
      font-weight: 700;
      margin-bottom: 10px;
    }

    .model-prediction.real { color: var(--real); }
    .model-prediction.fake { color: var(--fake); }

    /* Confidence bar */
    .conf-label {
      font-size: 11px;
      color: var(--muted);
      margin-bottom: 4px;
    }

    .conf-bar-track {
      height: 6px;
      background: var(--border);
      border-radius: 99px;
      overflow: hidden;
      margin-bottom: 4px;
    }

    .conf-bar-fill {
      height: 100%;
      border-radius: 99px;
      transition: width 0.6s ease;
    }

    .conf-bar-fill.real { background: var(--real); }
    .conf-bar-fill.fake { background: var(--fake); }

    .conf-value {
      font-size: 12px;
      font-weight: 500;
    }

    /* Comparison table */
    .table-wrap {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }

    thead th {
      background: var(--border);
      padding: 10px 14px;
      text-align: left;
      font-size: 11px;
      font-weight: 500;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: 0.06em;
    }

    tbody tr:not(:last-child) { border-bottom: 1px solid var(--border); }

    tbody td { padding: 11px 14px; }

    .badge {
      display: inline-block;
      font-size: 11px;
      font-weight: 600;
      padding: 2px 10px;
      border-radius: 99px;
    }

    .badge.real { background: #3ecf8e22; color: var(--real); }
    .badge.fake { background: #f0526a22; color: var(--fake); }

    /* Loading spinner */
    .spinner {
      display: inline-block;
      width: 14px; height: 14px;
      border: 2px solid #fff4;
      border-top-color: #fff;
      border-radius: 50%;
      animation: spin 0.6s linear infinite;
      margin-right: 8px;
      vertical-align: middle;
    }

    @keyframes spin { to { transform: rotate(360deg); } }

    /* ─── Footer ──────────────────────────────────────────────────── */
    footer {
      margin-top: 48px;
      font-size: 12px;
      color: var(--muted);
      text-align: center;
    }
  </style>
</head>

<body>

  <!-- ── Header ── -->
  <header>
    <p class="eyebrow">AI Class Semester Project</p>
    <h1>
      <span class="real-word">Real</span> or <span class="fake-word">Fake</span><br>News Detector
    </h1>
    <p class="subtitle">
      Paste any article below. Three independent ML models will analyze it
      and vote on whether it's likely real or fabricated.
    </p>
  </header>

  <!-- ── Input Card ── -->
  <div class="card">
    <label class="field-label" for="articleInput">Article Text</label>
    <textarea
      id="articleInput"
      placeholder="Paste a news article or headline here…"
      spellcheck="false"
    ></textarea>

    <p id="statusMsg"></p>

    <div class="btn-row">
      <button id="clearBtn" onclick="clearAll()">Clear</button>
      <button id="analyzeBtn" onclick="analyze()">Analyze Article</button>
    </div>
  </div>

  <!-- ── Results (hidden until analysis) ── -->
  <section id="results">

    <!-- Majority-vote verdict banner -->
    <div id="verdictBanner" class="verdict-banner">
      <div class="verdict-icon" id="verdictIcon"></div>
      <div>
        <div class="verdict-label">Majority Verdict</div>
        <div class="verdict-text" id="verdictText"></div>
      </div>
    </div>

    <!-- Three model cards side by side -->
    <div class="models-grid" id="modelsGrid"></div>

    <!-- Detailed comparison table -->
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Model</th>
            <th>Prediction</th>
            <th>Confidence</th>
            <th>P(Real)</th>
            <th>P(Fake)</th>
          </tr>
        </thead>
        <tbody id="tableBody"></tbody>
      </table>
    </div>

  </section>

  <footer>
    Built with Flask · scikit-learn · Logistic Regression, Random Forest, Naive Bayes
  </footer>

  <!-- ── JavaScript ── -->
  <script>
    // ── analyze() ──────────────────────────────────────────────────────────
    // Called when the user clicks "Analyze Article".
    // Sends text to our Flask backend and renders the response.
    async function analyze() {
      const text = document.getElementById("articleInput").value.trim();
      const btn  = document.getElementById("analyzeBtn");
      const msg  = document.getElementById("statusMsg");

      // Client-side validation before hitting the API
      if (text.length < 20) {
        msg.textContent = "⚠ Please paste a longer piece of text (at least a sentence).";
        return;
      }

      msg.textContent = "";
      document.getElementById("results").style.display = "none";

      // Show a loading state on the button
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner"></span>Analyzing…';

      try {
        // POST to our /analyze endpoint (same origin)
        const response = await fetch("/analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text })
        });

        const data = await response.json();

        if (!response.ok) {
          msg.textContent = "⚠ " + (data.error || "Something went wrong.");
          return;
        }

        // Render the results from the API
        renderResults(data);

      } catch (err) {
        // Network or parse error
        msg.textContent = "⚠ Could not reach the server. Is Flask running?";
      } finally {
        btn.disabled = false;
        btn.textContent = "Analyze Article";
      }
    }

    // ── renderResults(data) ─────────────────────────────────────────────────
    // Takes the JSON response from /analyze and builds the UI.
    function renderResults(data) {
      const { results, verdict } = data;
      const isReal = verdict === "Real";

      // 1. Verdict banner
      const banner = document.getElementById("verdictBanner");
      banner.className = "verdict-banner " + verdict.toLowerCase();
      document.getElementById("verdictIcon").textContent = isReal ? "✅" : "🚨";
      document.getElementById("verdictText").textContent =
        isReal ? "Likely Real News" : "Likely Fake News";

      // 2. Model cards
      const grid = document.getElementById("modelsGrid");
      grid.innerHTML = results.map(r => {
        const cls = r.prediction.toLowerCase();
        return `
          <div class="model-card">
            <div class="model-name">${r.model}</div>
            <div class="model-prediction ${cls}">${r.prediction}</div>
            <div class="conf-label">Confidence</div>
            <div class="conf-bar-track">
              <div class="conf-bar-fill ${cls}" style="width:${r.confidence}%"></div>
            </div>
            <div class="conf-value" style="color:var(--${cls})">${r.confidence}%</div>
          </div>`;
      }).join("");

      // 3. Comparison table
      const tbody = document.getElementById("tableBody");
      tbody.innerHTML = results.map(r => {
        const cls = r.prediction.toLowerCase();
        return `
          <tr>
            <td>${r.model}</td>
            <td><span class="badge ${cls}">${r.prediction}</span></td>
            <td>${r.confidence}%</td>
            <td>${r.prob_real}%</td>
            <td>${r.prob_fake}%</td>
          </tr>`;
      }).join("");

      // Show the results section (was hidden)
      document.getElementById("results").style.display = "block";
      document.getElementById("results").scrollIntoView({ behavior: "smooth" });
    }

    // ── clearAll() ──────────────────────────────────────────────────────────
    function clearAll() {
      document.getElementById("articleInput").value = "";
      document.getElementById("results").style.display = "none";
      document.getElementById("statusMsg").textContent = "";
    }

    // Allow Ctrl+Enter to trigger analysis
    document.getElementById("articleInput").addEventListener("keydown", e => {
      if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) analyze();
    });
  </script>

</body>
</html>
