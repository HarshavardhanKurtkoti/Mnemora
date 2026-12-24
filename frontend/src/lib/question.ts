// Only opaque references enter URLs. Keep a bounded history in this tab.
const questions = new Map<string, { question: string; previous: string[] }>();

export function questionRoute(page: "/ask" | "/retrieval", question: string, previous: string[] = []) {
  if (!question) return page;
  const ref = crypto.randomUUID();
  questions.set(ref, { question, previous: previous.slice(-2) });
  if (questions.size > 32) questions.delete(questions.keys().next().value!);
  return page + "?ref=" + ref;
}

export function readTurn(ref: string | null) {
  return ref ? questions.get(ref) : undefined;
}

export function readQuestion(ref: string | null) {
  return readTurn(ref)?.question ?? null;
}

export function forgetQuestions() {
  questions.clear();
}
