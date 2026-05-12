async function getAuthErrorMessage(response, fallbackMessage) {
  let rawText = "";
  try {
    rawText = await response.text();
  } catch (error) {
    return `Server error (${response.status})`;
  }

  const trimmed = rawText.trim();
  if (!trimmed) {
    return `Server error (${response.status})`;
  }

  try {
    const data = JSON.parse(trimmed);
    return data.detail || data.message || fallbackMessage;
  } catch (error) {
    return trimmed.length < 200 ? trimmed : `Server error (${response.status})`;
  }
}

function getAuthNetworkErrorMessage(error) {
  if (error instanceof TypeError && String(error.message || "").includes("fetch")) {
    return "Cannot connect to server. Please check if the server is running.";
  }

  return `Network error: ${error.message || "Please try again."}`;
}

async function fetchCurrentUser() {
  const response = await fetch("/auth/me");
  if (response.status === 401) {
    return null;
  }

  if (!response.ok) {
    throw new Error(`Failed to load current user (${response.status})`);
  }

  return response.json();
}

function renderCurrentUser(username) {
  document.querySelectorAll("[data-current-user]").forEach((element) => {
    element.textContent = `User: ${username}`;
    element.classList.add("show");
  });
}

async function initAuthNav(options = {}) {
  const { redirectOnUnauthorized = true } = options;

  try {
    const user = await fetchCurrentUser();
    if (!user) {
      if (redirectOnUnauthorized) {
        window.location.href = "/login";
      }
      return null;
    }

    if (user.username) {
      renderCurrentUser(user.username);
    }
    return user;
  } catch (error) {
    console.error("Failed to load user:", error);
    return null;
  }
}

async function logout() {
  try {
    await fetch("/auth/logout", { method: "POST" });
    window.location.href = "/login";
  } catch (error) {
    console.error("Logout failed:", error);
    window.location.href = "/login";
  }
}