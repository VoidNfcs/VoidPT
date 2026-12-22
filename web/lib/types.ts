export type EgressMode = "warp" | "tor" | "custom" | "clean";
export type HealthLevel = "ok" | "warn" | "bad" | "busy";

export interface HealthIssue {
  level: "warn" | "bad";
  title: string;
  detail: string;
  fix?: string | null;
  fix_label?: string;
}

export interface HealthState {
  status: HealthLevel;
  title: string;
  sub: string;
  issues: HealthIssue[];
}

export interface WarpState {
  installed: boolean;
  bin: string;
  connected: boolean;
  mode: string;
  egress_mode: EgressMode;
  status_text: string;
  adapter_v6: string;
  egress_v6: string;
  egress_ip: string;
  egress_prefix: string;
  is_cf: boolean;
  checking_egress: boolean;
  rotating: boolean;
}

export interface ServicesState {
  keeper_running: boolean;
  guard_running: boolean;
  keeper_task: boolean;
  guard_task: boolean;
  proxy_listening: boolean;
  proxy_port: number;
  firewall_installed: boolean;
  is_admin: boolean;
  auto_resume: boolean;
  keeper_heartbeat: number | null;
  guard_heartbeat: number | null;
}

export interface LaneState {
  pinned_edge: string;
  edge_override: string;
  edge_pool: string[];
  strict_mode: boolean;
  cli_path: string;
  desktop_path: string;
  path_wired: boolean;
  desktop_service_wired: boolean;
  scripts_installed: boolean;
}

export interface StatsState {
  hops: number;
  blacklist_count: number;
  blacklist: string[];
  last_hop: number;
  failed_hops: number;
  backoff_until: number;
  db: { projects: number; sessions: number; messages: number };
  log_size_bytes: number;
}

export interface LogsState {
  guard: string[];
  keeper: string[];
  opencode: string[];
  proxy: string[];
}

export interface EgressState {
  mode: EgressMode;
  warp_scope: "isolated" | "tun";
  custom_proxy: string;
  custom_type: "socks5" | "http";
  custom_pool_count: number;
  custom_current_node: string;
  tor_active: boolean;
  tor_target: string;
  tor_running: boolean;
  clean_endpoints: string[];
  error?: string;
}

export interface ProbeState {
  ok: boolean | null;
  code: string;
  ms: number;
  ts: number;
  checking?: boolean;
}

export interface ProxyState {
  fallback_active?: boolean;
  fallback_age?: number | null;
  errors_5m?: number;
  fallbacks_5m?: number;
  stream_resets_5m?: number;
  active_connections?: number;
  total_requests?: number;
  last_event?: { kind?: string; detail?: string; host?: string; ts?: number } | null;
  [key: string]: unknown;
}

export interface RepairAction {
  ts: number;
  action: string;
  reason: string;
  ok: boolean;
  message: string;
}

export interface AutoRepairState {
  enabled: boolean;
  status: string;
  actions: RepairAction[];
  max_per_hour: number;
}

export interface AppState {
  warp: WarpState;
  services: ServicesState;
  lane: LaneState;
  stats: StatsState;
  logs: LogsState;
  egress: EgressState;
  proxy: ProxyState;
  auto_repair: AutoRepairState;
  probe: ProbeState;
  health: HealthState;
}

export interface BootstrapStep {
  id: "core" | "opencode" | "warp" | "configure";
  title: string;
  description: string;
  state: "ready" | "missing" | "optional";
  required: boolean;
  detail?: string;
}

export interface BootstrapEnvironment {
  warp: boolean;
  opencode_cli: boolean;
  opencode_desktop: boolean;
  scripts_installed: boolean;
  path_wired: boolean;
  keeper_task: boolean;
  guard_task: boolean;
  admin: boolean;
  desktop_wired: boolean;
}

export interface BootstrapState {
  onboarding_complete: boolean;
  ready: boolean;
  needs_setup: boolean;
  environment: BootstrapEnvironment;
  steps: BootstrapStep[];
  version: string;
  install_dir: string;
}

export interface AppMeta {
  name: string;
  version: string;
  author: string;
  author_url: string;
  credits: string;
  credits_url: string;
  license: string;
  tagline: string;
  mode?: "desktop" | "background";
  dashboard_url?: string;
}

export interface ActionResult {
  ok: boolean;
  message: string;
  [key: string]: unknown;
}

export interface CleanEndpointResult {
  endpoint: string;
  latency: number | null;
}

export interface WindowState {
  maximized: boolean;
  frameless?: boolean;
  background?: boolean;
  dashboard_url?: string;
}
