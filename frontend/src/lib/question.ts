// Keep a bounded back/forward history for this tab. Only opaque references enter URLs.
const questions = new Map<string, string>();

export function questionRoute(page: "/ask" | "/retrieval", question: string) {
  if (!question) return page;
  const ref = crypto.randomUUID();
  questions.set(ref, question);
  if (questions.size > 32) questions.delete(questions.keys().next().value!);
  return page + "?ref=" + ref;
}

export function readQuestion(ref: string | null) {
  return ref ? questions.get(ref) ?? null : null;
}
