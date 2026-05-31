CREATE TABLE IF NOT EXISTS analyses (
    id          UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    device_id   TEXT NOT NULL,
    filename    TEXT NOT NULL,
    file_size   INTEGER,
    cargo_detectado TEXT,
    overall_score   INTEGER,
    breakdown       JSONB DEFAULT '{}',
    formatting_issues JSONB DEFAULT '[]',
    matching_keywords JSONB DEFAULT '[]',
    missing_keywords  JSONB DEFAULT '[]',
    suggestions       JSONB DEFAULT '[]',
    proximas_acoes    JSONB DEFAULT '[]',
    optimized_resume  TEXT,
    mode          TEXT DEFAULT 'sem_vaga',
    job_description  TEXT DEFAULT '',
    created_at    TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS quotas (
    device_id     TEXT PRIMARY KEY,
    analyses_used INTEGER DEFAULT 0,
    analyses_limit INTEGER DEFAULT 3,
    created_at    TIMESTAMPTZ DEFAULT NOW(),
    updated_at    TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_analyses_device_id ON analyses(device_id);
CREATE INDEX IF NOT EXISTS idx_analyses_created_at ON analyses(created_at DESC);
