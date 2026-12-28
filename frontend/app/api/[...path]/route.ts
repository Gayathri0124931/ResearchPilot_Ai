// The browser talks only to Next.js, which passes the request on to FastAPI.
import type { NextRequest } from "next/server";

const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";

async function forward(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  const type = request.headers.get("Content-Type");
  let response: Response;
  try {
    response = await fetch(`${BACKEND_URL}/${path.map(encodeURIComponent).join("/")}`, {
      method: request.method,
      headers: type ? { "Content-Type": type } : undefined,
      body: request.method === "GET" ? undefined : await request.arrayBuffer(),
      cache: "no-store",
    });
  } catch {
    return Response.json(
      { detail: "The server is not reachable. Check that the backend is running." },
      { status: 502 },
    );
  }
  const headers = new Headers();
  for (const name of ["Content-Type", "Content-Disposition"]) {
    const value = response.headers.get(name);
    if (value) headers.set(name, value);
  }
  return new Response(response.body, { status: response.status, headers });
}

export { forward as GET, forward as POST };
