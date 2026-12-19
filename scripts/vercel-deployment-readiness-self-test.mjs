import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const readinessScript = path.join(root, "scripts", "vercel-deployment-readiness.mjs");

function runCase(name, { expectedSuccess, vercelEnv, cronSecret }) {
  const env = { ...process.env, VERCEL: "1", VERCEL_ENV: vercelEnv };
  if (cronSecret === undefined) delete env.CRON_SECRET;
  else env.CRON_SECRET = cronSecret;

  const result = spawnSync(process.execPath, [readinessScript], {
    cwd: root,
    env,
    encoding: "utf8",
  });

  assert.ifError(result.error);
  const passed = result.status === 0;
  assert.equal(
    passed,
    expectedSuccess,
    `${name} had unexpected exit code ${result.status}.\nstdout:\n${result.stdout}\nstderr:\n${result.stderr}`,
  );
  return result;
}

runCase("Preview may omit CRON_SECRET", {
  expectedSuccess: true,
  vercelEnv: "preview",
});

const missing = runCase("Production must reject missing CRON_SECRET", {
  expectedSuccess: false,
  vercelEnv: "production",
});
assert.match(missing.stderr, /CRON_SECRET must be configured/);

const short = runCase("Production must reject a short CRON_SECRET", {
  expectedSuccess: false,
  vercelEnv: "production",
  cronSecret: "too-short",
});
assert.match(short.stderr, /at least 32 characters/);

const valid = runCase("Production accepts a sufficiently long CRON_SECRET", {
  expectedSuccess: true,
  vercelEnv: "production",
  cronSecret: "0123456789abcdef0123456789abcdef",
});
assert.match(valid.stdout, /Deployment readiness checks passed/);

console.log("Vercel deployment readiness self-test: PASS (preview optional secret; production missing/short/valid cases)");
