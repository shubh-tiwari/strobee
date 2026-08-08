import { redirect } from "next/navigation";

// Co-Pilot became the Standup (Home) in the team-first IA. Keep the old path working.
export default function CopilotRedirect() {
  redirect("/pulse");
}
