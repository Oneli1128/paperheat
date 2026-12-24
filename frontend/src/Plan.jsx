export default function Plan({ plan, toggle }) {
  const done = plan.blocks.filter((b) => b.completed).length;
  const percent = plan.blocks.length ? Math.round((done / plan.blocks.length) * 100) : 0;
  const days = [...new Set(plan.blocks.map((b) => b.study_day))];
  return (
    <div className="space-y-4">
      <progress className="w-full accent-orange-600" value={done} max={plan.blocks.length || 1} />
      <p>{percent}% complete</p>
      <ul className="space-y-1 text-sm">
        {plan.priorities.map((p) => (
          <li key={p.topic}>
            <b>{p.topic}</b>: exam frequency {Math.round(p.frequency_weight * 100)}% of the top topic, your score {p.score}%
          </li>
        ))}
      </ul>
      <div className="grid gap-3 sm:grid-cols-2">
        {days.map((day) => (
          <div key={day} className="rounded border border-slate-200 p-3">
            <h3 className="font-semibold">{new Date(`${day}T00:00`).toDateString()}</h3>
            {plan.blocks.filter((b) => b.study_day === day).map((b) => (
              <label key={b.id} className={`block ${b.completed ? "text-slate-400 line-through" : ""}`}>
                <input type="checkbox" checked={b.completed} onChange={() => toggle(b.id)} />{" "}
                {b.start.slice(11)} {b.topic}
              </label>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
