CREATE TABLE IF NOT EXISTS stats_summary (
  total_reports BIGINT NOT NULL,
  unique_apps BIGINT NOT NULL,
  unique_os BIGINT NOT NULL,
  unique_gpus BIGINT NOT NULL,
  first_month TEXT NOT NULL,
  last_month TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS stats_monthly (
  month TEXT PRIMARY KEY,
  total_reports BIGINT NOT NULL,
  yes_reports BIGINT NOT NULL,
  no_reports BIGINT NOT NULL,
  missing_reports BIGINT NOT NULL
);

CREATE TABLE IF NOT EXISTS stats_app (
  app_id TEXT NOT NULL,
  app_title TEXT,
  total_reports BIGINT NOT NULL,
  yes_reports BIGINT NOT NULL,
  no_reports BIGINT NOT NULL,
  success_rate NUMERIC(6,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS stats_os (
  os TEXT PRIMARY KEY,
  total_reports BIGINT NOT NULL,
  yes_reports BIGINT NOT NULL,
  no_reports BIGINT NOT NULL,
  success_rate NUMERIC(6,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS stats_gpu (
  gpu TEXT PRIMARY KEY,
  total_reports BIGINT NOT NULL,
  yes_reports BIGINT NOT NULL,
  no_reports BIGINT NOT NULL,
  success_rate NUMERIC(6,2) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_stats_app_total_reports ON stats_app (total_reports DESC);
CREATE INDEX IF NOT EXISTS idx_stats_monthly_month ON stats_monthly (month DESC);
