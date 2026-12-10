# Universal API & Secrets Integration Agent

A local-first, provider-agnostic tool whose sole responsibility is secure API and secrets integration. It is not a coding assistant or autonomous system agent.

## Capabilities
- Discovers environment-variable references in source and common configuration files: .env, YAML, JSON, TOML, Dockerfiles, GitHub Actions and deployment manifests.
- Reports required variable names only, classifying values as missing, placeholder, or present-but-unverified.
- Detects credential-like material and tracked sensitive filenames without printing matched values.
- Checks whether .env is excluded by Git.
- Generates a blank .env.example from discovered references, refusing to overwrite an existing file without explicit --force.
- Provides a staged-diff guard for use before commits.

## Usage
Requires Python 3.10+ and Git for repository-aware checks. No third-party dependencies and no network access.

    python3 secret-agent/elitze_secrets_agent.py audit --root .
    python3 secret-agent/elitze_secrets_agent.py template --root . --output .env.example
    python3 secret-agent/elitze_secrets_agent.py guard --root .
    python3 -m unittest secret-agent/test_secret_agent.py

## Safety model
- Scanning is local; no credentials are transmitted to ELITZE, a model, or a provider.
- Secret values are inspected transiently in process memory and are never included in JSON reports or diagnostic output.
- present_unverified means only that a non-placeholder value exists. It is not proof the credential works.
- The tool never creates credentials, rotates/revokes them, writes to external secret stores, modifies production settings, or deploys.
- It does not rewrite application source. It identifies references and generates a safe variable-name template. Integration code must be implemented against the actual provider SDK and project architecture, then reviewed and tested.
- Git history scanning is not a substitute for dedicated history remediation. If a secret was committed, revoke/rotate it with the provider after approval, then clean history through an approved procedure. .gitignore does not remove tracked files or history.

## Provider integration contract
Each future provider adapter must declare provider, required variable names, target environment, least-privilege scopes, validation method, and whether validation makes a network request. No network validation runs by default. Any secret-store write, production change, rotation, revocation, or deployment requires explicit authorization.

## Limitations
Detection is heuristic, not a formal parser for every language or manifest dialect. It may miss dynamically constructed variable names and proprietary secret formats. Findings are evidence for review, not a claim of complete detection. This initial release does not write GitHub repository/environment secrets or cloud-provider secrets; those require authenticated provider-specific adapters and a separate approval interaction.
