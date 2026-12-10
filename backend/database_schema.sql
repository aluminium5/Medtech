-- Vruddha Saathi — NHA BIS/TMS mirror + scraped masters
-- PostgreSQL / Supabase compatible
-- Zero raw PII: store only hashed/masked identifiers

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ---------------------------------------------------------------------------
-- Enums
-- ---------------------------------------------------------------------------
CREATE TYPE ration_card_category AS ENUM (
  'AAY', 'PHH', 'YELLOW', 'ORANGE', 'WHITE', 'NONE', 'UNKNOWN'
);

CREATE TYPE hospital_type AS ENUM ('PUBLIC', 'PRIVATE');

CREATE TYPE central_exclusion_type AS ENUM ('CGHS', 'ECHS', 'CAPF', 'NONE');

CREATE TYPE pathway_type AS ENUM ('A_OPTIMAL', 'B_GOVT_FALLBACK');

CREATE TYPE verification_method AS ENUM ('DIGILOCKER', 'OCR_FALLBACK', 'MANUAL');

-- ---------------------------------------------------------------------------
-- 1. uidai_demographic_index (Age & Residency — no raw Aadhaar)
-- ---------------------------------------------------------------------------
CREATE TABLE uidai_demographic_index (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  aadhaar_hash      CHAR(64) NOT NULL UNIQUE,          -- SHA-256 of Aadhaar
  masked_aadhaar    VARCHAR(14) NOT NULL,              -- XXXX-XXXX-1234
  dob               DATE NOT NULL,
  gender            CHAR(1) CHECK (gender IN ('M','F','O')),
  state_code        CHAR(2) NOT NULL,
  district_code     VARCHAR(6) NOT NULL,
  verified_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  source            verification_method NOT NULL DEFAULT 'DIGILOCKER',
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_uidai_state_district ON uidai_demographic_index (state_code, district_code);
CREATE INDEX idx_uidai_dob ON uidai_demographic_index (dob);

-- ---------------------------------------------------------------------------
-- 2. nfsa_state_pds_registry (Ration Card → entitlement rules)
-- ---------------------------------------------------------------------------
CREATE TABLE nfsa_state_pds_registry (
  id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  state_code            CHAR(2) NOT NULL,
  ration_category       ration_card_category NOT NULL,
  unlocks_pmjay         BOOLEAN NOT NULL DEFAULT false,
  unlocks_state_scheme  BOOLEAN NOT NULL DEFAULT false,
  state_scheme_code     VARCHAR(32),                   -- e.g. MJPJAY, CMCHIS
  entitlement_notes     TEXT,
  effective_from        DATE NOT NULL DEFAULT CURRENT_DATE,
  effective_to          DATE,
  UNIQUE (state_code, ration_category, effective_from)
);

CREATE INDEX idx_pds_state_cat ON nfsa_state_pds_registry (state_code, ration_category);

-- ---------------------------------------------------------------------------
-- 3. secc_2011_deprivation_master
-- ---------------------------------------------------------------------------
CREATE TABLE secc_2011_deprivation_master (
  id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  household_hash        CHAR(64) NOT NULL UNIQUE,
  is_rural              BOOLEAN NOT NULL,
  deprivation_flags     TEXT[] NOT NULL DEFAULT '{}',  -- D1–D5, D7
  urban_occupation_code SMALLINT,                      -- 11 eligible categories
  state_code            CHAR(2) NOT NULL,
  district_code         VARCHAR(6),
  eligible_60_69        BOOLEAN NOT NULL DEFAULT false,
  updated_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_secc_state ON secc_2011_deprivation_master (state_code);
CREATE INDEX idx_secc_eligible ON secc_2011_deprivation_master (eligible_60_69) WHERE eligible_60_69;

-- ---------------------------------------------------------------------------
-- 4. welfare_labor_registries
-- ---------------------------------------------------------------------------
CREATE TABLE welfare_labor_registries (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  beneficiary_hash  CHAR(64) NOT NULL,
  registry_type     VARCHAR(32) NOT NULL CHECK (
    registry_type IN ('BOCW', 'ESHRAM', 'ASHA', 'ANGANWADI', 'ESIC')
  ),
  registration_id_masked VARCHAR(32),
  state_code        CHAR(2),
  active            BOOLEAN NOT NULL DEFAULT true,
  verified_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (beneficiary_hash, registry_type)
);

CREATE INDEX idx_welfare_type ON welfare_labor_registries (registry_type) WHERE active;

-- ---------------------------------------------------------------------------
-- 5. central_govt_exclusion_registry (CGHS / ECHS / CAPF forfeiture guardrail)
-- ---------------------------------------------------------------------------
CREATE TABLE central_govt_exclusion_registry (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  beneficiary_hash  CHAR(64) NOT NULL UNIQUE,
  exclusion_type    central_exclusion_type NOT NULL DEFAULT 'NONE',
  card_masked       VARCHAR(32),
  active            BOOLEAN NOT NULL DEFAULT true,
  -- CRITICAL: opting into Ayushman Vay Vandana permanently forfeits this cover
  vay_vandana_opted BOOLEAN NOT NULL DEFAULT false,
  opted_at          TIMESTAMPTZ,
  notes             TEXT,
  updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_exclusion_active ON central_govt_exclusion_registry (exclusion_type)
  WHERE active AND exclusion_type <> 'NONE';

-- ---------------------------------------------------------------------------
-- 6a. hbp_packages (TMS billing master — scraped)
-- ---------------------------------------------------------------------------
CREATE TABLE hbp_packages (
  id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  package_code          VARCHAR(32) NOT NULL,
  package_name          TEXT NOT NULL,
  specialty             VARCHAR(128) NOT NULL,
  procedure_type        VARCHAR(64),                   -- surgical / medical / unspecified
  tier1_rate_inr        INTEGER NOT NULL DEFAULT 0,
  tier2_rate_inr        INTEGER NOT NULL DEFAULT 0,
  tier3_rate_inr        INTEGER NOT NULL DEFAULT 0,
  pre_hosp_days         SMALLINT NOT NULL DEFAULT 3,
  post_hosp_days        SMALLINT NOT NULL DEFAULT 15,
  includes_implants     BOOLEAN NOT NULL DEFAULT false,
  state_scheme_code     VARCHAR(32) NOT NULL DEFAULT 'PMJAY',
  is_unspecified_pkg    BOOLEAN NOT NULL DEFAULT false, -- Unspecified Surgical ≤ ₹1L
  exclusions            TEXT[] NOT NULL DEFAULT '{}',
  source_url            TEXT,
  scraped_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (package_code, state_scheme_code)
);

CREATE INDEX idx_hbp_specialty ON hbp_packages (specialty);
CREATE INDEX idx_hbp_scheme ON hbp_packages (state_scheme_code);
CREATE INDEX idx_hbp_name_trgm ON hbp_packages USING gin (to_tsvector('english', package_name));

-- ---------------------------------------------------------------------------
-- 6b. empanelled_hospitals (hospital directory — scraped)
-- ---------------------------------------------------------------------------
CREATE TABLE empanelled_hospitals (
  id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  hospital_id           VARCHAR(32) NOT NULL,
  hospital_name         TEXT NOT NULL,
  state_code            CHAR(2) NOT NULL,
  district              VARCHAR(64) NOT NULL,
  hospital_type         hospital_type NOT NULL,
  nabh_accredited       BOOLEAN NOT NULL DEFAULT false,
  active_specialties    TEXT[] NOT NULL DEFAULT '{}',
  address               TEXT,
  pincode               VARCHAR(10),
  schemes               TEXT[] NOT NULL DEFAULT '{PMJAY}',
  active                BOOLEAN NOT NULL DEFAULT true,
  source_url            TEXT,
  scraped_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (hospital_id, state_code)
);

CREATE INDEX idx_hosp_state_dist ON empanelled_hospitals (state_code, district);
CREATE INDEX idx_hosp_type ON empanelled_hospitals (hospital_type);
CREATE INDEX idx_hosp_specialties ON empanelled_hospitals USING gin (active_specialties);

-- ---------------------------------------------------------------------------
-- 7. private_insurance_cis_master (IRDAI CIS — scraped)
-- ---------------------------------------------------------------------------
CREATE TABLE private_insurance_cis_master (
  id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  insurer_name          VARCHAR(128) NOT NULL,
  product_name          TEXT NOT NULL,
  product_uin           VARCHAR(64),
  sum_insured_min_inr   INTEGER,
  sum_insured_max_inr   INTEGER,
  senior_copay_pct      NUMERIC(5,2) NOT NULL DEFAULT 0,  -- 20–30% typical
  room_rent_cap_inr     INTEGER,                          -- NULL = no cap / actual
  room_rent_pct_si      NUMERIC(5,2),                     -- % of SI if proportionate
  ped_waiting_months    SMALLINT NOT NULL DEFAULT 0,
  pre_hosp_days         SMALLINT NOT NULL DEFAULT 30,
  post_hosp_days        SMALLINT NOT NULL DEFAULT 60,
  is_super_topup        BOOLEAN NOT NULL DEFAULT false,
  deductible_inr        INTEGER DEFAULT 0,
  sub_limits            JSONB NOT NULL DEFAULT '{}',
  exclusions            TEXT[] NOT NULL DEFAULT '{}',
  cis_source_url        TEXT,
  scraped_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (insurer_name, product_name)
);

CREATE INDEX idx_cis_insurer ON private_insurance_cis_master (insurer_name);
CREATE INDEX idx_cis_senior ON private_insurance_cis_master (senior_copay_pct);

-- ---------------------------------------------------------------------------
-- User session (ephemeral eligibility snapshot — no raw PII)
-- ---------------------------------------------------------------------------
CREATE TABLE eligibility_sessions (
  id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_token_hash    CHAR(64) NOT NULL UNIQUE,
  age_years             SMALLINT NOT NULL,
  state_code            CHAR(2) NOT NULL,
  district_code         VARCHAR(6),
  gender                CHAR(1),
  ration_category       ration_card_category NOT NULL DEFAULT 'UNKNOWN',
  has_pmjay             BOOLEAN NOT NULL DEFAULT false,
  has_abha              BOOLEAN NOT NULL DEFAULT false,
  pmjay_id_masked       VARCHAR(32),
  exclusion_type        central_exclusion_type NOT NULL DEFAULT 'NONE',
  welfare_flags         TEXT[] NOT NULL DEFAULT '{}',
  secc_eligible         BOOLEAN NOT NULL DEFAULT false,
  private_policies      JSONB NOT NULL DEFAULT '[]',
  verification_method   verification_method NOT NULL,
  created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
  expires_at            TIMESTAMPTZ NOT NULL DEFAULT (now() + INTERVAL '24 hours')
);

CREATE INDEX idx_session_expires ON eligibility_sessions (expires_at);

-- ---------------------------------------------------------------------------
-- Optimization runs (Pathway A / B outputs)
-- ---------------------------------------------------------------------------
CREATE TABLE optimization_runs (
  id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id            UUID NOT NULL REFERENCES eligibility_sessions(id) ON DELETE CASCADE,
  ailment_query         TEXT NOT NULL,
  matched_package_code  VARCHAR(32),
  estimated_bill_inr    INTEGER NOT NULL,
  pathway_a             JSONB NOT NULL,   -- deterministic calculator output
  pathway_b             JSONB NOT NULL,
  recommended           pathway_type NOT NULL,
  veto_messages         TEXT[] NOT NULL DEFAULT '{}',
  created_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_opt_session ON optimization_runs (session_id);

-- ---------------------------------------------------------------------------
-- Scraper run log
-- ---------------------------------------------------------------------------
CREATE TABLE scraper_runs (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  scraper_name      VARCHAR(64) NOT NULL,
  status            VARCHAR(16) NOT NULL CHECK (status IN ('running','success','failed')),
  records_upserted  INTEGER NOT NULL DEFAULT 0,
  error_message     TEXT,
  started_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
  finished_at       TIMESTAMPTZ
);

-- ---------------------------------------------------------------------------
-- Seed: Maharashtra PDS entitlement rules (illustrative official mapping)
-- ---------------------------------------------------------------------------
INSERT INTO nfsa_state_pds_registry
  (state_code, ration_category, unlocks_pmjay, unlocks_state_scheme, state_scheme_code, entitlement_notes)
VALUES
  ('MH', 'AAY',    true,  true,  'MJPJAY', 'Antyodaya — full PM-JAY + MJPJAY'),
  ('MH', 'PHH',    true,  true,  'MJPJAY', 'Priority household — PM-JAY + MJPJAY'),
  ('MH', 'YELLOW', true,  true,  'MJPJAY', 'Maharashtra Yellow card — universal MJPJAY + PM-JAY'),
  ('MH', 'ORANGE', true,  true,  'MJPJAY', 'Maharashtra Orange card — universal MJPJAY + PM-JAY'),
  ('MH', 'WHITE',  true,  true,  'MJPJAY', 'Maharashtra White card — universal MJPJAY + PM-JAY'),
  ('MH', 'NONE',   false, false, NULL,     'No ration category — check SECC / age ≥70 Vay Vandana'),
  ('RJ', 'AAY',    true,  true,  'CHIRANJEEVI', 'Rajasthan Chiranjeevi'),
  ('RJ', 'PHH',    true,  true,  'CHIRANJEEVI', 'Rajasthan Chiranjeevi'),
  ('TN', 'AAY',    true,  true,  'CMCHIS', 'Tamil Nadu CMCHIS'),
  ('TN', 'PHH',    true,  true,  'CMCHIS', 'Tamil Nadu CMCHIS');

-- Unspecified Surgical Package placeholder
INSERT INTO hbp_packages
  (package_code, package_name, specialty, procedure_type, tier1_rate_inr, tier2_rate_inr, tier3_rate_inr,
   is_unspecified_pkg, state_scheme_code)
VALUES
  ('USP001', 'Unspecified Surgical Package', 'General Surgery', 'unspecified',
   100000, 100000, 100000, true, 'PMJAY');
