import type { NextRequest } from "next/server";
import { API_URL } from "@/lib/api";
import { readServerRuntime } from "./runtimeConfig.mjs";

export function serverRuntime() {
  return readServerRuntime(API_URL);
}

export function requestOrigin(request: NextRequest, appOrigin: string | undefined) {
  return appOrigin ?? request.nextUrl.protocol + "//" + request.headers.get("host");
}
