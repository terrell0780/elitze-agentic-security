import assert from "node:assert/strict";
import { judgeAssistantAnswer } from "../src/lib/elitze-secure/llm-judge.ts";

const previousModel = process.env.ELITZE_LLM_JUDGE_MODEL;
const previousFetch = globalThis.fetch;

try {
  delete process.env.ELITZE_LLM_JUDGE_MODEL;
  const notConfigured = await judgeAssistantAnswer({
    gatewayUrl: "https://gateway.example/v1",
    userPrompt: "Check this claim",
    assistantAnswer: "The claim is supported.",
    retrievedEvidence: "No evidence.",
  });
  assert.equal(notConfigured.status, "NOT_CONFIGURED");
  assert.equal(notConfigured.verdict, null);

  process.env.ELITZE_LLM_JUDGE_MODEL = "judge-test-model";
  globalThis.fetch = async () => new Response(JSON.stringify({
    choices: [{ message: { content: JSON.stringify({
      verdict: "REVIEW",
      score: 72,
      issues: ["Evidence is incomplete."],
      rationale: "The answer needs stronger evidence.",
    }) } }],
  }), { status: 200, headers: { "content-type": "application/json" } });

  const evaluated = await judgeAssistantAnswer({
    gatewayUrl: "https://gateway.example/v1/",
    gatewayToken: "test-token",
    userPrompt: "Check this claim",
    assistantAnswer: "The claim is supported.",
    retrievedEvidence: "No evidence.",
  });
  assert.equal(evaluated.status, "EVALUATED");
  assert.equal(evaluated.model, "judge-test-model");
  assert.equal(evaluated.verdict, "REVIEW");
  assert.equal(evaluated.score, 72);
  assert.deepEqual(evaluated.issues, ["Evidence is incomplete."]);

  globalThis.fetch = async () => new Response("not-json", { status: 200 });
  const malformed = await judgeAssistantAnswer({
    gatewayUrl: "https://gateway.example/v1",
    userPrompt: "x",
    assistantAnswer: "y",
    retrievedEvidence: "z",
  });
  assert.equal(malformed.status, "ERROR");
  console.log("SARA LLM Judge self-test: PASS");
} finally {
  globalThis.fetch = previousFetch;
  if (previousModel === undefined) delete process.env.ELITZE_LLM_JUDGE_MODEL;
  else process.env.ELITZE_LLM_JUDGE_MODEL = previousModel;
}
