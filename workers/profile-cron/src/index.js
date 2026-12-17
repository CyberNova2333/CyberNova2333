const DEFAULT_REPOSITORY = "CyberNova2333/CyberNova2333";
const DEFAULT_REF = "main";

/** Cron expression (UTC) -> workflow files to dispatch via workflow_dispatch. */
export const WORKFLOWS_BY_CRON = {
  "23 */6 * * *": ["update-cards.yml"],
  "17 3 * * *": ["snake.yml"],
};

const REPOSITORY_RE = /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/;

export default {
  async scheduled(event, env) {
    const workflows = WORKFLOWS_BY_CRON[event.cron];
    if (!workflows || workflows.length === 0) {
      console.warn(JSON.stringify({ event: "unknown_cron", cron: event.cron }));
      return [];
    }
    const results = [];
    for (const workflow of workflows) {
      results.push(await dispatchWorkflow(env, workflow, event.cron));
    }
    return results;
  },
};

export async function dispatchWorkflow(env, workflow, cron = "manual") {
  const token = env.GITHUB_TOKEN;
  if (!token) {
    throw new Error("GITHUB_TOKEN secret is not configured");
  }
  const repository = env.GITHUB_REPOSITORY || DEFAULT_REPOSITORY;
  if (!REPOSITORY_RE.test(repository)) {
    throw new Error(`Invalid GITHUB_REPOSITORY: ${repository}`);
  }
  const ref = env.GITHUB_REF || DEFAULT_REF;
  const url = `https://api.github.com/repos/${repository}/actions/workflows/${encodeURIComponent(workflow)}/dispatches`;
  const response = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "cybernova-profile-cron",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ ref }),
  });
  if (response.status !== 204) {
    const detail = (await response.text()).slice(0, 200);
    throw new Error(`GitHub workflow dispatch failed for ${workflow}: HTTP ${response.status}${detail ? ` ${detail}` : ""}`);
  }
  console.log(JSON.stringify({ event: "github_workflow_dispatched", workflow, repository, ref, cron }));
  return { workflow, status: response.status };
}
