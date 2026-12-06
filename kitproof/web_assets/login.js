"use strict";
const $ = (id) => document.getElementById(id);
let mode = new URLSearchParams(location.search).get("mode") === "signup" ? "signup" : "signin";

function setMode(next) {
  mode = next;
  const signup = mode === "signup";
  $("tab-signin").setAttribute("aria-selected", String(!signup));
  $("tab-signup").setAttribute("aria-selected", String(signup));
  $("auth-title").textContent = signup ? "Open your ledger" : "Welcome back";
  $("auth-lead").textContent = signup
    ? "Create an account to keep projects, photo readings and plan history across devices."
    : "Your projects, photo readings and plan history are kept with your account.";
  $("name-field").classList.toggle("hidden", !signup);
  $("password-hint").classList.toggle("hidden", !signup);
  $("strength").classList.toggle("hidden", !signup);
  $("auth-password").autocomplete = signup ? "new-password" : "current-password";
  $("auth-submit").textContent = signup ? "Create account" : "Sign in";
  $("auth-error").textContent = "";
  history.replaceState(null, "", signup ? "/login?mode=signup" : "/login");
}

function strength(value) {
  let score = 0;
  if (value.length >= 10) score++;
  if (value.length >= 14) score++;
  if (/[a-z]/.test(value) && /[A-Z]/.test(value)) score++;
  if (/[0-9]/.test(value) || /[^A-Za-z0-9]/.test(value)) score++;
  return new Set(value).size < 4 ? 0 : score;
}

$("tab-signin").addEventListener("click", () => setMode("signin"));
$("tab-signup").addEventListener("click", () => setMode("signup"));
$("toggle-password").addEventListener("click", (e) => {
  const input = $("auth-password");
  const show = input.type === "password";
  input.type = show ? "text" : "password";
  e.currentTarget.textContent = show ? "Hide" : "Show";
  e.currentTarget.setAttribute("aria-pressed", String(show));
});
$("auth-password").addEventListener("input", (e) => {
  const score = strength(e.target.value);
  document.querySelectorAll("#strength span").forEach((bar, i) => {
    bar.className = i < score ? `on s${score}` : "";
  });
});
$("auth-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const email = $("auth-email").value.trim();
  const password = $("auth-password").value;
  if (!email || !password) {
    $("auth-error").textContent = "Enter your email and password.";
    return;
  }
  const button = $("auth-submit");
  button.disabled = true;
  button.textContent = mode === "signup" ? "Creating your account…" : "Signing in…";
  $("auth-error").textContent = "";
  try {
    const response = await fetch(mode === "signup" ? "/api/auth/signup" : "/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password, name: $("auth-name").value.trim() }),
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.error?.message || `Request failed (${response.status})`);
    location.assign("/?welcome=" + (mode === "signup" ? "new" : "back"));
  } catch (err) {
    $("auth-error").textContent = err.message;
    button.disabled = false;
    button.textContent = mode === "signup" ? "Create account" : "Sign in";
  }
});
fetch("/api/auth/me")
  .then((r) => r.json())
  .then((me) => {
    if (me.account) location.replace("/");
  })
  .catch(() => {});
setMode(mode);
