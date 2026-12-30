-- Habilita a extensão pgvector para armazenar e buscar embeddings
CREATE EXTENSION IF NOT EXISTS vector;

-- Habilita pgcrypto para geração de UUIDs no banco
CREATE EXTENSION IF NOT EXISTS pgcrypto;