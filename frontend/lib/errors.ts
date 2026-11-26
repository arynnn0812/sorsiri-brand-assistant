/** Turn raw runtime / provider errors into something a user can act on. */
export function friendlyError(message: string | undefined | null): string {
  const text = (message ?? "").toLowerCase();
  if (text.includes("429") || text.includes("resource_exhausted") || text.includes("rate limit") || text.includes("quota")) {
    return "The Gemini free-tier rate limit was reached. Wait a minute and try again.";
  }
  if (
    text.includes("high demand") ||
    text.includes("unavailable") ||
    text.includes("overloaded") ||
    text.includes("all models from fallbackmodel failed")
  ) {
    return "Gemini is overloaded right now (high demand on Google's side). Please try again in a minute.";
  }
  if (text.includes("401") || text.includes("403") || text.includes("api key") || text.includes("permission")) {
    return "The Gemini API key was rejected. Check GEMINI_API_KEY in backend/.env.";
  }
  if (text.includes("422") || text.includes("invalid brand brief")) {
    return "The Brand Brief contained an invalid value, so the message wasn't sent. Check the brief and try again.";
  }
  if (
    text.includes("econnrefused") ||
    text.includes("fetch failed") ||
    text.includes("failed to fetch") ||
    text.includes("network") ||
    text.includes("502") ||
    text.includes("503")
  ) {
    return "Can't reach the assistant backend. Make sure it is running on port 8000.";
  }
  if (text.includes("usage limit") || text.includes("request_limit")) {
    return "The assistant took too many steps on that message and stopped. Try rephrasing it.";
  }
  return "Something went wrong while the assistant was responding. Please try again.";
}
