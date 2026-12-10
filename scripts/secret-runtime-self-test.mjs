import assert from "node:assert/strict";
import { getOptionalSecret, getRequiredSecret, inspectSecretPresence, MissingSecretError } from "../src/lib/elitze-secure/secret-runtime.ts";

const key = "ELITZE_SECRET_RUNTIME_SELF_TEST";
delete process.env[key];
assert.equal(getOptionalSecret(key), undefined);
assert.throws(() => getRequiredSecret(key), (error) => error instanceof MissingSecretError && error.message.includes(key));
process.env[key] = "test-value-not-a-real-credential";
assert.equal(getRequiredSecret(key), "test-value-not-a-real-credential");
assert.deepEqual(inspectSecretPresence([key]), [{ name: key, status: "present_unverified" }]);
assert.throws(() => getRequiredSecret("NEXT_PUBLIC_EXPOSED"), /Invalid server secret variable name/);
delete process.env[key];
console.log("Secret runtime self-test passed.");
