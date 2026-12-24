export default function Heatmap({ data }) {
  const max = Math.max(1, ...data.rows.flatMap((r) => r.counts));
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-center">
        <thead><tr><th className="text-left">Topic</th>{data.years.map((y) => <th key={y}>{y}</th>)}</tr></thead>
        <tbody>
          {data.rows.map((r) => (
            <tr key={r.topic}>
              <td className="text-left">{r.topic}</td>
              {r.counts.map((c, i) => (
                // Darker means more questions; the number keeps it readable without colour.
                <td key={i} className="border border-white p-2"
                    style={{ background: `rgba(234, 88, 12, ${(c / max) * 0.8})` }}>{c}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
