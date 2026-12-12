// Shared helper for calling the Flask backend.

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:5001";
// Placeholder identity until login exists; the backend keys saved data on it.
const USER_ID = "demo-user";

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

/** Send a JSON request; throws an Error with the backend's message when it fails. */
export async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", "X-User-Id": USER_ID },
  }).catch(() => {
    throw new Error("the server could not be reached");
  });
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const message = isRecord(body) && typeof body.error === "string" ? body.error : "Request failed";
    throw new Error(message);
  }
  return body as T;
}
