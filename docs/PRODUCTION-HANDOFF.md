# ELITZE production handoff

**Purpose:** deployment and operational handoff for the current Next.js application and its associated security-runner tier. This is a release checklist, not a certification or a claim that every external integration is live.

## Source and release baseline

- Repository: `terrell0780/elitze-agentic-security`
- Application: Next.js / React / TypeScript
- Application runtime: Node.js 24.x
- Release branch: `remediation/vercel-deployment-hardening`
- Pull request: [#156 — Vercel deployment hardening](https://github.com/terrell0780/elitze-agentic-security/pull/156)
- Production branch: `main`
- Scheduled Vercel job: `/api/security/pentest`, daily at `00:00 UTC`

All cleanup and readiness changes are isolated on the remediation branch until the PR is reviewed and merged.

## CI evidence

At commit `bc2c2b24f6f4744a536b1adbf5a6dfd63b5fd6d2`, GitHub Actions reported:

- `Vercel deployment readiness`: **PASS**
- `Secrets integration guard`: **PASS**
- Locked dependency install: **PASS**
- Cron-secret behavior self-test (preview optional; production missing/short/valid cases): **PASS**
- Vercel configuration validation: **PASS**
- TypeScript and ESLint: **PASS**
- Production dependency audit (`npm audit --omit=dev --audit-level=high`): **PASS**
- Next.js production build: **PASS**

The final PR-head workflow run completed successfully after the handoff documentation update. No executable code changed in the final documentation-only commit.

The older `Production gates` workflow is currently disabled manually in GitHub Actions. The new readiness workflow is active, but it does not replace every control in the old workflow's larger matrix. Re-enable the old workflow or migrate its remaining required tests before treating the complete release matrix as enforced.

## Mandatory Vercel configuration

### Cron authentication

The cron route requires `CRON_SECRET`. This is now configured as an encrypted, Production-only environment variable on the intended Next.js Vercel project. A fresh 48-byte random value was generated and stored directly in Vercel; it was not written to the repository or printed in this handoff.

The CI self-test verifies that Preview can omit the variable, Production rejects a missing or shorter-than-32-character value, and Production accepts a sufficiently long value. The existing production deployment predates this environment-variable change, so the new value is picked up by the next production deployment. After that deployment, verify the scheduled invocation authenticates and completes as expected.

Do not copy the placeholder from `.env.example` or expose the generated value in logs, tickets, or source control.

### Vercel project ownership and routing

The repository is connected to two Vercel projects:

- `terrell0780-elitze-agentic-security` — intended Next.js project.
- `elitze-command-center` — separate Vite project.

The Vite project's preview reported READY while its configured install/build commands were `echo 'ready'`. That status does **not** prove the Next.js app built or that its API routes and cron endpoint exist. Confirm whether the Vite project is intentional. Verify its root directory, install command, build command, domains, and Git auto-deploy behavior independently; do not infer the correct settings from the repository alone.

The intended Next.js project had no preview deployment visible during the last inspection. Confirm it creates a real Next.js preview for the final PR head before merge.

## Security runner: do not delete or repoint blindly

`render.yaml` currently points the Render runner service at branch `fix/oidc-runner-live-gate`. That branch's latest commit inspected here was dated **2026-10-18**. Compared with `main`, it has diverged: `main` is 314 commits ahead and 11 commits behind that branch.

The branch remains referenced by deployment configuration, so it has deliberately not been deleted or silently changed. Before changing it:

- inspect the live Render service's deployed commit and environment;
- compare runner API/handshake behavior on the referenced branch with current `main`;
- validate compatibility with the Vercel control plane;
- promote a tested runner branch deliberately, then update `render.yaml`.

The runner HMAC secret must match between the control plane, runner, and GitHub Actions where configured. Do not place secret values in this repository.

## Production acceptance gates

Before declaring the handoff production-complete, attach evidence for each applicable gate:

- [ ] Intended Next.js Vercel project builds a real preview from the final PR commit.
- [x] Production `CRON_SECRET` is configured as an encrypted, Production-only variable on the intended Next.js project.
- [ ] After the next production deployment, confirm the scheduled route authenticates and completes as expected.
- [ ] Required Vercel environment variables are inventoried and verified without exporting or disclosing secret values.
- [ ] Database migrations and production runtime-role checks pass against the intended production database.
- [ ] Authentication and cross-tenant negative tests pass with separate tenant identities.
- [ ] Runner handshake succeeds with the configured HMAC key and authorized target scope.
- [ ] Configured email, identity-provider, and security integrations are tested against live authorized endpoints; unconfigured integrations remain explicitly unavailable.
- [ ] Backup/restore tests, retention policy, and operational RPO/RTO are documented.
- [ ] Existing Production gates workflow is re-enabled or its required jobs have been migrated to active workflows.
- [ ] Dependency findings are reviewed. The production-only high-severity audit passed at the CI baseline above; the prior full dependency audit also reported findings, so retain the full audit report and resolve any remaining issues by severity and dependency path.
- [ ] Production smoke tests, response headers, monitoring, alerting, and rollback procedure are recorded.

## Repository cleanup policy

This handoff removes only obsolete planning/placeholder material and repeated one-line lock statements. It retains:

- application source and components;
- database migrations and schema;
- security tests, CI workflows, and the generated runner evidence wrapper;
- dated audit, SBOM, license, and accessibility evidence;
- legal and customer-facing documentation;
- the Render manifest and its currently referenced runner branch;
- the canonical `docs/LOCKED-PRODUCTION-STATE.md`.

Dated SBOM, license inventory, and audit files are historical snapshots; they must not be represented as current inventories without regeneration.

## Financial and product claims

Do not treat the existence of an ROI/REO/RIO page or a configuration option as measured financial impact. Customer savings, revenue, risk reduction, uptime, effectiveness, and ROI must be populated only from attributable customer evidence and approved assumptions. Keep unsupported figures unknown or unmeasured.

## Final release decision

A passing source build is necessary but insufficient for production sign-off. Mark the release complete only after the CI checks on the final PR head and the deployment-dependent acceptance gates above have recorded evidence.
