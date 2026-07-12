export type ProxyNode = {
  id: string;
  name: string;
  protocol: string;
  server: string;
  port: number;
  uuid: string;
  encryption: string | null;
  security: string | null;
  flow: string | null;
  network: string | null;
  sni: string | null;
  public_key: string | null;
  short_id: string | null;
  client_fingerprint: string | null;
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
