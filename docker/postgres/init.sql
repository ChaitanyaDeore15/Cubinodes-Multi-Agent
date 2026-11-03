-- PostgreSQL Database Initialization Script for AIBOS
-- Ensures pgvector and UUID extensions are enabled

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Verification notice
DO $$
BEGIN
    RAISE NOTICE 'AIBOS Database Initialized with pgvector and UUID support.';
END $$;
