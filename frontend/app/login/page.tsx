import { redirect } from "next/navigation";
import LegacyLogin from "./LegacyLogin";

export const dynamic = "force-dynamic";

export default function LoginPage() {
  if (process.env.OVELAH_ENV === "production") redirect("/account");
  return <LegacyLogin />;
}
