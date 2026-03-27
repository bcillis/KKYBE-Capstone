#!/usr/bin/env node
/**
 * Run schema ensure against DB using backend/.env.
 * Usage (from repo root): node backend/scripts/ensure-schema.js
 * Or from backend: node scripts/ensure-schema.js
 */
const path = require('path');
require('dotenv').config({ path: path.join(__dirname, '../.env') });

const sql = require('../db');
const { ensureSchema } = require('../schema');

async function main() {
  if (!sql) {
    console.error('DATABASE_URL not set in .env');
    process.exit(1);
  }
  try {
    await ensureSchema(sql);
    console.log('Schema ensured: server_logs (and any other tables) created if not existing.');
  } catch (err) {
    console.error('ensureSchema failed:', err.message);
    process.exit(1);
  } finally {
    await sql.end({ timeout: 2 });
  }
}

main();
