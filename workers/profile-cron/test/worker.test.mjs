import test from "node:test";
import assert from "node:assert/strict";
import worker, { WORKFLOWS_BY_CRON, dispatchWorkflow } from "../src/index.js";

function withFetch(t, handler) {
  const original = globalThis.fetch;
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url, init });
    return handler(url, init);
  };
  t.after(() => {
    globalThis.fetch = original;
  });
  return calls;
}

test("maps each cron expression to its workflow", () => {
  assert.deepEqual(WORKFLOWS_BY_CRON["23 */6 * * *"], ["update-cards.yml"]);
  assert.deepEqual(WORKFLOWS_BY_CRON["17 3 * * *"], ["snake.yml"]);
});

test("dispatches the mapped workflow with bearer token and ref", async (t) => {
  const calls = withFetch(t, async () => new Response(null, { status: 204 }));
  const results = await worker.scheduled(
    { cron: "23 */6 * * *" },
    { GITHUB_TOKEN: "test-token", GITHUB_REPOSITORY: "CyberNova2333/CyberNova2333", GITHUB_REF: "main" },
  );
  assert.deepEqual(results, [{ workflow: "update-cards.yml", status: 204 }]);
  assert.equal(calls.length, 1);
  assert.equal(
    calls[0].url,
    "https://api.github.com/repos/CyberNova2333/CyberNova2333/actions/workflows/update-cards.yml/dispatches",
  );
  assert.equal(calls[0].init.method, "POST");
  assert.equal(calls[0].init.headers.Authorization, "Bearer test-token");
  assert.deepEqual(JSON.parse(calls[0].init.body), { ref: "main" });
});

test("ignores unknown cron expressions", async (t) => {
  const calls = withFetch(t, async () => new Response(null, { status: 204 }));
  const results = await worker.scheduled({ cron: "0 0 * * *" }, { GITHUB_TOKEN: "test-token" });
  assert.deepEqual(results, []);
  assert.equal(calls.length, 0);
});

test("fails clearly when token is missing", async () => {
  await assert.rejects(
    () => dispatchWorkflow({}, "update-cards.yml", "test"),
    /GITHUB_TOKEN secret is not configured/,
  );
});

test("fails on non-204 and does not leak token", async (t) => {
  withFetch(t, async () => new Response("bad credentials", { status: 401 }));
  await assert.rejects(
    () => dispatchWorkflow({ GITHUB_TOKEN: "secret-token-value" }, "snake.yml", "test"),
    (error) => {
      assert.match(error.message, /HTTP 401/);
      assert.doesNotMatch(error.message, /secret-token-value/);
      return true;
    },
  );
});
