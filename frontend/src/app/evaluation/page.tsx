import { ArrowUpRight } from "lucide-react";
import report from "./benchmark.json";

const percent = (n: number) => (n * 100).toFixed(1) + "%";
const best = report.results.reduce((a, b) => a.recall5 >= b.recall5 ? a : b);

export default function EvaluationPage() {
  return (
    <div className="flex-1 overflow-auto custom-scrollbar">
      <article className="mx-auto max-w-5xl px-5 py-10 sm:px-10 sm:py-14">
        <header className="flex flex-wrap items-center justify-between gap-3 font-mono text-xs">
          <span className="uppercase tracking-widest text-mint"><span className="kicker-rule" />Saved benchmark</span>
          <a className="inline-flex items-center gap-1 text-muted-foreground hover:text-mint hover:underline" href={report.job}>
            View CI run · {report.commit.slice(0, 7)} <ArrowUpRight size={15} />
          </a>
        </header>
        <h1 className="mt-5 text-4xl font-medium tracking-tight sm:text-5xl">Retrieval quality<span className="text-mint">.</span></h1>
        <p className="mt-4 max-w-2xl text-muted-foreground">
          {report.documents} synthetic documents · {report.questions} questions · {report.scored} scored.
          The other {report.questions - report.scored} questions have no supporting passage and are excluded from retrieval scores.
        </p>
        <section className="my-9 rounded-xl border bg-surface p-5 sm:p-7">
          <h2 className="text-lg font-medium">Evidence found in the top five passages</h2>
          <p className="mt-1 text-sm text-muted-foreground">{best.name} led this run with {percent(best.recall5)} recall.</p>
          <ul className="mt-6 space-y-5">
            {report.results.map(row => (
              <li key={row.name}>
                <div className="mb-2 flex justify-between text-sm">
                  {row.name}<span className="font-mono text-mint">{percent(row.recall5)}</span>
                </div>
                <div aria-hidden className="h-2 overflow-hidden rounded-full bg-raised">
                  <div className={row === best ? "h-full bg-mint" : "h-full bg-signal"} style={{width: percent(row.recall5)}} />
                </div>
              </li>
            ))}
          </ul>
        </section>
        <div className="overflow-x-auto">
          <table className="w-full whitespace-nowrap text-right text-sm tabular-nums">
            <caption className="pb-3 text-left text-lg font-medium">Ranking and retrieval latency</caption>
            <thead className="font-mono text-xs text-muted-foreground">
              <tr>{["Strategy", "Recall@10", "Hit rate@5", "MRR@10", "P95"].map(label =>
                <th scope="col" key={label} className="py-3 pl-5 font-normal first:pl-0 first:text-left">{label}</th>)}</tr>
            </thead>
            <tbody>{report.results.map(row => (
              <tr key={row.name} className="border-t">
                <th scope="row" className="py-4 text-left font-normal">{row.name}</th>
                <td className="pl-5">{percent(row.recall10)}</td><td className="pl-5">{percent(row.hit5)}</td>
                <td className="pl-5">{row.mrr10.toFixed(3)}</td><td className="pl-5">{row.p95.toFixed(1)} ms</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
        <footer className="mt-6 border-t pt-5 text-sm leading-relaxed text-muted-foreground">
          <strong className="text-foreground">Generation quality was not measured.</strong> This run skipped the model-based evaluation.
          Timings cover retrieval on the CI runner and exclude answer generation.
        </footer>
      </article>
    </div>
  );
}
