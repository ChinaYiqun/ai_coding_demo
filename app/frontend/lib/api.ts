import type {
  CandidateProject,
  CandidateReport,
  DecisionPath,
  DeploymentPlan,
  Handoff,
  IdeaCreate,
  IdeaResource,
  JobStatus,
  ParsedRequirement,
  RefinedRequirement,
  UserDecision,
} from "./types";

function backendBase(): string {
  if (typeof window === "undefined") {
    return process.env.BACKEND_URL || process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:7777";
  }
  return process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:7777";
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${backendBase()}${path}`;
  const res = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    let detail = text;
    try {
      const json = JSON.parse(text);
      detail = json.detail || json.message || text;
    } catch {}
    throw new Error(`API ${res.status} ${path}: ${detail}`);
  }
  return (await res.json()) as T;
}

export const api = {
  createIdea: (body: IdeaCreate) =>
    call<IdeaResource>("/api/ideas", { method: "POST", body: JSON.stringify(body) }),
  getIdea: (id: string) => call<IdeaResource>(`/api/ideas/${id}`),
  parseIdea: (id: string) =>
    call<ParsedRequirement>(`/api/ideas/${id}/parse`, { method: "POST" }),
  updateParsed: (id: string, body: Partial<ParsedRequirement>) =>
    call<ParsedRequirement>(`/api/ideas/${id}/parsed-requirement`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),
  startSearch: (id: string) =>
    call<JobStatus>(`/api/ideas/${id}/search`, { method: "POST" }),
  getJob: (jobId: string) => call<JobStatus>(`/api/jobs/${jobId}`),
  getCandidates: (id: string) =>
    call<{ items: CandidateProject[] }>(`/api/ideas/${id}/candidates`),
  startScore: (id: string) =>
    call<JobStatus>(`/api/ideas/${id}/score`, { method: "POST" }),
  getReport: (id: string) => call<CandidateReport>(`/api/ideas/${id}/report`),
  decide: (
    id: string,
    body: { selected_project_id: string | null; path: DecisionPath; reason?: string }
  ) =>
    call<{ decision_id: string; next_step: string }>(`/api/ideas/${id}/decision`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  refine: (decisionId: string) =>
    call<RefinedRequirement>(`/api/decisions/${decisionId}/refine`, { method: "POST" }),
  getRefined: (id: string) => call<RefinedRequirement>(`/api/refined-requirements/${id}`),
  handoff: (decisionId: string) =>
    call<Handoff>(`/api/decisions/${decisionId}/handoff`, { method: "POST" }),
  deploy: (decisionId: string, target: "local" | "vps" = "local") =>
    call<DeploymentPlan>(`/api/decisions/${decisionId}/deployment-plan`, {
      method: "POST",
      body: JSON.stringify({ target }),
    }),
  deployForProject: (projectId: string, target: "local" | "vps" = "local") =>
    call<DeploymentPlan>(`/api/projects/${projectId}/deployment-plan`, {
      method: "POST",
      body: JSON.stringify({ target }),
    }),
  getDeploymentPlan: (id: string) => call<DeploymentPlan>(`/api/deployment-plans/${id}`),
  getSettings: () =>
    call<{
      github_token: string;
      openai_api_key: string;
      openai_base_url: string;
      openai_model: string;
    }>("/api/settings"),
  updateSettings: (body: {
    github_token: string;
    openai_api_key: string;
    openai_base_url: string;
    openai_model: string;
  }) =>
    call<{ status: string }>("/api/settings", {
      method: "PUT",
      body: JSON.stringify(body),
    }),
  polishIdea: (text: string) =>
    call<{ text: string; action: "generated" | "polished" }>("/api/assistant/polish-idea", {
      method: "POST",
      body: JSON.stringify({ text }),
    }),
  getParsedRequirement: (id: string) =>
    call<ParsedRequirement>(`/api/ideas/${id}/parsed-requirement`),
  getIdeaDecision: (id: string) =>
    call<UserDecision>(`/api/ideas/${id}/decision`),
  getRefinedByDecision: (decisionId: string) =>
    call<RefinedRequirement>(`/api/decisions/${decisionId}/refined`),
  getHandoffByDecision: (decisionId: string) =>
    call<Handoff>(`/api/decisions/${decisionId}/handoff`),
  getDeploymentByDecision: (decisionId: string, target: "local" | "vps" = "local") =>
    call<DeploymentPlan>(`/api/decisions/${decisionId}/deployment-plan?target=${target}`),
  getDeploymentByProject: (projectId: string, target: "local" | "vps" = "local") =>
    call<DeploymentPlan>(`/api/projects/${projectId}/deployment-plan?target=${target}`),
};

export function exportUrl(
  kind: "refined" | "handoff" | "deployment",
  id: string,
  variant: string
): string {
  const base = backendBase();
  if (kind === "refined") return `${base}/api/refined-requirements/${id}/export?format=${variant}`;
  if (kind === "handoff") return `${base}/api/handoffs/${id}/export?file=${variant}`;
  return `${base}/api/deployment-plans/${id}/files/${variant}`;
}

export async function pollJob(
  jobId: string,
  opts?: { intervalMs?: number; timeoutMs?: number; onProgress?: (logs: string[]) => void }
) {
  const interval = opts?.intervalMs ?? 1500;
  const timeout = opts?.timeoutMs ?? 60000;
  const start = Date.now();
  while (Date.now() - start < timeout) {
    const job = await api.getJob(jobId);
    if (opts?.onProgress && job.progress) {
      opts.onProgress(job.progress);
    }
    if (job.status === "completed") return job;
    if (job.status === "failed") throw new Error(job.error || "job failed");
    await new Promise((r) => setTimeout(r, interval));
  }
  throw new Error("job polling timeout");
}
