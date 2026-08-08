import { redirect } from "next/navigation";

// The team is now a filter rail inside the Pulse home. The per-member drill-down
// still lives at /team/[employee].
export default function TeamRedirect() {
  redirect("/pulse");
}
