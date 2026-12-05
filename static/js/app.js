/* AI Final Year Project Selector - Frontend Application Logic */

(function () {
  "use strict";

  const state = {
    student: null,
    allRecommendations: [],
    displayedRecommendations: [],
    selectedCompareIds: new Set(),
    lastReportId: null,
  };

  function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showAlert(el, message) {
    if (!el) return;
    el.textContent = message;
    el.classList.remove("hidden");
  }

  function hideAlert(el) {
    if (!el) return;
    el.textContent = "";
    el.classList.add("hidden");
  }

  function initSelectorPage() {
    const studentForm = document.getElementById("studentForm");
    if (!studentForm) return;

    const sampleSelect = document.getElementById("sampleStudentSelect");
    const loadSampleBtn = document.getElementById("loadSampleBtn");
    const saveProfileBtn = document.getElementById("saveProfileBtn");
    const topNSelect = document.getElementById("topNSelect");
    const customTopNGroup = document.getElementById("customTopNGroup");
    const customTopNInput = document.getElementById("customTopN");

    const formErrorBox = document.getElementById("formErrorBox");
    const formSuccessBox = document.getElementById("formSuccessBox");
    const resultsErrorBox = document.getElementById("resultsErrorBox");
    const loadingIndicator = document.getElementById("loadingIndicator");
    const recommendationsList = document.getElementById("recommendationsList");
    const resultsSubtitle = document.getElementById("resultsSubtitle");

    const filterDomain = document.getElementById("filterDomain");
    const filterDifficulty = document.getElementById("filterDifficulty");
    const applyFiltersBtn = document.getElementById("applyFiltersBtn");

    const comparisonCard = document.getElementById("comparisonCard");
    const comparisonTableWrap = document.getElementById("comparisonTableWrap");
    const clearCompareBtn = document.getElementById("clearCompareBtn");

    const generateReportBtn = document.getElementById("generateReportBtn");
    const reportDownloadBar = document.getElementById("reportDownloadBar");
    const reportPreview = document.getElementById("reportPreview");

    const toggleAddProjectBtn = document.getElementById("toggleAddProjectBtn");
    const addProjectForm = document.getElementById("addProjectForm");
    const addProjectStatus = document.getElementById("addProjectStatus");

    const projectModal = document.getElementById("projectModal");
    const modalBackdrop = document.getElementById("modalBackdrop");
    const closeModalBtn = document.getElementById("closeModalBtn");
    const modalTitle = document.getElementById("modalTitle");
    const modalBody = document.getElementById("modalBody");

    // Quick-add skill/technology tags
    document.querySelectorAll(".quick-tags .tag-add").forEach((btn) => {
      btn.addEventListener("click", () => {
        const container = btn.closest(".quick-tags");
        const input = document.getElementById(container.dataset.target);
        if (!input) return;
        const val = btn.dataset.value;
        const current = input.value
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean);
        if (!current.some((item) => item.toLowerCase() === val.toLowerCase())) {
          current.push(val);
          input.value = current.join(", ");
        }
      });
    });

    // Top-N custom count visibility
    topNSelect.addEventListener("change", () => {
      if (topNSelect.value === "custom") {
        customTopNGroup.classList.remove("hidden");
      } else {
        customTopNGroup.classList.add("hidden");
      }
    });

    function getTopNValue() {
      if (topNSelect.value === "custom") {
        const parsed = parseInt(customTopNInput.value, 10);
        return Number.isNaN(parsed) || parsed < 1 ? 5 : parsed;
      }
      return parseInt(topNSelect.value, 10) || 5;
    }

    function collectStudentPayload() {
      const domainCheckboxes = document.querySelectorAll(
        '#domainCheckboxes input[name="domain_interest"]:checked'
      );
      const selectedDomains = Array.from(domainCheckboxes).map((cb) => cb.value);

      return {
        student_id: document.getElementById("studentId").value.trim(),
        name: document.getElementById("studentName").value.trim(),
        department: document.getElementById("department").value.trim(),
        academic_year: document.getElementById("academicYear").value,
        domain_interest: selectedDomains,
        technical_skills: document.getElementById("technicalSkills").value.trim(),
        preferred_technologies: document.getElementById("preferredTechnologies").value.trim(),
        personal_interests: document.getElementById("personalInterests").value.trim(),
        experience_level: document.getElementById("experienceLevel").value,
      };
    }

    function validateFormPayload(payload) {
      if (!payload.student_id) return "Please enter a Student ID (e.g., DAS015103).";
      if (!payload.name || payload.name.length < 2) {
        return "Please enter the student's full name (at least 2 characters).";
      }
      if (!payload.department) return "Please enter your academic department.";
      const hasPreferences =
        payload.domain_interest.length > 0 ||
        payload.technical_skills.length > 0 ||
        payload.preferred_technologies.length > 0 ||
        payload.personal_interests.length > 0;
      if (!hasPreferences) {
        return "Please select at least one domain interest or enter your technical skills/interests.";
      }
      return null;
    }

    function populateForm(student) {
      document.getElementById("studentId").value = student.student_id || "";
      document.getElementById("studentName").value = student.name || "";
      document.getElementById("department").value = student.department || "";
      if (student.academic_year) {
        document.getElementById("academicYear").value = student.academic_year;
      }
      if (student.experience_level) {
        document.getElementById("experienceLevel").value = student.experience_level;
      }

      const domainsLower = (student.domain_interest || []).map((d) => d.toLowerCase());
      document
        .querySelectorAll('#domainCheckboxes input[name="domain_interest"]')
        .forEach((cb) => {
          cb.checked = domainsLower.includes(cb.value.toLowerCase());
        });

      document.getElementById("technicalSkills").value = (
        student.technical_skills || []
      ).join(", ");
      document.getElementById("preferredTechnologies").value = (
        student.preferred_technologies || []
      ).join(", ");
      document.getElementById("personalInterests").value =
        student.personal_interests || "";
    }

    // Load sample student
    loadSampleBtn.addEventListener("click", async () => {
      hideAlert(formErrorBox);
      hideAlert(formSuccessBox);
      const selectedId = sampleSelect.value;
      if (!selectedId) {
        showAlert(formErrorBox, "Choose a saved student from the dropdown first.");
        return;
      }

      try {
        const res = await fetch(`/api/student/${encodeURIComponent(selectedId)}`);
        const data = await res.json();
        if (!res.ok) {
          showAlert(formErrorBox, data.error || "Unable to load student profile.");
          return;
        }
        populateForm(data.student);
        state.student = data.student;
        document.getElementById("kpiStudentName").textContent = data.student.name;
        showAlert(formSuccessBox, `Loaded profile for ${data.student.name} (${data.student.student_id}).`);
      } catch (err) {
        showAlert(formErrorBox, "Network error while loading student profile.");
      }
    });

    // Save profile
    saveProfileBtn.addEventListener("click", async () => {
      hideAlert(formErrorBox);
      hideAlert(formSuccessBox);
      const payload = collectStudentPayload();
      const validationError = validateFormPayload(payload);
      if (validationError) {
        showAlert(formErrorBox, validationError);
        return;
      }

      try {
        const res = await fetch("/api/student", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok) {
          showAlert(formErrorBox, data.error || "Failed to save student profile.");
          return;
        }
        state.student = data.student;
        document.getElementById("kpiStudentName").textContent = data.student.name;
        showAlert(formSuccessBox, `Profile saved for ${data.student.name} (${data.student.student_id}).`);
      } catch (err) {
        showAlert(formErrorBox, "Unable to reach the server to save profile.");
      }
    });

    function updateKPIs(student, recs) {
      if (student) {
        document.getElementById("kpiStudentName").textContent = student.name;
      }
      document.getElementById("kpiRecommendedCount").textContent = String(recs.length);
      if (recs.length > 0) {
        const top = recs[0];
        document.getElementById("kpiHighestMatch").textContent = `${top.title} (${top.matching_percentage}%)`;
      } else {
        document.getElementById("kpiHighestMatch").textContent = "—";
      }
    }

    function renderRecommendations(recs) {
      state.displayedRecommendations = recs;
      hideAlert(resultsErrorBox);

      if (!recs || recs.length === 0) {
        recommendationsList.innerHTML =
          '<div class="empty-state"><p>No projects matched your current filter selection. Try selecting <strong>All Domains</strong> or <strong>All Difficulties</strong>.</p></div>';
        generateReportBtn.disabled = true;
        return;
      }

      generateReportBtn.disabled = false;

      recommendationsList.innerHTML = recs
        .map((rec, index) => {
          const rank = rec.rank || index + 1;
          const diffClass = `badge-${escapeHtml(String(rec.difficulty || "intermediate").toLowerCase())}`;
          const isChecked = state.selectedCompareIds.has(rec.project_id) ? "checked" : "";
          const techHtml = (rec.technology_stack || [])
            .map((t) => `<span class="tech-pill">${escapeHtml(t)}</span>`)
            .join("");
          const kwHtml = (rec.matched_keywords || [])
            .map((kw) => `<span class="keyword-pill">match: ${escapeHtml(kw)}</span>`)
            .join("");

          return `
            <article class="rec-card" data-project-id="${escapeHtml(rec.project_id)}">
              <div class="rec-top">
                <div class="rec-title-wrap">
                  <span class="rank-pill">#${rank}</span>
                  <h3 class="rec-title">${escapeHtml(rec.title)}</h3>
                  <span class="rec-id">${escapeHtml(rec.project_id)}</span>
                </div>
                <div class="rec-score-box">
                  <span class="score-percent">${Number(rec.matching_percentage).toFixed(2)}% Match</span>
                  <span class="score-raw">Cosine Similarity: ${Number(rec.similarity_score).toFixed(4)}</span>
                </div>
              </div>
              <div class="progress-track">
                <div class="progress-fill" style="width: ${Math.min(100, Math.max(4, Number(rec.matching_percentage)))}%"></div>
              </div>
              <div class="rec-meta">
                <span class="badge badge-domain">${escapeHtml(rec.domain)}</span>
                <span class="badge ${diffClass}">${escapeHtml(rec.difficulty)}</span>
                <span>Duration: <strong>${escapeHtml(rec.estimated_duration)}</strong></span>
              </div>
              <p class="rec-desc">${escapeHtml(rec.description)}</p>
              <div class="tech-list">${techHtml}${kwHtml}</div>
              <div class="rec-actions">
                <label class="compare-label">
                  <input type="checkbox" class="compare-checkbox" value="${escapeHtml(rec.project_id)}" ${isChecked} />
                  Compare
                </label>
                <div style="display:flex; gap:8px;">
                  <button type="button" class="btn btn-secondary btn-sm view-details-btn" data-id="${escapeHtml(rec.project_id)}">View Details</button>
                  <a href="/project/${encodeURIComponent(rec.project_id)}" class="btn btn-secondary btn-sm">Full Page</a>
                </div>
              </div>
            </article>
          `;
        })
        .join("");

      // Attach listeners for Details and Compare checkboxes
      recommendationsList.querySelectorAll(".view-details-btn").forEach((btn) => {
        btn.addEventListener("click", () => openProjectModal(btn.dataset.id));
      });

      recommendationsList.querySelectorAll(".compare-checkbox").forEach((cb) => {
        cb.addEventListener("change", () => {
          if (cb.checked) {
            state.selectedCompareIds.add(cb.value);
          } else {
            state.selectedCompareIds.delete(cb.value);
          }
          renderComparisonTable();
        });
      });
    }

    function renderComparisonTable() {
      const selected = state.allRecommendations.filter((rec) =>
        state.selectedCompareIds.has(rec.project_id)
      );
      if (selected.length < 2) {
        comparisonCard.classList.add("hidden");
        comparisonTableWrap.innerHTML = "";
        return;
      }

      comparisonCard.classList.remove("hidden");
      const headers = selected
        .map((p) => `<th>${escapeHtml(p.title)} <br/><small>(${escapeHtml(p.project_id)})</small></th>`)
        .join("");

      comparisonTableWrap.innerHTML = `
        <table class="data-table">
          <thead>
            <tr>
              <th>Attribute</th>
              ${headers}
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Domain</strong></td>
              ${selected.map((p) => `<td>${escapeHtml(p.domain)}</td>`).join("")}
            </tr>
            <tr>
              <td><strong>Difficulty</strong></td>
              ${selected.map((p) => `<td>${escapeHtml(p.difficulty)}</td>`).join("")}
            </tr>
            <tr>
              <td><strong>Estimated Duration</strong></td>
              ${selected.map((p) => `<td>${escapeHtml(p.estimated_duration)}</td>`).join("")}
            </tr>
            <tr>
              <td><strong>Similarity Score</strong></td>
              ${selected.map((p) => `<td>${Number(p.similarity_score).toFixed(4)} (${Number(p.matching_percentage).toFixed(2)}%)</td>`).join("")}
            </tr>
            <tr>
              <td><strong>Technology Stack</strong></td>
              ${selected.map((p) => `<td>${escapeHtml((p.technology_stack || []).join(", "))}</td>`).join("")}
            </tr>
          </tbody>
        </table>
      `;
    }

    clearCompareBtn.addEventListener("click", () => {
      state.selectedCompareIds.clear();
      recommendationsList
        .querySelectorAll(".compare-checkbox")
        .forEach((cb) => (cb.checked = false));
      renderComparisonTable();
    });

    async function openProjectModal(projectId) {
      const localMatch = state.allRecommendations.find((r) => r.project_id === projectId);
      try {
        const studentParam = state.student?.student_id
          ? `?student_id=${encodeURIComponent(state.student.student_id)}`
          : "";
        const res = await fetch(`/api/project/${encodeURIComponent(projectId)}${studentParam}`);
        const data = await res.json();
        const project = res.ok ? data.project : localMatch;
        if (!project) return;

        const scoreValue =
          project.similarity_score !== undefined
            ? project.similarity_score
            : localMatch?.similarity_score;
        const pctValue =
          project.matching_percentage !== undefined
            ? project.matching_percentage
            : localMatch?.matching_percentage;

        modalTitle.textContent = `${project.title} (${project.project_id})`;
        modalBody.innerHTML = `
          <div class="detail-meta-grid">
            <div><span class="meta-label">Domain</span><strong>${escapeHtml(project.domain)}</strong></div>
            <div><span class="meta-label">Difficulty</span><strong>${escapeHtml(project.difficulty)}</strong></div>
            <div><span class="meta-label">Estimated Duration</span><strong>${escapeHtml(project.estimated_duration)}</strong></div>
            ${
              scoreValue !== undefined
                ? `<div><span class="meta-label">Similarity Score</span><strong>${Number(scoreValue).toFixed(4)} (${Number(pctValue).toFixed(2)}%)</strong></div>`
                : ""
            }
          </div>
          <div class="detail-section">
            <h3>Project Description</h3>
            <p>${escapeHtml(project.description)}</p>
          </div>
          <div class="detail-section">
            <h3>Required Technologies</h3>
            <div class="tech-list">${(project.technology_stack || [])
              .map((t) => `<span class="tech-pill">${escapeHtml(t)}</span>`)
              .join("")}</div>
          </div>
        `;
        projectModal.classList.remove("hidden");
      } catch (err) {
        if (localMatch) {
          modalTitle.textContent = localMatch.title;
          modalBody.innerHTML = `<p>${escapeHtml(localMatch.description)}</p>`;
          projectModal.classList.remove("hidden");
        }
      }
    }

    function closeModal() {
      projectModal.classList.add("hidden");
    }

    closeModalBtn.addEventListener("click", closeModal);
    modalBackdrop.addEventListener("click", closeModal);

    // Generate Recommendations
    studentForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      hideAlert(formErrorBox);
      hideAlert(formSuccessBox);
      hideAlert(resultsErrorBox);

      const payload = collectStudentPayload();
      const validationError = validateFormPayload(payload);
      if (validationError) {
        showAlert(formErrorBox, validationError);
        return;
      }

      const topN = getTopNValue();
      const domain = filterDomain.value;
      const difficulty = filterDifficulty.value;

      loadingIndicator.classList.remove("hidden");

      try {
        const res = await fetch("/api/recommend", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            student: payload,
            top_n: topN,
            domain: domain,
            difficulty: difficulty,
          }),
        });
        const data = await res.json();
        loadingIndicator.classList.add("hidden");

        if (!res.ok) {
          showAlert(formErrorBox, data.error || "Recommendation failed.");
          return;
        }

        state.student = data.student;
        state.allRecommendations = data.recommendations || [];
        state.selectedCompareIds.clear();
        renderComparisonTable();

        resultsSubtitle.textContent = `Showing Top ${data.count} matches for ${data.student.name} using TF-IDF & Cosine Similarity.`;
        updateKPIs(data.student, state.allRecommendations);
        renderRecommendations(state.allRecommendations);

        // Reset previous report preview until regenerated
        reportPreview.classList.add("hidden");
        reportDownloadBar.classList.add("hidden");
      } catch (err) {
        loadingIndicator.classList.add("hidden");
        showAlert(resultsErrorBox, "Network error while generating recommendations.");
      }
    });

    // Apply domain & difficulty filters via /api/filter
    applyFiltersBtn.addEventListener("click", async () => {
      hideAlert(resultsErrorBox);
      if (!state.student) {
        showAlert(resultsErrorBox, "Generate recommendations for a student profile first before filtering.");
        return;
      }

      try {
        const res = await fetch("/api/filter", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            student: state.student,
            top_n: getTopNValue(),
            domain: filterDomain.value,
            difficulty: filterDifficulty.value,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          showAlert(resultsErrorBox, data.error || "Filter request failed.");
          return;
        }
        state.allRecommendations = data.projects || [];
        updateKPIs(state.student, state.allRecommendations);
        renderRecommendations(state.allRecommendations);
        resultsSubtitle.textContent = `Filtered (${filterDomain.value} / ${filterDifficulty.value}): ${data.count} recommendation(s).`;
      } catch (err) {
        showAlert(resultsErrorBox, "Error communicating with /api/filter.");
      }
    });

    // Generate & preview report
    generateReportBtn.addEventListener("click", async () => {
      if (!state.student || state.displayedRecommendations.length === 0) return;
      hideAlert(resultsErrorBox);

      try {
        const res = await fetch("/api/report", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            student: state.student,
            recommendations: state.displayedRecommendations,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          showAlert(resultsErrorBox, data.error || "Failed to generate report.");
          return;
        }

        const report = data.report;
        state.lastReportId = report.report_id;

        reportPreview.textContent = report.text_summary;
        reportPreview.classList.remove("hidden");
        reportDownloadBar.classList.remove("hidden");

        const encodedId = encodeURIComponent(report.report_id);
        document.getElementById("dlPdf").href = `/api/report/download?report_id=${encodedId}&format=pdf`;
        document.getElementById("dlCsv").href = `/api/report/download?report_id=${encodedId}&format=csv`;
        document.getElementById("dlJson").href = `/api/report/download?report_id=${encodedId}&format=json`;
        document.getElementById("dlTxt").href = `/api/report/download?report_id=${encodedId}&format=txt`;
      } catch (err) {
        showAlert(resultsErrorBox, "Network error while generating report.");
      }
    });

    // Toggle and handle Add New Project
    toggleAddProjectBtn.addEventListener("click", () => {
      addProjectForm.classList.toggle("hidden");
    });

    addProjectForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      hideAlert(addProjectStatus);
      addProjectStatus.className = "alert hidden";

      const payload = {
        title: document.getElementById("newProjTitle").value.trim(),
        domain: document.getElementById("newProjDomain").value.trim(),
        difficulty: document.getElementById("newProjDifficulty").value,
        estimated_duration: document.getElementById("newProjDuration").value.trim(),
        technology_stack: document.getElementById("newProjTech").value.trim(),
        description: document.getElementById("newProjDesc").value.trim(),
      };

      try {
        const res = await fetch("/api/projects", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok) {
          addProjectStatus.className = "alert alert-error";
          showAlert(addProjectStatus, data.error || "Unable to add project.");
          return;
        }
        addProjectStatus.className = "alert alert-success";
        showAlert(
          addProjectStatus,
          `Added project '${data.project.title}' (${data.project.project_id}) to database!`
        );
        addProjectForm.reset();
        const totalEl = document.getElementById("kpiTotalProjects");
        totalEl.textContent = String((parseInt(totalEl.textContent, 10) || 0) + 1);
      } catch (err) {
        addProjectStatus.className = "alert alert-error";
        showAlert(addProjectStatus, "Network error while saving project.");
      }
    });
  }

  document.addEventListener("DOMContentLoaded", initSelectorPage);
})();
