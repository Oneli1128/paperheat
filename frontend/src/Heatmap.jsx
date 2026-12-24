import { useState } from "react";

export default function Heatmap({ data }) {
  const [picked, setPicked] = useState(null);
  const max = Math.max(1, ...data.rows.flatMap((r) => r.counts));
  const found = picked
    ? data.questions.filter((q) => q.topic === picked.topic && q.source.year === picked.year)
    : [];
  return (
    <div className="space-y-3 overflow-x-auto">
      <p className="text-sm text-slate-500">Click a number to see the questions behind it.</p>
      <table className="w-full text-center">
        <thead><tr><th className="text-left">Topic</th>{data.years.map((y) => <th key={y}>{y}</th>)}</tr></thead>
        <tbody>
          {data.rows.map((r) => (
            <tr key={r.topic}>
              <td className="text-left">{r.topic}</td>
              {r.counts.map((c, i) => (
                <td key={data.years[i]} className="border border-white"
                    style={{ background: `rgba(234, 88, 12, ${(c / max) * 0.8})` }}>
                  <button className="w-full p-2" disabled={!c}
                          onClick={() => setPicked({ topic: r.topic, year: data.years[i] })}>{c}</button>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {found.map((q) => (
        <blockquote key={`${q.source.file}-${q.source.question}`} className="rounded border-l-4 border-orange-500 bg-orange-50 p-3">
          <p>{q.text}</p>
          {/* The citation and confidence let the student check the classification. */}
          <p className="mt-1 text-sm text-slate-500">
            {q.source.file}, Q{q.source.question}, page {q.source.page}. Match confidence {q.confidence}
          </p>
        </blockquote>
      ))}
    </div>
  );
}
