import { useMemo, useState } from "react";

function App() {
  const [tab, setTab] = useState<
    "Dashboard" | "Financials" | "Learning" | "Projects" | "Routines"
  >("Dashboard");
  const today = useMemo(() => new Date(), []);

  return (
    <div className="min-h-screen">
      <div className="mx-auto max-w-[1280px] px-6 py-7">
        <header className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="glass grid h-11 w-11 place-items-center rounded-2xl">
              <span className="text-lg font-semibold tracking-tight">L</span>
            </div>
            <div className="leading-tight">
              <div className="text-sm text-slate-300/80">Life OS</div>
              <div className="text-xl font-semibold tracking-tight">
                View from Above
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button className="glass glass-hover rounded-xl px-3 py-2 text-sm text-slate-200/90">
              {today.toLocaleDateString(undefined, {
                weekday: "short",
                day: "2-digit",
                month: "short",
              })}
            </button>
            <button className="glass glass-hover rounded-xl px-3 py-2 text-sm text-slate-200/90">
              ⚙
            </button>
          </div>
        </header>

        <div className="mt-6 glass rounded-2xl p-2">
          <nav className="grid grid-cols-5 gap-2">
            {(
              ["Financials", "Learning", "Projects", "Routines", "Dashboard"] as const
            ).map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={[
                  "rounded-xl px-4 py-3 text-sm font-medium transition",
                  tab === t
                    ? "bg-white/10 text-white shadow-[0_0_0_1px_rgba(255,255,255,0.10)_inset]"
                    : "text-slate-200/80 hover:bg-white/5 hover:text-white",
                ].join(" ")}
              >
                {t}
              </button>
            ))}
          </nav>
        </div>

        <main className="mt-6 grid grid-cols-12 gap-5">
          <section className="glass glass-hover col-span-7 rounded-[28px] p-6">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-sm text-slate-300/80">Command Center</div>
                <div className="text-xl font-semibold tracking-tight">
                  Upcoming Deadlines
                </div>
              </div>
              <button className="rounded-xl px-3 py-2 text-slate-200/80 hover:bg-white/5">
                ⋯
              </button>
            </div>

            <div className="mt-5 space-y-3">
              {[
                {
                  dot: "bg-emerald-400",
                  title: "Client Presentation",
                  sub: "Client Pre-briefing",
                  due: "Jun 15",
                },
                {
                  dot: "bg-lime-400",
                  title: "Project Milestone Alpha",
                  sub: "Project Planning",
                  due: "Jun 16",
                },
                {
                  dot: "bg-amber-400",
                  title: "Pay Property Taxes",
                  sub: "Tax Portal",
                  due: "Jun 18",
                },
                {
                  dot: "bg-rose-400",
                  title: "Schedule Dentist Appointment",
                  sub: "Health",
                  due: "Jun 20",
                },
              ].map((x) => (
                <div
                  key={x.title}
                  className="flex items-center justify-between rounded-2xl bg-white/5 px-4 py-3 ring-1 ring-white/10"
                >
                  <div className="flex items-center gap-3">
                    <div className={`h-2.5 w-2.5 rounded-full ${x.dot}`} />
                    <div className="leading-tight">
                      <div className="font-medium">{x.title}</div>
                      <div className="text-xs text-slate-300/70">{x.sub}</div>
                    </div>
                  </div>
                  <div className="text-sm text-slate-200/80">{x.due}</div>
                </div>
              ))}
            </div>
          </section>

          <section className="col-span-5 grid grid-cols-2 gap-5">
            <div className="glass glass-hover col-span-2 rounded-[28px] p-6">
              <div className="flex items-start justify-between">
                <div>
                  <div className="text-sm text-slate-300/80">Financials</div>
                  <div className="text-xl font-semibold tracking-tight">
                    $359,953.90
                  </div>
                  <div className="mt-1 text-xs text-emerald-300/90">
                    +2.23% year-to-date
                  </div>
                </div>
                <button className="rounded-xl px-3 py-2 text-slate-200/80 hover:bg-white/5">
                  ⋯
                </button>
              </div>
              <div className="mt-5 grid grid-cols-2 gap-3">
                <div className="rounded-2xl bg-white/5 p-4 ring-1 ring-white/10">
                  <div className="text-xs text-slate-300/70">Spending (MoM)</div>
                  <div className="mt-2 text-lg font-semibold">$1,054</div>
                  <div className="text-xs text-emerald-300/90">+12%</div>
                </div>
                <div className="rounded-2xl bg-white/5 p-4 ring-1 ring-white/10">
                  <div className="text-xs text-slate-300/70">Savings Goal</div>
                  <div className="mt-2 text-lg font-semibold">65%</div>
                  <div className="text-xs text-slate-300/70">New Car Fund</div>
                </div>
              </div>
            </div>

            <div className="glass glass-hover rounded-[28px] p-6">
              <div className="text-sm text-slate-300/80">Learning</div>
              <div className="mt-2 text-lg font-semibold">React Mastery</div>
              <div className="mt-3 h-2 w-full rounded-full bg-white/10">
                <div className="h-2 w-[45%] rounded-full bg-indigo-400" />
              </div>
              <div className="mt-2 text-xs text-slate-300/70">45%</div>
            </div>

            <div className="glass glass-hover rounded-[28px] p-6">
              <div className="text-sm text-slate-300/80">Routines</div>
              <div className="mt-2 text-lg font-semibold">Daily</div>
              <div className="mt-3 space-y-2 text-sm text-slate-200/90">
                <div className="flex items-center justify-between">
                  <span>Workout</span>
                  <span className="text-slate-300/70">60%</span>
                </div>
                <div className="flex items-center justify-between">
                  <span>Meditate</span>
                  <span className="text-slate-300/70">80%</span>
                </div>
              </div>
            </div>
          </section>
        </main>

        <footer className="mt-6 glass rounded-2xl px-5 py-4 text-center text-sm text-slate-200/80">
          “The only limit to our realization of tomorrow will be our doubts of
          today.” — Franklin D. Roosevelt
        </footer>
      </div>
    </div>
  );
}

export default App
