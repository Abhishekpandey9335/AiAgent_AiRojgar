export async function api(path, options) {
  const res = await fetch(`/api/${path}`, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 429) throw new Error("Bahut zyada requests. Ek minute baad try karo.");
    throw new Error(data.error || "Server se response nahi mila. Thodi der baad try karo.");
  }
  return data;
}

export const chatApi = (message, history) =>
  api("chat/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, history }),
  });
