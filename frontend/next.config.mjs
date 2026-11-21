import { PHASE_PRODUCTION_SERVER } from "next/constants.js";
import { httpOrigin } from "./lib/origins.mjs";
import { readServerRuntime } from "./lib/runtimeConfig.mjs";

export default function config(phase) {
  if (phase === PHASE_PRODUCTION_SERVER) {
    const value = process.env.NEXT_PUBLIC_API_URL;
    readServerRuntime(value ? httpOrigin(value, "NEXT_PUBLIC_API_URL") : undefined);
  }
  return {};
}
