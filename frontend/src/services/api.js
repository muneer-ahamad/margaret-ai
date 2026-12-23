
const API_URL =
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000/api";

async function request(path, options = {}) {
  const response = await fetch(
    `${API_URL}${path}`,
    options
  );

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Something went wrong. Please try again."
    );
  }

  return data;
}

export function startSession() {
  return request("/sessions", {
    method: "POST",
  });
}

export function sendVoice(sessionId, blob) {
  const extension = blob.type.includes("mp4")
    ? "mp4"
    : blob.type.includes("ogg")
      ? "ogg"
      : "webm";

  const form = new FormData();

  form.append(
    "audio",
    blob,
    `recording.${extension}`
  );

  return request(`/sessions/${sessionId}/voice`, {
    method: "POST",
    body: form,
  });
}

export function sendText(sessionId, text) {
  return request(`/sessions/${sessionId}/text`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ text }),
  });
}

export function endSession(sessionId) {
  return request(`/sessions/${sessionId}/end`, {
    method: "POST",
  });
}

export function getSession(sessionId) {
  return request(`/sessions/${sessionId}`);
}
