const postgres = require('postgres');
const { createClient } = require('@supabase/supabase-js');

// Optional: direct Postgres (DDL + fallback). Requires DATABASE_URL.
const connectionString = process.env.DATABASE_URL;
const sql = connectionString
  ? postgres(connectionString, { ssl: { rejectUnauthorized: false } })
  : null;

// Optional: Supabase client (tried first as primary). SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY.
const supabaseUrl = process.env.SUPABASE_URL?.trim();
const supabaseServiceKey = process.env.SUPABASE_SERVICE_ROLE_KEY?.trim();
const supabase =
  supabaseUrl && supabaseServiceKey
    ? createClient(supabaseUrl, supabaseServiceKey, {
        auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
      })
    : null;

/** At least one DB is configured (before resolve). */
const hasDbConfigured = Boolean(sql || supabase);

/**
 * Single active DB: try Supabase first, then Postgres. No double writes — only this client is used.
 * @type {{ type: 'supabase' | 'postgres', client: any } | null}
 */
let activeDb = null;

/**
 * Resolve which DB to use (Supabase first, then Postgres fallback). Call once at startup.
 * @returns {Promise<{ type: 'supabase' | 'postgres', client: any } | null>}
 */
async function initDb() {
  if (activeDb) return activeDb;

  if (supabase) {
    try {
      const { error } = await supabase.from('server_logs').select('id').limit(1);
      if (!error) {
        activeDb = { type: 'supabase', client: supabase };
        return activeDb;
      }
    } catch (_) {}
  }

  if (sql) {
    try {
      await sql`SELECT 1 AS n`;
      activeDb = { type: 'postgres', client: sql };
      return activeDb;
    } catch (_) {}
  }

  return null;
}

function getActive() {
  return activeDb;
}

module.exports = sql;
module.exports.sql = sql;
module.exports.supabase = supabase;
module.exports.hasDbConfigured = hasDbConfigured;
module.exports.initDb = initDb;
module.exports.getActive = getActive;
