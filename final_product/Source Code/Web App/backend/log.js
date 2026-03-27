/**
 * Custom logger: prints to terminal and writes to server_logs via a single active DB.
 * Uses getActive() only — Supabase-first, Postgres fallback; no double writes.
 */

const { getActive } = require('./db');
const { ensureSchema } = require('./schema');

const LEVELS = ['debug', 'info', 'warn', 'error'];

function formatConsole(level, message, meta) {
  const ts = new Date().toISOString();
  const prefix = `[${ts}] [${level.toUpperCase()}]`;
  if (meta != null && (typeof meta === 'object' && Object.keys(meta).length > 0)) {
    return `${prefix} ${message} ${JSON.stringify(meta)}`;
  }
  return `${prefix} ${message}`;
}

function writeToDb(level, message, meta) {
  const active = getActive();
  if (!active) return;

  const createdAt = new Date().toISOString();
  const dbMeta = meta != null && typeof meta === 'object' ? meta : meta != null ? { value: meta } : null;
  const payload = { level, message, meta: dbMeta, created_at: createdAt };

  if (active.type === 'supabase') {
    active.client
      .from('server_logs')
      .insert(payload)
      .then(() => {})
      .catch((err) => {
        process.stderr.write(`[log.js] Failed to write to server_logs: ${err.message}\n`);
      });
    return;
  }
  if (active.type === 'postgres') {
    const sql = active.client;
    sql`INSERT INTO server_logs (level, message, meta, created_at)
        VALUES (${level}, ${message}, ${dbMeta != null ? JSON.stringify(dbMeta) : null}, ${createdAt})`
      .then(() => {})
      .catch((err) => {
        process.stderr.write(`[log.js] Failed to write to server_logs: ${err.message}\n`);
        if (err.code === '42P01' || /relation "server_logs" does not exist/i.test(err.message)) {
          ensureSchema(active.client).then(() => {}, () => {});
        }
      });
  }
}

function log(level, message, meta) {
  const normalizedLevel = LEVELS.includes(level) ? level : 'info';
  const msg = typeof message === 'string' ? message : String(message);
  const out = formatConsole(normalizedLevel, msg, meta);

  if (normalizedLevel === 'error') {
    console.error(out);
    if (meta && meta.stack) process.stderr.write(meta.stack + '\n');
  } else {
    console.log(out);
  }

  const forDb = meta != null && typeof meta === 'object' ? { ...meta } : meta != null ? { value: meta } : null;
  if (forDb && forDb.stack) forDb.stack = String(forDb.stack).slice(0, 8000);
  writeToDb(normalizedLevel, msg, forDb);
}

module.exports = {
  log,
  info: (message, meta) => log('info', message, meta),
  warn: (message, meta) => log('warn', message, meta),
  error: (message, meta) => log('error', message, meta),
  debug: (message, meta) => log('debug', message, meta),
  err: (err, context) => {
    const message = err && err.message ? err.message : String(err);
    const meta = err && err.stack ? { stack: err.stack, ...(context && { context }) } : context || undefined;
    log('error', message, meta);
  },
};
