-- PostgreSQL schema for later phases. The prototype does not connect to a database. No audio is stored.
CREATE TABLE app_user (id UUID PRIMARY KEY, created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE user_preference (
  user_id UUID PRIMARY KEY REFERENCES app_user(id) ON DELETE CASCADE,
  settings JSONB NOT NULL, updated_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE sign (
  sign_id TEXT PRIMARY KEY, gloss TEXT NOT NULL, meaning TEXT NOT NULL,
  hand_configuration TEXT, movement TEXT, orientation TEXT,
  facial_markers JSONB NOT NULL DEFAULT '[]', context TEXT, animation_ref TEXT NOT NULL,
  validation_status TEXT NOT NULL DEFAULT 'unvalidated-demo'
    CHECK (validation_status IN ('unvalidated-demo','expert-reviewed','validated')),
  source TEXT, licence TEXT, attribution TEXT);
CREATE TABLE sign_review (
  id BIGSERIAL PRIMARY KEY, sign_id TEXT NOT NULL REFERENCES sign(sign_id) ON DELETE CASCADE,
  reviewer_role TEXT NOT NULL CHECK (reviewer_role IN ('deaf-isl-user','isl-expert')),
  reviewer_name TEXT NOT NULL, verdict TEXT NOT NULL CHECK (verdict IN ('approve','reject','revise')),
  comments TEXT, reviewed_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE session_history (
  id UUID PRIMARY KEY, user_id UUID NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
  started_at TIMESTAMPTZ NOT NULL, ended_at TIMESTAMPTZ, captions JSONB);
CREATE TABLE stage_latency (
  id BIGSERIAL PRIMARY KEY, stage TEXT NOT NULL, ms REAL NOT NULL, recorded_at TIMESTAMPTZ NOT NULL DEFAULT now());
