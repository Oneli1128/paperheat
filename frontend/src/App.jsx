import { useEffect, useState } from "react";
import axios from "axios";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import Heatmap from "./Heatmap.jsx";

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const EXAMPLE = "Hashing: hash table, collision\nGraphs: dijkstra, shortest path\nBalanced Trees: avl, rotation";
const parseTopics = (text) => text.split("\n").filter((l) => l.trim()).map((line) => {
  const [name, words = ""] = line.split(":");
  return { name: name.trim(), keywords: words.split(",").map((w) => w.trim()).filter(Boolean) };
});

export default function App() {
  const [course, setCourse] = useState("DEMO101");
  const [topics, setTopics] = useState(EXAMPLE);
  const [heat, setHeat] = useState(null);
  const [scores, setScores] = useState({});
  const [plan, setPlan] = useState(null);
  const [message, setMessage] = useState("");
  const [off, setOff] = useState([]);
  const [settings, setSettings] = useState({
    start_date: new Date().toLocaleDateString("en-CA"), days: 7, daily_hours: 3,
    study_start: "21:00", sleep: "03:00",
  });
  const [busy, setBusy] = useState({ weekday: 0, start: "", end: "" });

  const run = async (task) => {
    setMessage("");
    try { await task(); }
    catch (e) {
      const detail = e.response?.data?.detail;
      setMessage(typeof detail === "string" ? detail : detail ? JSON.stringify(detail) : e.message);
    }
  };
  const loadPlan = async (id) => setPlan((await axios.get(`/api/plans/${id}/export?format=json`)).data);
  useEffect(() => {
    const id = localStorage.getItem("planId");
    if (id) run(() => loadPlan(id));
  }, []);

  const upload = (e) => {
    e.preventDefault();
    const form = new FormData(e.target);
    form.append("course_code", course);
    run(async () => {
      const { data } = await axios.post("/api/papers", form);
      setMessage(data.map((r) => `${r.file}: ${r.ok ? r.questions + " questions" : r.error}`).join("; "));
    });
  };
  const buildHeat = () => run(async () =>
    setHeat((await axios.post("/api/heatmap", { course_code: course, topics: parseTopics(topics) })).data));
  const buildPlan = () => run(async () => {
    const list = parseTopics(topics);
    const { data } = await axios.post("/api/plans", {
      course_code: course, topics: list,
      scores: Object.fromEntries(list.map((t) => [t.name, scores[t.name] ?? 50])),
      settings: { ...settings, off_weekdays: off, busy: busy.start && busy.end ? [busy] : [] },
    });
    localStorage.setItem("planId", data.id);
    setPlan(data);
  });
  const toggle = (id) => run(async () => {
    await axios.patch(`/api/plans/${plan.id}/blocks/${id}`);
    await loadPlan(plan.id);
  });

  return (
    <main className="mx-auto max-w-4xl space-y-5 p-4">
      <h1 className="text-3xl font-bold text-orange-600">PaperHeat</h1>
      {message && <p role="status" className="rounded bg-amber-100 p-3">{message}</p>}

      <section className="card space-y-3">
        <h2 className="text-xl font-semibold">1. Upload past papers</h2>
        <label className="block">Course code <input className="field" value={course} onChange={(e) => setCourse(e.target.value)} /></label>
        <form onSubmit={upload} className="flex flex-wrap gap-2">
          <input type="file" name="files" accept=".pdf" multiple required />
          <input className="field w-24" type="number" name="year" defaultValue="2025" required />
          <input className="field w-28" name="exam_type" defaultValue="final" required />
          <button className="btn">Upload</button>
        </form>
      </section>

      <section className="card space-y-3">
        <h2 className="text-xl font-semibold">2. Topics and heatmap</h2>
        <p className="text-sm">One per line: Topic: keyword, keyword</p>
        <textarea className="field w-full" rows="4" value={topics} onChange={(e) => setTopics(e.target.value)} />
        <button className="btn" onClick={buildHeat}>Show heatmap</button>
        {heat && <Heatmap data={heat} />}
      </section>

      <section className="card space-y-3">
        <h2 className="text-xl font-semibold">3. Revision planner</h2>
        {parseTopics(topics).map((t) => (
          <label key={t.name} className="flex gap-3">
            <span className="w-40">{t.name}</span>
            <input className="flex-1" type="range" min="0" max="100" value={scores[t.name] ?? 50}
                   onChange={(e) => setScores({ ...scores, [t.name]: Number(e.target.value) })} />
            <span className="w-12">{scores[t.name] ?? 50}%</span>
          </label>
        ))}
        <div className="flex flex-wrap gap-3">
          {[["start_date", "date"], ["days", "number"], ["daily_hours", "number"], ["study_start", "time"], ["sleep", "time"]].map(([key, type]) => (
            <label key={key} className="text-sm">{key.replace("_", " ")}<br />
              <input className="field" type={type} value={settings[key]} onChange={(e) => setSettings({ ...settings, [key]: e.target.value })} />
            </label>
          ))}
        </div>
        <div className="flex flex-wrap gap-3">No study on:
          {DAYS.map((d, i) => (
            <label key={d}><input type="checkbox" checked={off.includes(i)}
              onChange={() => setOff(off.includes(i) ? off.filter((x) => x !== i) : [...off, i])} /> {d}</label>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2">Busy block (optional):
          <select className="field" value={busy.weekday} onChange={(e) => setBusy({ ...busy, weekday: Number(e.target.value) })}>
            {DAYS.map((d, i) => <option key={d} value={i}>{d}</option>)}
          </select>
          <input className="field" type="time" value={busy.start} onChange={(e) => setBusy({ ...busy, start: e.target.value })} />
          to <input className="field" type="time" value={busy.end} onChange={(e) => setBusy({ ...busy, end: e.target.value })} />
        </div>
        <button className="btn" onClick={buildPlan}>Create plan</button>
      </section>

      {plan && (
        <section className="card space-y-3">
          <h2 className="text-xl font-semibold">{plan.course_code} plan: {plan.blocks.filter((b) => b.completed).length}/{plan.blocks.length} done</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={plan.priorities}><XAxis dataKey="topic" /><YAxis /><Tooltip /><Bar dataKey="priority" fill="#ea580c" /></BarChart>
          </ResponsiveContainer>
          <ul>{plan.blocks.map((b) => (
            <li key={b.id}><label className={b.completed ? "text-slate-400 line-through" : ""}>
              <input type="checkbox" checked={b.completed} onChange={() => toggle(b.id)} /> {b.start.replace("T", " ")} to {b.end.slice(11)}: {b.topic}
            </label></li>
          ))}</ul>
          <p className="space-x-4 underline">
            <a href={`/api/plans/${plan.id}/export?format=md`} target="_blank">Markdown</a>
            <a href={`/api/plans/${plan.id}/export?format=json`} target="_blank">JSON</a>
          </p>
        </section>
      )}
    </main>
  );
}
