export type ProxyNode = {
  id: string;
  name: string;
  kind: "proxy" | "chain";
  chain_id: string | null;
  hop_count: number | null;
  node_type: string;
  protocol: string;
  config: Record<string, unknown>;
  server: string | null;
  port: number | null;
  uuid: string | null;
  encryption: string | null;
  security: string | null;
  flow: string | null;
  network: string | null;
  sni: string | null;
  public_key: string | null;
  short_id: string | null;
  client_fingerprint: string | null;
  extra_params: Record<string, unknown>;
  enabled: boolean;
  source_uri?: string | null;
  created_at: string;
  updated_at: string;
};

export type Orchestration = {
  id: string;
  name: string;
  description: string | null;
  token_hint: string;
  subscription_url: string | null;
  nodes: ProxyNode[];
  created_at: string;
  updated_at: string;
};

export type OrchestrationCreated = Orchestration & {
  subscription_token: string;
  subscription_url: string;
};

export type Preview = {
  orchestration_id: string;
  yaml: string;
  subscription_url: string | null;
  aliases: string[];
};

export type ApiError = {
  error?: {
    code?: string;
    message?: string;
    field?: string;
    details?: Array<{ field?: string; message: string }>;
  };
};
