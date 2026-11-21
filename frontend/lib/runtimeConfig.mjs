import { httpOrigin } from "./origins.mjs";

/** @param {string | undefined} publicOrigin */
export function readServerRuntime(publicOrigin) {
  const mode = process.env.OVELAH_ENV ?? "development";
  if (mode !== "development" && mode !== "production") {
    throw new Error("OVELAH_ENV must be development or production.");
  }
  const internal = process.env.OVELAH_INTERNAL_API_URL;
  const app = process.env.OVELAH_APP_ORIGIN;
  const internalOrigin = internal ? httpOrigin(internal, "OVELAH_INTERNAL_API_URL") : publicOrigin;
  const appOrigin = app ? httpOrigin(app, "OVELAH_APP_ORIGIN") : undefined;
  if (mode === "production" && (!internal || !appOrigin?.startsWith("https://") || !publicOrigin?.startsWith("https://"))) {
    throw new Error("Production requires HTTPS NEXT_PUBLIC_API_URL, HTTPS OVELAH_APP_ORIGIN, and OVELAH_INTERNAL_API_URL.");
  }
  return { internalOrigin, appOrigin };
}
