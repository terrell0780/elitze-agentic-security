import fs from "node:fs";
import path from "node:path";

const fail = (message) => {
  console.error(`DEPLOYMENT READINESS FAILED: ${message}`);
  process.exitCode = 1;
};

const vercelPath = "vercel.json";
const packagePath = "package.json";
const vercel = JSON.parse(fs.readFileSync(vercelPath, "utf8"));
const pkg = JSON.parse(fs.readFileSync(packagePath, "utf8"));

if (!pkg.engines?.node?.startsWith("24")) {
  fail("package.json must declare the Node.js 24.x runtime used by the Vercel project.");
}

if (!Array.isArray(vercel.crons) || vercel.crons.length === 0) {
  fail("vercel.json must declare the expected scheduled jobs.");
}

for (const cron of vercel.crons ?? []) {
  if (typeof cron.path !== "string" || !cron.path.startsWith("/api/")) {
    fail(`Cron path must be an absolute /api route: ${String(cron.path)}`);
    continue;
  }
  if (typeof cron.schedule !== "string" || cron.schedule.trim().split(/\\s+/).length !== 5) {
    fail(`Cron schedule must contain five cron fields for ${cron.path}.`);
  }

  const routeFile = path.join("src", "app", cron.path.replace(/^\/+/, ""), "route.ts");
  if (!fs.existsSync(routeFile)) {
    fail(`Configured cron route does not exist: ${routeFile}`);
    continue;
  }

  const route = fs.readFileSync(routeFile, "utf8");
  for (const marker of ["x-vercel-cron-schedule", "CRON_SECRET", "Bearer "]) {
    if (!route.includes(marker)) {
      fail(`Cron route ${routeFile} is missing expected authentication marker: ${marker}`);
    }
  }
}

const cronSecret = process.env.CRON_SECRET?.trim();
if (cronSecret && cronSecret.length < 32) {
  fail("CRON_SECRET must contain at least 32 characters.");
}
if (process.env.VERCEL === "1" && process.env.VERCEL_ENV === "production" && !cronSecret) {
  fail("CRON_SECRET must be configured in the Vercel Production environment before a production build.");
}

if (process.exitCode) {
  process.exit(process.exitCode);
}
console.log("Deployment readiness checks passed.");
