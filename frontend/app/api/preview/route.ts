import { NextRequest, NextResponse } from "next/server";
import { requestOrigin, serverRuntime } from "@/lib/apiServer";

// Preserve the backend's PDF filename for existing shared logins without placing a login token in a URL.
export async function POST(request: NextRequest) {
  if (process.env.OVELAH_ENV === "production") return new NextResponse(null, {status:404});
  const { internalOrigin, appOrigin } = serverRuntime();
  if (request.headers.get("origin") !== requestOrigin(request, appOrigin)) return new NextResponse(null,{status:403});
  const form = await request.formData();
  const path=form.get("path"), token=form.get("token");
  if (typeof path!=="string" || !/^\/(quotations\/\d+\/pdf|invoices\/\d+\/(pdf|receiving-pdf))$/.test(path) ||
      typeof token!=="string" || token.length>160) return new NextResponse(null,{status:400});
  const url=new URL(path,internalOrigin);
  const pdf=await fetch(url,{headers:{Authorization:"Bearer "+token},cache:"no-store",redirect:"error"});
  if (!pdf.ok) return new NextResponse(null,{status:pdf.status});
  return new NextResponse(pdf.body,{headers:{"Cache-Control":"no-store","Content-Type":"application/pdf",
    "Content-Disposition":pdf.headers.get("content-disposition")??"inline","Referrer-Policy":"no-referrer"}});
}
