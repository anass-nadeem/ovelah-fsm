import { httpOrigin } from "./origins.mjs";

export const API_URL = httpOrigin(process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000", "NEXT_PUBLIC_API_URL");
