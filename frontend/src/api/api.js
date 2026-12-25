const API_BASE_URL = import.meta.env.VITE_API_URL;

if (!API_BASE_URL) {
  throw new Error("VITE_API_URL environment variable is not configured");
}

function getAuthToken() {
  return localStorage.getItem("token");
}

async function request(path, options = {}) {
  const token = getAuthToken();
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || "Request failed");
  }
  return data;
}

export const api = {
  signup(payload) {
    return request("/auth/signup", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  login(payload) {
    return request("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  getMe() {
    return request("/auth/me");
  },
  createTeam(payload) {
    return request("/teams", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  listTeams() {
    return request("/teams");
  },
  joinTeam(inviteCode) {
    return request("/teams/join", {
      method: "POST",
      body: JSON.stringify({ invite_code: inviteCode }),
    });
  },
  getTeam(teamId) {
    return request(`/teams/${teamId}`);
  },
  getAvailability(teamId, date) {
    const query = date ? `?date=${encodeURIComponent(date)}` : "";
    return request(`/teams/${teamId}/availability${query}`);
  },
  addAvailability(teamId, payload) {
    return request(`/teams/${teamId}/availability`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  repeatAvailability(teamId, payload) {
    return request(`/teams/${teamId}/availability/repeat`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  updateAvailability(teamId, slotId, payload) {
    return request(`/teams/${teamId}/availability/${slotId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },
  deleteAvailability(teamId, slotId) {
    return request(`/teams/${teamId}/availability/${slotId}`, {
      method: "DELETE",
    });
  },
  getOverlap(teamId, date) {
    const query = date ? `?date=${encodeURIComponent(date)}` : "";
    return request(`/teams/${teamId}/overlap${query}`);
  },
  getTasks(teamId) {
    return request(`/teams/${teamId}/tasks`);
  },
  createTask(teamId, payload) {
    return request(`/teams/${teamId}/tasks`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  updateTask(teamId, taskId, payload) {
    return request(`/teams/${teamId}/tasks/${taskId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },
  deleteTask(teamId, taskId) {
    return request(`/teams/${teamId}/tasks/${taskId}`, {
      method: "DELETE",
    });
  },
  getMyProfile() {
    return request("/profile/me");
  },
  updateMyProfile(payload) {
    return request("/profile/me", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },
  discoverUsers(skill) {
    const query = skill && skill.trim() ? `?skill=${encodeURIComponent(skill.trim())}` : "";
    return request(`/discover/users${query}`);
  },
  getMeetingSuggestions(teamId) {
    return request(`/teams/${teamId}/suggestions/meetings`);
  },
  breakdownTasks(teamId, goal, createTasks = true) {
    return request(`/teams/${teamId}/tasks/breakdown`, {
      method: "POST",
      body: JSON.stringify({ goal, create_tasks: createTasks }),
    });
  },
  getTeamAlerts(teamId) {
    return request(`/teams/${teamId}/alerts`);
  },
  updateTeamAlerts(teamId, ntfyTopic) {
    return request(`/teams/${teamId}/alerts`, {
      method: "PUT",
      body: JSON.stringify({ ntfy_topic: ntfyTopic }),
    });
  },
  testTeamAlert(teamId) {
    return request(`/teams/${teamId}/alerts/test`, {
      method: "POST",
    });
  },
};
