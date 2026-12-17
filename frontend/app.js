const isLocal = ["127.0.0.1", "localhost"].includes(window.location.hostname) && window.location.port === "8000";
const svc = (port, prefix) => (isLocal ? `http://127.0.0.1:${port}` : prefix);

const URLS = {
  auth: svc(8001, "/auth"),
  users: svc(8002, "/users"),
  profiles: svc(8003, "/profiles"),
  catalog: svc(8004, "/movies"),
  search: svc(8005, "/search"),
  watchlist: svc(8006, "/watchlist"),
  history: svc(8007, "/history"),
  subs: svc(8008, "/subscriptions"),
  recs: svc(8010, "/recommendations"),
  reviews: svc(8011, "/reviews"),
  notifs: svc(8012, "/notifications"),
};

function getSession() {
  return {
    userId: localStorage.getItem("ott_userId") || "",
    userName: localStorage.getItem("ott_userName") || "",
    token: localStorage.getItem("ott_token") || "",
    profileId: localStorage.getItem("ott_profileId") || "",
    profileName: localStorage.getItem("ott_profileName") || "",
  };
}

function setSession(patch) {
  if (patch.userId !== undefined) localStorage.setItem("ott_userId", patch.userId);
  if (patch.userName !== undefined) localStorage.setItem("ott_userName", patch.userName);
  if (patch.token !== undefined) localStorage.setItem("ott_token", patch.token);
  if (patch.profileId !== undefined) localStorage.setItem("ott_profileId", patch.profileId);
  if (patch.profileName !== undefined) localStorage.setItem("ott_profileName", patch.profileName);
}

function logout() {
  localStorage.clear();
  window.location.href = "login.html";
}

function requireAuth() {
  const s = getSession();
  if (!s.userId) {
    window.location.href = "login.html";
    return null;
  }
  return s;
}

function requireProfile() {
  const s = requireAuth();
  if (!s) return null;
  if (!s.profileId) {
    window.location.href = "profiles.html";
    return null;
  }
  return s;
}

async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Request failed");
  return data;
}

function toast(msg, isErr = false) {
  let el = document.getElementById("toast");
  if (!el) {
    el = document.createElement("div");
    el.id = "toast";
    el.className = "toast";
    document.body.appendChild(el);
  }
  el.textContent = msg;
  el.style.borderLeftColor = isErr ? "#ef4444" : "#10b981";
  el.style.display = "block";
  setTimeout(() => { el.style.display = "none"; }, 3000);
}

function renderNavbar(activePage) {
  const s = getSession();
  const nav = document.getElementById("navbar");
  if (!nav) return;
  nav.innerHTML = `
    <div class="nav-left">
      <a href="home.html" class="brand">STREAMFLIX</a>
      <nav class="nav-links">
        <a href="home.html" class="${activePage === "home" ? "active" : ""}">Movies</a>
        <a href="watchlist.html" class="${activePage === "watchlist" ? "active" : ""}">My List &amp; History</a>
        <a href="reviews.html" class="${activePage === "reviews" ? "active" : ""}">Reviews</a>
        <a href="subscriptions.html" class="${activePage === "subscriptions" ? "active" : ""}">Plans</a>
        <a href="notifications.html" class="${activePage === "notifications" ? "active" : ""}">Notifications</a>
      </nav>
    </div>
    <div class="nav-right">
      <a href="profiles.html" class="pill">${s.profileName || "Select Profile"}</a>
      <button class="secondary sm" onclick="logout()">Logout</button>
    </div>
  `;
}
