-- Install once AFTER V7 and BEFORE import-loc.sql. No historical backfill.
BEGIN;
CREATE TABLE classificator_private.loc6_history (
    event bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    word_id bigint NOT NULL,
    epoch uuid NOT NULL,
    revision bigint NOT NULL,
    level smallint NOT NULL CHECK (level BETWEEN 1 AND 5),
    action text NOT NULL CHECK (action IN ('insert','apply','rollback')),
    package text CHECK (package ~ '^[0-9a-f]{64}$'),
    CHECK ((action='insert') = (package IS NULL)),
    UNIQUE (package, action, word_id)
);
CREATE INDEX ON classificator_private.loc6_history (word_id,event DESC);
CREATE TABLE classificator_private.loc6_receipts (
    package text PRIMARY KEY CHECK (package ~ '^[0-9a-f]{64}$'),
    applied_hash text NOT NULL,
    rollback_hash text
);
REVOKE ALL ON classificator_private.loc6_history, classificator_private.loc6_receipts FROM PUBLIC;

-- V7 inserts both rows in a single data-modifying CTE. Do not certify
-- later additions to the cohort as if they were fresh word inserts.
CREATE FUNCTION classificator_private.capture_loc6() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
    INSERT INTO classificator_private.loc6_history(word_id,epoch,revision,level,action)
    SELECT w.id,c.epoch,w.classificator_revision,w.rarity_level,'insert'
    FROM added w JOIN loc_private.loc6_added_ids a ON a.id=w.id
    CROSS JOIN classificator_private.words_revision_contract c;
    RETURN NULL;
END $$;
CREATE TRIGGER capture_loc6 AFTER INSERT ON public.words
REFERENCING NEW TABLE AS added FOR EACH STATEMENT
EXECUTE FUNCTION classificator_private.capture_loc6();
COMMIT;
