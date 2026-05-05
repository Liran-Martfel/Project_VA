import { Hono } from "hono";

type Env = {
  DB: D1Database;
  TELEGRAM_BOT_TOKEN?: string;
};

const app = new Hono<{ Bindings: Env }>();

app.get("/health", (c) => c.json({ ok: true }));

// --------
// Tasks
// --------
app.get("/api/tasks", async (c) => {
  const status = c.req.query("status") ?? "open";
  const where =
    status === "all"
      ? "1=1"
      : "status NOT IN ('Done','completed','Completed')";

  const { results } = await c.env.DB.prepare(
    `SELECT id, title, category, status, due_date, created_at
     FROM tasks
     WHERE ${where}
     ORDER BY COALESCE(due_date, created_at) ASC
     LIMIT 200`
  ).all();

  return c.json({ tasks: results ?? [] });
});

app.post("/api/tasks", async (c) => {
  const body = await c.req.json().catch(() => ({}));
  const title = String(body.title ?? "").trim();
  const category = String(body.category ?? "Inbox").trim() || "Inbox";
  const due_date = body.due_date ? String(body.due_date) : null;

  if (!title) return c.json({ error: "title_required" }, 400);

  const res = await c.env.DB.prepare(
    `INSERT INTO tasks (title, category, status, due_date)
     VALUES (?, ?, 'Pending', ?)`
  )
    .bind(title, category, due_date)
    .run();

  return c.json({ ok: true, id: res.meta.last_row_id });
});

app.post("/api/tasks/:id/done", async (c) => {
  const id = Number(c.req.param("id"));
  if (!Number.isFinite(id)) return c.json({ error: "bad_id" }, 400);

  await c.env.DB.prepare(`UPDATE tasks SET status='Done' WHERE id=?`).bind(id).run();
  return c.json({ ok: true });
});

// --------
// Habits
// --------
app.get("/api/habits", async (c) => {
  const { results } = await c.env.DB.prepare(
    `SELECT id, name, created_at FROM habits ORDER BY name ASC`
  ).all();
  return c.json({ habits: results ?? [] });
});

app.post("/api/habits", async (c) => {
  const body = await c.req.json().catch(() => ({}));
  const name = String(body.name ?? "").trim();
  if (!name) return c.json({ error: "name_required" }, 400);

  try {
    const res = await c.env.DB.prepare(`INSERT INTO habits (name) VALUES (?)`).bind(name).run();
    return c.json({ ok: true, id: res.meta.last_row_id });
  } catch {
    return c.json({ error: "habit_exists" }, 409);
  }
});

app.post("/api/habits/:id/toggle", async (c) => {
  const id = Number(c.req.param("id"));
  const body = await c.req.json().catch(() => ({}));
  const date = String(body.date ?? "").trim(); // YYYY-MM-DD
  if (!Number.isFinite(id) || !date) return c.json({ error: "bad_request" }, 400);

  // Check exists
  const existing = await c.env.DB.prepare(
    `SELECT id FROM habit_logs WHERE habit_id=? AND date=?`
  ).bind(id, date).first();

  if (existing) {
    await c.env.DB.prepare(`DELETE FROM habit_logs WHERE habit_id=? AND date=?`).bind(id, date).run();
    return c.json({ ok: true, state: "off" });
  }

  await c.env.DB.prepare(
    `INSERT OR IGNORE INTO habit_logs (habit_id, date) VALUES (?, ?)`
  ).bind(id, date).run();
  return c.json({ ok: true, state: "on" });
});

// --------
// Telegram webhook (minimal v1)
// --------
app.post("/telegram/webhook", async (c) => {
  const token = c.env.TELEGRAM_BOT_TOKEN;
  if (!token) return c.json({ error: "missing_bot_token" }, 500);

  const update = await c.req.json().catch(() => null) as any;
  const msg = update?.message?.text?.trim?.() ?? "";
  const chatId = update?.message?.chat?.id;

  if (msg) {
    await c.env.DB.prepare(
      `INSERT INTO tasks (title, category, status) VALUES (?, 'Inbox', 'Pending')`
    ).bind(msg).run();
  }

  // Acknowledge to Telegram quickly
  if (chatId) {
    const payload = { chat_id: chatId, text: "✅ Saved to Life OS (free cloud)." };
    await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload),
    }).catch(() => {});
  }

  return c.json({ ok: true });
});

export default app;

