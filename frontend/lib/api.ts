export async function api<T>(path: string, body?: object | FormData): Promise<T> {
  const isForm = body instanceof FormData;
  const response = await fetch(`/api${path}`, {
    method: body ? "POST" : "GET",
    headers: body && !isForm ? { "Content-Type": "application/json" } : undefined,
    body: isForm ? body : body && JSON.stringify(body),
  });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    // FastAPI sends a string for its own errors and a list for invalid input.
    const detail = data?.detail;
    const message = Array.isArray(detail) ? detail[0]?.msg?.replace(/^Value error, /, "") : detail;
    throw new Error(message ?? "Something went wrong. Please try again.");
  }
  return data as T;
}
