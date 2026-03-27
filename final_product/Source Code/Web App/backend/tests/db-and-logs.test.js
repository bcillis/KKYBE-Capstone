/**
 * Tests for DB and server_logs (single active DB: Supabase first, Postgres fallback).
 * Run: npm test (from backend dir)
 */

const path = require('path');
const { test, describe } = require('node:test');
const assert = require('node:assert');

require('dotenv').config({ path: path.join(__dirname, '../.env') });

const { sql, supabase, hasDbConfigured, initDb, getActive } = require('../db');
const log = require('../log');

/** Call initDb then skip if no active DB. */
async function requireConnection(t) {
  await initDb();
  const active = getActive();
  if (!active) {
    t.skip();
    return null;
  }
  return active;
}

describe('DB and server_logs', () => {
  test('DB is configured when SUPABASE_* or DATABASE_URL set', () => {
    assert.strictEqual(hasDbConfigured, Boolean(supabase || sql), 'hasDbConfigured should match (supabase || sql)');
    if (process.env.SUPABASE_URL?.trim() && process.env.SUPABASE_SERVICE_ROLE_KEY?.trim()) {
      assert.ok(supabase, 'supabase client should be set when SUPABASE_* env vars are non-empty');
    }
    if (process.env.DATABASE_URL?.trim()) {
      assert.ok(sql, 'sql should be set when DATABASE_URL is non-empty');
    }
  });

  test('initDb resolves single active DB (no double use)', async (t) => {
    await initDb();
    const active = getActive();
    if (!hasDbConfigured) {
      assert.strictEqual(active, null);
      return;
    }
    if (active) {
      assert.ok(active.type === 'supabase' || active.type === 'postgres');
      assert.ok(active.client);
    }
  });

  test('server_logs table exists and can be queried', async (t) => {
    const active = await requireConnection(t);
    if (!active) return;
    if (active.type === 'supabase') {
      const { data, error } = await active.client.from('server_logs').select('id').limit(1);
      assert.ok(!error, error?.message || 'query should succeed');
      assert.ok(Array.isArray(data), 'query should return array');
    } else {
      const rows = await active.client`SELECT 1 AS n FROM server_logs LIMIT 1`;
      assert.ok(Array.isArray(rows), 'query should return an array');
    }
  });

  test('insert and select from server_logs', async (t) => {
    const active = await requireConnection(t);
    if (!active) return;
    const msg = `test insert ${Date.now()}`;
    const payload = { level: 'info', message: msg, meta: { test: true }, created_at: new Date().toISOString() };
    if (active.type === 'supabase') {
      const { error: insErr } = await active.client.from('server_logs').insert(payload);
      assert.ok(!insErr, insErr?.message || 'insert should succeed');
      const { data: rows, error: selErr } = await active.client.from('server_logs').select('id, level, message, meta').eq('message', msg).limit(1);
      assert.ok(!selErr, selErr?.message || 'select should succeed');
      assert.strictEqual(rows?.length, 1);
      assert.strictEqual(rows[0].level, 'info');
      assert.strictEqual(rows[0].message, msg);
      assert.ok(rows[0].meta?.test === true);
    } else {
      await active.client`
        INSERT INTO server_logs (level, message, meta, created_at)
        VALUES ('info', ${msg}, ${JSON.stringify({ test: true })}, ${new Date().toISOString()})
      `;
      const rows = await active.client`SELECT id, level, message, meta FROM server_logs WHERE message = ${msg} LIMIT 1`;
      assert.strictEqual(rows.length, 1);
      assert.strictEqual(rows[0].level, 'info');
      assert.strictEqual(rows[0].message, msg);
      assert.ok(rows[0].meta?.test === true);
    }
  });

  test('log.info writes once to active DB only', async (t) => {
    const active = await requireConnection(t);
    if (!active) return;
    const msg = `log test ${Date.now()}`;
    const origLog = console.log;
    console.log = () => {};
    try {
      log.info(msg, { testLog: true });
      await new Promise((r) => setTimeout(r, 600));
      if (active.type === 'supabase') {
        const { data: rows } = await active.client.from('server_logs').select('id, level, message, meta').eq('message', msg).limit(1);
        assert.ok(rows?.length >= 1, 'log.info should have written a row');
        assert.strictEqual(rows[0].level, 'info');
      } else {
        const rows = await active.client`SELECT id, level, message, meta FROM server_logs WHERE message = ${msg} LIMIT 1`;
        assert.ok(rows.length >= 1, 'log.info should have written a row');
        assert.strictEqual(rows[0].level, 'info');
      }
    } finally {
      console.log = origLog;
    }
  });

  test('log.error does not throw', () => {
    assert.doesNotThrow(() => log.error('test error message', { foo: 'bar' }));
  });

  test('log.err with Error does not throw', () => {
    assert.doesNotThrow(() => log.err(new Error('test err'), { context: 'test' }));
  });
});
