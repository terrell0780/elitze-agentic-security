/**
 * Server-only environment secret access.
 * Never return values in errors, logs, telemetry, or serialized responses.
 * Import only from server-side modules; never from client components.
 */
export class MissingSecretError extends Error {
  readonly variableName: string;
  constructor(variableName: string) {
    super(`Required secret is not configured: ${variableName}`);
    this.name = "MissingSecretError";
    this.variableName = variableName;
  }
}

const SECRET_NAME = /^[A-Z][A-Z0-9_]*$/;

export function getRequiredSecret(name: string): string {
  if (!SECRET_NAME.test(name) || name.startsWith("NEXT_PUBLIC_")) {
    throw new Error("Invalid server secret variable name.");
  }
  const value = process.env[name]?.trim();
  if (!value) throw new MissingSecretError(name);
  return value;
}

export function getOptionalSecret(name: string): string | undefined {
  if (!SECRET_NAME.test(name) || name.startsWith("NEXT_PUBLIC_")) {
    throw new Error("Invalid server secret variable name.");
  }
  const value = process.env[name]?.trim();
  return value || undefined;
}

/** Return only variable names and presence states; never return secret values. */
export function inspectSecretPresence(names: readonly string[]) {
  return names.map((name) => {
    if (!SECRET_NAME.test(name) || name.startsWith("NEXT_PUBLIC_")) {
      return { name, status: "invalid_name" as const };
    }
    return {
      name,
      status: process.env[name]?.trim() ? "present_unverified" as const : "missing" as const,
    };
  });
}
