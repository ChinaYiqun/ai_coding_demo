export type DecisionPath = "try_directly" | "fork_and_customize" | "build_from_scratch";

export interface IdeaCreate {
  idea_text: string;
  preferred_stack?: string[];
  prefer_open_source?: boolean;
  need_docker?: boolean;
}

export interface IdeaResource {
  idea_id: string;
  status: string;
  parsed_requirement_id?: string | null;
  search_job_id?: string | null;
  score_job_id?: string | null;
  decision_id?: string | null;
}

export interface ParsedRequirement {
  id: string;
  idea_id: string;
  product_type: string[];
  target_users: string[];
  core_objects: string[];
  core_features: string[];
  ai_capabilities: string[];
  possible_stack: string[];
  search_keywords: string[];
  assumptions: string[];
}

export interface JobStatus {
  job_id: string;
  status: "queued" | "running" | "completed" | "failed";
  result_ref?: string | null;
  error?: string | null;
  progress?: string[];
}

export interface CandidateProject {
  id: string;
  idea_id: string;
  name: string;
  url: string;
  description: string;
  stars: number;
  forks: number;
  last_updated_at: string | null;
  primary_language: string | null;
  tech_stack: string[];
  license: string | null;
  has_dockerfile: boolean;
  has_compose: boolean;
  has_demo: boolean;
  readme_summary: string;
  readme_quality: "high" | "medium" | "low" | "missing";
  issue_activity: "high" | "medium" | "low" | "unknown";
  pr_activity: "high" | "medium" | "low" | "unknown";
}

export interface ProjectScore {
  id: string;
  project_id: string;
  total_score: number;
  feature_match: number;
  activity: number;
  community: number;
  license_score: number;
  docker_score: number;
  docs_score: number;
  stack_match: number;
  complexity: number;
  recommendation: string;
  reasons: string[];
  risks: string[];
  tags: string[];
}

export interface ScoredProject {
  project: CandidateProject;
  score: ProjectScore;
}

export interface CandidateReport {
  idea_id: string;
  summary: string;
  recommended_project_id: string | null;
  projects: ScoredProject[];
  comparison_table: Array<Record<string, string | number | boolean | null>>;
  next_actions: string[];
  notices?: string[];
  legal_notice: string;
}

export interface UserDecision {
  id: string;
  idea_id: string;
  selected_project_id: string | null;
  path: DecisionPath;
  reason: string | null;
}

export interface ImplementationTask {
  title: string;
  scope: string;
  acceptance: string;
}

export interface ApiDraftItem {
  method: string;
  path: string;
  desc: string;
}

export interface DbModel {
  name: string;
  fields: string[];
}

export interface RefinedRequirement {
  id: string;
  idea_id: string;
  decision_id: string;
  prd_markdown: string;
  feature_list: string[];
  user_flows: string[];
  pages: string[];
  api_draft: ApiDraftItem[];
  db_models: DbModel[];
  tasks: ImplementationTask[];
  acceptance_criteria: string[];
  acceptance: string[];
  gap_analysis: string[];
  gap_analysis_existing: string[];
  gap_analysis_missing: string[];
  modules_to_modify: string[];
  modules_to_add: string[];
  risks: string[];
  iteration_plan: { mvp: string[]; p1: string[]; p2: string[] };
  defaults_applied: string[];
}

export interface Handoff {
  id: string;
  decision_id: string;
  refined_requirement_id?: string | null;
  claude_code_prompt: string;
  cursor_tasks: string[];
  issues_md: string;
  implementation_plan_md: string;
}

export interface DeploymentPlan {
  id: string;
  decision_id: string | null;
  project_id: string | null;
  detected_stack: string[];
  has_existing_dockerfile: boolean;
  has_existing_compose: boolean;
  dockerfile: string;
  docker_compose: string;
  env_example: string;
  deploy_readme: string;
  target: "local" | "vps" | "cloud";
  notes?: string[];
  start_command: string;
  stop_command: string;
  logs_command: string;
  troubleshooting: string[];
  legal_notice: string;
}
