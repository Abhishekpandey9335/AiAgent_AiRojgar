const KEY = "airojgar-token";
let token = "";
try { token = localStorage.getItem(KEY) || ""; } catch { /* private mode */ }
let onSignedOut = () => {};

export const hasToken = () => Boolean(token);
export const whenSignedOut = (handler) => { onSignedOut = handler; };

export function setToken(value) {
  token = value;
  // Signing out also forgets the interview background, so the next user of this browser cannot see it.
  if (!value) try { localStorage.removeItem("airojgar_background"); } catch { /* private mode */ }
  try { value ? localStorage.setItem(KEY, value) : localStorage.removeItem(KEY); } catch { /* private mode */ }
}

async function request(path, { method = "GET", body } = {}) {
  const form = body instanceof FormData;
  const headers = {};
  const auth = path === "auth/login/" || path === "auth/signup/";
  if (token && !auth) headers.Authorization = `Token ${token}`;
  if (body && !form) headers["Content-Type"] = "application/json";
  let res;
  try {
    res = await fetch(`/api/${path}`, { method, headers, body: body && !form ? JSON.stringify(body) : body });
  } catch {
    throw new Error("Cannot reach the server. Check that the backend is running.");
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) {
    setToken("");
    onSignedOut();
  }
  if (!res.ok) {
    if (res.status === 429) throw new Error("Too many requests. Please try again in a little while.");
    throw new Error(data.error || data.detail || "The server did not respond. Please try again.");
  }
  return data;
}

export const authenticate = (mode, username, password) =>
  request(`auth/${mode}/`, { method: "POST", body: { username, password } });
export const getMe = () => request("auth/me/");
export const logout = () => request("auth/logout/", { method: "POST" });

export const listChats = () => request("conversations/");
export const getChat = (id) => request(`conversations/${id}/`);
export const renameChat = (id, title) => request(`conversations/${id}/`, { method: "PATCH", body: { title } });
export const deleteChat = (id) => request(`conversations/${id}/`, { method: "DELETE" });

export const sendChat = (body) => request("chat/", { method: "POST", body });
export const addLink = (url, sessionId) => request("links/", { method: "POST", body: { url, session_id: sessionId } });

export const interviewOptions = () => request("interview/");
export const interviewQuestion = (body) => request("interview/question/", { method: "POST", body });
export const interviewAnswer = (body) => request("interview/answer/", { method: "POST", body });
export const interviewFinish = (body) => request("interview/finish/", { method: "POST", body });

export function uploadFile(file, sessionId) {
  const body = new FormData();
  body.append("file", file);
  body.append("session_id", sessionId);
  return request("files/", { method: "POST", body });
}

export function screenResume(file, role) {
  const body = new FormData();
  body.append("file", file);
  body.append("role", role);
  return request("screening/", { method: "POST", body });
}
