# Universal API & Secrets Integration Agent

A local-first, provider-agnostic tool whose sole responsibility is secure API and secrets integration. It is not a coding assistant or autonomous system agent.

## Capabilities
- Discovers environment-variable references in common source and configuration formats: dotenv, JavaScript/TypeScript, Python, YAML, JSON, TOML, Dockerfiles, GitHub Actions and deployment manifests.
- Reports required variable names only, classifying values as missing, placeholder, or present-but-unverified.
- Detects credential-like material and tracked sensitive filenames without printing matched values.
- Checks whether .env is excluded by Git.
- Generates a blank .env.example from discovered references, refusing to overwrite an existing file without explicit --force.
- Configures a local ignored dotenv file through an explicit confirmation and hidden terminal prompt; refuses tracked or non-ignored destinations, writes with mode 0600, and never prints the supplied value.
- Provides a staged-diff guard and optional pre-commit hook.

## Usage
Requires Python 3.10+ and Git. No third-party dependencies and no network access.

    python3 secret-agent/elitze_secrets_agent.py audit --root .
    python3 secret-agent/elitze_secrets_agent.py template --root . --output .env.example
    python3 secret-agent/elitze_secrets_agent.py configure --root . --name SERVICE_API_KEY --target .env.local
    python3 secret-agent/elitze_secrets_agent.py guard --root .
    python3 -m unittest secret-agent/test_secret_agent.py

The configure command first asks the user to type SET, then prompts for the credential without echoing it. It writes only to a Git-ignored local dotenv file. It does not configure remote secret stores or production environments.

## Safety model
- Scanning is local; no credentials are transmitted to ELITZE, a model, or a provider.
- Secret values are inspected transiently in process memory and are never included in JSON reports or diagnostic output.
- present_unverified means only that a non-placeholder value exists. It is not proof the credential works.
- The tool never creates credentials, rotates/revokes them, writes to external secret stores, modifies production settings, or deploys.
- It does not rewrite application source. It identifies references and generates a safe variable-name template. Provider integration code must be implemented against the actual provider SDK and project architecture, then reviewed and tested.
- Git history scanning is not a substitute for dedicated history remediation. If a secret was committed, revoke/rotate it with the provider after approval, then clean history through an approved procedure. .gitignore does not remove tracked files or history.

## Provider integration contract
Each future provider adapter must declare provider, required variable names, target environment, least-privilege scopes, validation method, and whether validation makes a network request. No network validation runs by default. Any secret-store write, production change, rotation, revocation, or deployment requires explicit authorization.

## Limitations
Detection is heuristic, not a formal parser for every language or manifest dialect. It may miss dynamically constructed variable names and proprietary secret formats. Findings are evidence for review, not a claim of complete detection. This initial release does not write GitHub repository/environment secrets or cloud-provider secrets; those require authenticated provider adapters and a separate approval interaction. Git-history credential detection is incomplete.
