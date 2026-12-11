-- ============================================================================
-- Migration 001: pipeline tracking tables (Ghala Almasoudi)
--
-- Adds two NEW tables. Amerah Hassanien's five tables (locations, weather,
-- air_quality, flood, solar) are not modified.
--
--   pipeline_runs     one row per dataset per pipeline run: when it ran,
--                     whether it succeeded, and how many rows were fetched,
--                     inserted, updated, left unchanged or rejected.
--   rejected_records  every row that failed validation, stored as JSON with
--                     the reason, so bad data never reaches the serving
--                     tables silently.
--
-- The file is idempotent (IF NOT EXISTS everywhere), so running it again is
-- safe and changes nothing. The migration runner (python -m pipeline.migrate)
-- executes it inside a single transaction: all of it applies, or none of it.
-- ============================================================================

CREATE TABLE IF NOT EXISTS public.pipeline_runs (
    run_id          bigserial    PRIMARY KEY,
    dataset         varchar(20)  NOT NULL,
    location_id     integer      NOT NULL,
    started_at      timestamptz  NOT NULL DEFAULT now(),
    finished_at     timestamptz,
    status          varchar(10)  NOT NULL DEFAULT 'running',
    source_url      text,
    rows_fetched    integer,
    rows_inserted   integer,
    rows_updated    integer,
    rows_unchanged  integer,
    rows_rejected   integer,
    error_message   text,

    CONSTRAINT fk_pipeline_runs_location
        FOREIGN KEY (location_id) REFERENCES public.locations (location_id),
    CONSTRAINT chk_pipeline_runs_dataset
        CHECK (dataset IN ('weather', 'air_quality', 'flood', 'solar')),
    -- success = every row loaded; partial = some rows rejected;
    -- failed = the run stopped with an error (see error_message)
    CONSTRAINT chk_pipeline_runs_status
        CHECK (status IN ('running', 'success', 'partial', 'failed')),
    CONSTRAINT chk_pipeline_runs_counts_non_negative
        CHECK (    coalesce(rows_fetched,   0) >= 0
               AND coalesce(rows_inserted,  0) >= 0
               AND coalesce(rows_updated,   0) >= 0
               AND coalesce(rows_unchanged, 0) >= 0
               AND coalesce(rows_rejected,  0) >= 0),
    CONSTRAINT chk_pipeline_runs_finished_after_start
        CHECK (finished_at IS NULL OR finished_at >= started_at)
);

-- The dashboard and monitoring ask "what was the latest run of dataset X?"
CREATE INDEX IF NOT EXISTS idx_pipeline_runs_dataset_started
    ON public.pipeline_runs (dataset, started_at DESC);


CREATE TABLE IF NOT EXISTS public.rejected_records (
    rejected_id     bigserial    PRIMARY KEY,
    run_id          bigint       NOT NULL,
    dataset         varchar(20)  NOT NULL,
    record          jsonb        NOT NULL,   -- the offending row, as received
    reason          text         NOT NULL,   -- which validation rule failed
    rejected_at     timestamptz  NOT NULL DEFAULT now(),

    CONSTRAINT fk_rejected_records_run
        FOREIGN KEY (run_id) REFERENCES public.pipeline_runs (run_id)
        ON DELETE CASCADE,
    CONSTRAINT chk_rejected_records_dataset
        CHECK (dataset IN ('weather', 'air_quality', 'flood', 'solar'))
);

CREATE INDEX IF NOT EXISTS idx_rejected_records_run
    ON public.rejected_records (run_id);
