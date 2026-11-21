import { NextRequest, NextResponse } from "next/server";

const SESSION = "ovelah_staff";
const collections = new Set(["customers","branches","jobs","items","quotations","invoices","settings","expenses","assets","credits"]);
const resources = new Set([...collections,"balances","me","users","activity","assignments","attachments","branding"]);

async function forward(request: NextRequest, context: { params: Promise<{ segments: string[] }> }) {
  const { segments } = await context.params;
  const path = segments.join("/");
  const method = request.method;
  const authAction = ["auth/staff/login","auth/staff/logout","auth/staff/recover","auth/staff/redeem"].includes(path);
  if ((!resources.has(segments[0]) && !authAction) || segments.some(s => !/^[a-zA-Z0-9_-]+$/.test(s)))
    return new NextResponse(null, { status: 404 });
  if (method !== "GET" && request.headers.get("origin") !== request.nextUrl.protocol + "//" + request.headers.get("host"))
    return new NextResponse(null, { status: 403 });
  const isLogin = path === "auth/staff/login";
  if (authAction && method !== "POST") return new NextResponse(null, {status:405});
  const url = new URL("http://127.0.0.1:8000/" + path + (segments.length === 1 && collections.has(path) ? "/" : ""));
  // Run the staff gateway against a disposable loopback API in browser integration tests.
  if (process.env.OVELAH_STAFF_BACKEND_PORT) url.port = process.env.OVELAH_STAFF_BACKEND_PORT;
  url.search = request.nextUrl.search;
  url.searchParams.delete("token");
  const token = request.cookies.get(SESSION)?.value;
  const headers = new Headers();
  if (token) headers.set("Authorization", "Session " + token);
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("Content-Type",contentType);
  // Node fetch needs a replayable body to return an upstream 401 to the browser.
  const options: RequestInit = {method,headers,cache:"no-store",redirect:"error"};
  if (method !== "GET" && request.body) {
    const reader = request.body.getReader();
    const chunks: ArrayBuffer[] = [];
    let bytes = 0;
    for (;;) {
      const {done, value} = await reader.read();
      if (done) break;
      bytes += value.byteLength;
      if (bytes > 8 * 1024 * 1024) {
        await reader.cancel();
        return new NextResponse(null, {status:413});
      }
      chunks.push(new Uint8Array(value).buffer);
    }
    options.body = new Blob(chunks);
  }
  const upstream = await fetch(url,options);
  if (isLogin && upstream.ok) {
    const { session, expires_in } = await upstream.json();
    const response = NextResponse.json({ok:true}, {headers:{"Cache-Control":"no-store"}});
    response.cookies.set(SESSION,session,{httpOnly:true,sameSite:"strict",secure:request.nextUrl.protocol==="https:",
                                         path:"/api/staff", maxAge:expires_in});
    return response;
  }
  const outgoing = new Headers({"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"});
  for (const name of ["content-type","content-disposition","retry-after"]) {
    const value = upstream.headers.get(name);
    if (value) outgoing.set(name,value);
  }
  const response = new NextResponse(upstream.body,{status:upstream.status,headers:outgoing});
  if (path === "auth/staff/logout" || upstream.status === 401)
    response.cookies.set(SESSION,"",{path:"/api/staff",maxAge:0,httpOnly:true,sameSite:"strict"});
  return response;
}

export { forward as GET, forward as POST, forward as PUT, forward as PATCH, forward as DELETE };
