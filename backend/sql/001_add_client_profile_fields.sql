-- Migration additive sans perte de données pour la table clients.
-- Sûre à exécuter sur une base PostgreSQL existante créée par scripts.init_db.

ALTER TABLE clients
    ADD COLUMN IF NOT EXISTS email VARCHAR(255),
    ADD COLUMN IF NOT EXISTS telephone VARCHAR(30),
    ADD COLUMN IF NOT EXISTS adresse VARCHAR(255),
    ADD COLUMN IF NOT EXISTS date_naissance DATE;
