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

The latest source changes remain isolated on the remediation branch until PR #156 is reviewed and merged. Production remains on the protected `main` branch.

## CI and Preview evidence

At commit `e8b42a9abf624d55d4b4032f06f6322b432c5547`, GitHub Actions reported:

- `Vercel deployment readiness`: **PASS**
- `Secrets integration guard`: **PASS**
- Locked dependency install, cron-secret tests, Vercel config validation, TypeScript, ESLint, production dependency audit, and Next.js production build: **PASS**

Vercel Preview deployment `dpl_AgwjmuRvmgPRHUjTGcTKBaYWMtcY` reached **READY** for that exact commit. A second Preview build is required to consume the environment variables added after that deployment.

The older `Production gates` workflow is currently disabled manually in GitHub Actions. The new readiness workflow is active, but it does not replace every control in the old workflow's larger matrix. Re-enable the old workflow or migrate its remaining required tests before treating the complete release matrix as enforced.

## Vercel project configuration

### Confirmed configuration

The intended project is `terrell0780-elitze-agentic-security` (Next.js, Node.js 24.x). The production project has these application settings configured directly in Vercel:

- `CRON_SECRET`: encrypted, Production-only; generated specifically for the authenticated scheduled pentest route.
- `ELITZE_AUTH_ENCRYPTION_KEY_ACTIVE`: encrypted, Production-only.
- `ELITZE_TEAM_SESSION_SECRET_ACTIVE`: encrypted, Production-only.
- `ELITZE_INTERNAL_API_KEY_ACTIVE`: encrypted, Production-only.
- `ELITZE_EVIDENCE_SIGNING_SECRET`: encrypted, Production-only.
- `ELITZE_WORKLOAD_TOKEN_SIGNING_SECRET`: encrypted, Production-only for MCP workload-token signing.
- `ELITZE_ALLOWED_ORIGINS`: canonical ELITZE production origins.
- `ELITZE_EMAIL_PROVIDER` and `ELITZE_EMAIL_FROM`: Resend and the verified `elitze.info` sender identity.
- `RESEND_API_KEY`: encrypted, Production-only; new sending-only key restricted to the verified `elitze.info` domain.

Separate encrypted values for authentication, team-session, internal API, evidence signing, and workload-token signing were added for Preview, scoped only to `remediation/vercel-deployment-hardening`. Production and Preview do not share these generated secrets. No secret values are stored in this repository or this handoff.

The Resend sending key is not included in Preview. The authenticated cron secret remains Production-only.

### Known hard blockers — do not fill with guessed values

- **Production PostgreSQL is not configured in the intended Vercel project.** No `DATABASE_URL`, `POSTGRES_URL`, or `POSTGRES_URL_NON_POOLING` was present. The two Neon projects previously visible in the connected account (`workerz-corse-db` and archived `VOIDEZ_LEXIRA`) were deleted at the user's request. The first showed no application tables; the second showed a different/legacy table set. Neither was connected to Production. Provision a new production database for this application's current schema, run and verify repository migrations, create a non-superuser runtime role with `NOBYPASSRLS`, then configure the application and migration connection URLs.
- **Security runner is not fully configured in Vercel.** `ELITZE_SECURITY_RUNNER_URL` and `ELITZE_SECURITY_RUNNER_HMAC_SECRET` still require the actual live Render runner origin and a matching HMAC key. Do not mint a one-sided key or use a placeholder URL.
- Identity-provider, cloud, SIEM, threat-intelligence, and other connector values are optional until those specific integrations are selected and provisioned. Do not add empty placeholders or credentials from unrelated projects.

### Separate Vercel project

The repository is also connected to `elitze-command-center`, a separate Vite project. Its prior READY status came from `echo 'ready'` install/build commands, not a real application build. Its purpose is still unconfirmed; do not delete or redirect it without inspecting its domains, intended role, and integrations.

## Security runner: retain its referenced branch

`render.yaml` currently points the Render runner service at `fix/oidc-runner-live-gate`. That branch is retained because deployment configuration still references it. Do not delete or repoint it until the live Render service's deployed commit, environment, handshake behavior, and control-plane compatibility have been verified. The runner HMAC secret must match between the control plane, runner, and GitHub Actions where configured.

## Branch retention policy

The target repository branch set is three branches:

1. `main` — protected GitHub default and Vercel Production branch.
2. `remediation/vercel-deployment-hardening` — current PR #156 head and release candidate.
3. `fix/oidc-runner-live-gate` — retained until the Render runner has been safely migrated to a verified replacement.

The repository inventory showed 93 branches and one open PR (#156). The other branches are closed-PR or unassociated working branches. Delete them only after checking that no external deployment manifest, integration, open review, or automation still references them. The available GitHub connection in this session is read-only for branch refs, so the branch deletions themselves remain an outstanding manual/API operation; no branch was silently repointed or deleted.

## Production acceptance gates

Before declaring the handoff production-complete, attach evidence for each applicable gate:

- [x] Latest remediation branch has a READY Preview deployment for commit `e8b42a9`.
- [x] Production `CRON_SECRET` is configured as an encrypted, Production-only variable.
- [x] Core authentication, team-session, internal API, evidence-signing, workload-token signing, allowed-origin, and Resend production configuration is present in Vercel.
- [ ] Redeploy Preview after the latest environment changes and smoke-test it.
- [ ] Identify/provision the correct production PostgreSQL database, configure least-privilege connection URLs, apply migrations, and pass runtime-role/RLS checks.
- [ ] After a future Production deployment, verify the scheduled route authenticates and completes.
- [ ] Configure and verify the live runner origin and shared HMAC secret.
- [ ] Re-enable or replace the disabled broader Production gates workflow.
- [ ] Test authentication and cross-tenant negative cases with separate tenant identities.
- [ ] Test configured email, identity-provider, and security integrations against live authorized endpoints.
- [ ] Record backup/restore tests, retention policy, operational RPO/RTO, monitoring, alerting, production smoke tests, and rollback procedure.
- [ ] Review full dependency audit findings; the production-only high-severity audit passed at the CI baseline above.

## Repository cleanup

The PR removes 15 obsolete planning/placeholder files and retains application source, migrations, tests, CI, generated runner evidence wrapper, dated audit/SBOM/license/accessibility evidence, legal documentation, `render.yaml`, and the canonical `docs/LOCKED-PRODUCTION-STATE.md`. Dated evidence remains historical until regenerated.

## Financial and product claims

Do not treat the existence of an ROI/REO/RIO page or a configuration option as measured financial impact. Customer savings, revenue, risk reduction, uptime, effectiveness, and ROI must be populated only from attributable customer evidence and approved assumptions. Keep unsupported figures unknown or unmeasured.

## Final release decision

A passing source build is necessary but insufficient for production sign-off. Keep PR #156 in draft until the post-environment Preview, production database, runner, and deployment-dependent acceptance gates are verified. Do not trigger a Production deployment from this handoff task.
