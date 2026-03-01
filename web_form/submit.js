// API base URL — same origin as this page (FastAPI serves both /form and /api)
const API_BASE = window.location.origin;

const form = document.getElementById("contextForm");
const submitBtn = document.getElementById("submitBtn");
const statusEl = document.getElementById("status");

// Pre-populate form from current context on page load
window.addEventListener("DOMContentLoaded", async () => {
  try {
    const res = await fetch(`${API_BASE}/api/get-context`);
    if (!res.ok) return;
    const ctx = await res.json();
    if (!ctx) return;

    setValue("learning_goals", ctx.learning_goals);
    setValue("project_context", ctx.project_context);
    setValue("time_availability", ctx.time_availability);
    setValue("digest_format", ctx.digest_format);

    const methodology = ctx.learning_methodology || {};
    setValue("learning_style", methodology.learning_style);
    setValue("depth_preference", methodology.depth_preference);

    const skills = ctx.skill_levels || {};
    for (const [skill, level] of Object.entries(skills)) {
      const el = document.querySelector(`[data-skill="${skill}"]`);
      if (el) el.value = level;
    }
  } catch (e) {
    // Silently ignore pre-population failures
  }
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  submitBtn.disabled = true;
  submitBtn.textContent = "Saving…";
  statusEl.className = "";
  statusEl.style.display = "none";

  // Collect skill levels
  const skillLevels = {};
  document.querySelectorAll("[data-skill]").forEach((el) => {
    if (el.value) skillLevels[el.dataset.skill] = el.value;
  });

  const payload = {
    learning_goals: getValue("learning_goals"),
    project_context: getValue("project_context"),
    time_availability: getValue("time_availability"),
    digest_format: getValue("digest_format"),
    learning_methodology: {
      learning_style: getValue("learning_style"),
      depth_preference: getValue("depth_preference"),
    },
    skill_levels: skillLevels,
  };

  try {
    const res = await fetch(`${API_BASE}/api/update-context`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (res.ok && data.success) {
      showStatus("success", "✓ Learning Context saved! Tomorrow's digest will reflect your changes.");
    } else {
      showStatus("error", `Error: ${data.error || "Unknown error. Please try again."}`);
    }
  } catch (err) {
    showStatus("error", "Network error. Please check your connection and try again.");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Save Learning Context";
  }
});

function getValue(id) {
  const el = document.getElementById(id);
  return el ? el.value.trim() : "";
}

function setValue(id, value) {
  const el = document.getElementById(id);
  if (el && value != null) el.value = value;
}

function showStatus(type, message) {
  statusEl.className = type;
  statusEl.textContent = message;
  statusEl.scrollIntoView({ behavior: "smooth", block: "nearest" });
}
