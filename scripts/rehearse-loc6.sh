#!/usr/bin/env bash
# No supplied DSN. Only a disposable, socket-only server owned by this invocation.
set -euo pipefail
cd "$(dirname "$0")/.."
P=${1:?path to propozitii-nostime}
S=${2:?absolute path to post-Muse snapshot.csv}
out=${3:?fresh output directory}
M=$P/src/main/resources/db/migration
B=${LOC6_PGBIN:?directory containing initdb and pg_ctl}
test -s "$P/build/loc5-bootstrap.sql"
test -s "$S"
(cd "$P" && grep ' build/import-loc.sql$' scripts/loc/outputs.sha256 | shasum -a 256 -c -)
mkdir "$out"
socket=$(mktemp -d /tmp/loc6.XXXXXXXX)
"$B/initdb" -D "$socket/data" -E UTF8 --no-locale -U postgres -A trust > "$out/init.log"
trap '"$B/pg_ctl" -D "$socket/data" -m fast -w stop && rm -rf "$socket"' EXIT
"$B/pg_ctl" -D "$socket/data" -l "$out/server.log" -o "-k $socket -c listen_addresses=" -w start
unset PGSERVICE PGSERVICEFILE PGHOSTADDR PGOPTIONS
export LOC6_DSN="host=$socket port=5432 dbname=postgres user=postgres"
sql() { psql -X -q -v ON_ERROR_STOP=1 "$LOC6_DSN" "$@"; }
first=$(sed -n '2s/,.*//p' "$S")
[[ $first =~ ^[0-9]+$ ]]
{
cat "$M"/V[1-5]__*.sql
echo "select setval('words_id_seq',$first,false);"
cat "$P"/build/loc5-bootstrap.sql
echo 'CREATE TEMP TABLE saved(id bigint primary key,word text,type text,level int,rev bigint,digest text);'
echo 'COPY saved FROM STDIN WITH (FORMAT csv,HEADER);'
cat "$S"
echo '\.'
cat <<'SQL'
DO $$ BEGIN
IF EXISTS (select from words w full join saved s using(id) where (w.word,w.type) is distinct from (s.word,s.type)) THEN RAISE EXCEPTION 'identity mismatch'; END IF; END $$;
update words w set rarity_level=s.level from saved s where s.id=w.id;
SQL
cat docs/sql/*human-correction*.sql docs/sql/*row-revisions*.sql "$M"/V[67]__*.sql docs/sql/*loc6.sql
echo 'create temp table before as select * from words;'
cat "$P"/build/import-loc.sql
cat <<'SQL'
DO $$ BEGIN
IF EXISTS (table before except table words) THEN RAISE EXCEPTION 'existing data changed'; END IF;
IF EXISTS (select id from loc_private.loc6_added_ids except select word_id from classificator_private.loc6_history) THEN RAISE EXCEPTION 'missing provenance'; END IF;
END $$;
select (select count(*) from words) persistent,(select count(*) from loc_words) active,
       (select count(*) from generation_words) eligible,(select count(*) from loc_private.loc6_added_ids) added;
SQL
} | sql
sql -c 'COPY (SELECT id FROM public.generation_words) TO STDOUT' > "$out/generation.txt"
python -m classificator.loc6 export "$out"
python -m classificator.loc6 score "$out"
python scripts/loc6_impact.py "$out" "$out/generation.txt" "$P/scripts/loc/export_consumers.py" > "$out/impact.json"
python -m classificator.loc6 dry-run "$out"
