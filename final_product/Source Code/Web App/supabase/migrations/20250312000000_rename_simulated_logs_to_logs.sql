-- Rename table "simulated logs" to "logs"
-- Run this in Supabase SQL Editor (or via Supabase CLI) after updating the backend to use "logs".
-- Use only the line that matches your actual table name in the database.

-- If your table is named with an underscore (simulated_logs):
ALTER TABLE simulated_logs RENAME TO logs;

-- If your table was created with a space in the name ("simulated logs"), use this instead and comment out the line above:
-- ALTER TABLE "simulated logs" RENAME TO logs;
