import { redirect } from "next/navigation";

// Standup + Team merged into the Pulse home. Keep the old path working.
export default function StandupRedirect() {
  redirect("/pulse");
}
