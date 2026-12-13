import os
import unittest
from unittest.mock import MagicMock, patch

from classificator.word_store import WordStore


class _FakeCursor:
    def __init__(self):
        self.executemany_calls: list[tuple[str, list[tuple[int, int]]]] = []
        self._execute_sql: str | None = None
        self.fetchall_rows: list[list] = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def executemany(self, sql: str, payload: list[tuple[int, int]]) -> None:
        self.executemany_calls.append((sql, payload))

    def execute(self, sql: str) -> None:
        self._execute_sql = sql

    def fetchall(self) -> list[list]:
        return self.fetchall_rows


class _FakeConnection:
    def __init__(self, cursor: _FakeCursor):
        self._cursor = cursor
        self.commit_calls = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def cursor(self):
        return self._cursor

    def commit(self) -> None:
        self.commit_calls += 1


class WordStoreTest(unittest.TestCase):
    def test_update_rarity_levels_chunked_updates_only_rarity_column(self):
        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")
        fake_cursor = _FakeCursor()
        fake_conn = _FakeConnection(fake_cursor)
        store._connect = MagicMock(return_value=fake_conn)

        updates = {
            101: 2,
            102: 5,
            103: 1,
        }
        store.update_rarity_levels_chunked(updates, chunk_size=2)

        self.assertEqual(fake_conn.commit_calls, 1)
        self.assertEqual(len(fake_cursor.executemany_calls), 2)
        self.assertEqual(
            fake_cursor.executemany_calls[0],
            (
                "UPDATE words SET rarity_level = %s WHERE id = %s",
                [(2, 101), (5, 102)],
            ),
        )
        self.assertEqual(
            fake_cursor.executemany_calls[1],
            (
                "UPDATE words SET rarity_level = %s WHERE id = %s",
                [(1, 103)],
            ),
        )
        for _, payload in fake_cursor.executemany_calls:
            for item in payload:
                self.assertEqual(len(item), 2)

    def test_update_rarity_levels_chunked_empty_updates_does_not_connect(self):
        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")
        store._connect = MagicMock()

        store.update_rarity_levels_chunked({}, chunk_size=2)

        store._connect.assert_not_called()

    def test_update_rarity_levels_non_chunked_sends_single_batch(self):
        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")
        fake_cursor = _FakeCursor()
        fake_conn = _FakeConnection(fake_cursor)
        store._connect = MagicMock(return_value=fake_conn)

        updates = {10: 3, 20: 1}
        store.update_rarity_levels(updates)

        self.assertEqual(len(fake_cursor.executemany_calls), 1)
        sql, payload = fake_cursor.executemany_calls[0]
        self.assertEqual(sql, "UPDATE words SET rarity_level = %s WHERE id = %s")
        # Items iteration order is insertion-ordered in modern CPython; accept any ordering.
        self.assertEqual(set(payload), {(3, 10), (1, 20)})
        self.assertEqual(fake_conn.commit_calls, 1)

    def test_update_rarity_levels_chunked_invalid_chunk_size_raises(self):
        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")

        with self.assertRaises(ValueError):
            store.update_rarity_levels_chunked({1: 2}, chunk_size=0)
        with self.assertRaises(ValueError):
            store.update_rarity_levels_chunked({1: 2}, chunk_size=-5)

    def test_validate_update_payload_rejects_non_integer_level(self):
        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")

        with self.assertRaises(TypeError):
            WordStore._validate_update_payload({1: 2.0})
        with self.assertRaises(TypeError):
            WordStore._validate_update_payload({1: "three"})
        with self.assertRaises(TypeError):
            WordStore._validate_update_payload({1: None})

    def test_validate_update_payload_rejects_out_of_range_levels(self):
        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")

        with self.assertRaises(ValueError):
            WordStore._validate_update_payload({1: 0})
        with self.assertRaises(ValueError):
            WordStore._validate_update_payload({1: 6})

    def test_validate_update_payload_accepts_valid_levels(self):
        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")

        # Must not raise for in-range integers.
        WordStore._validate_update_payload({10: 1, 20: 3, 30: 5})
        WordStore._validate_update_payload({1: 1})
        WordStore._validate_update_payload({2: 5})

    def test_update_rarity_levels_empty_updates_skips_connection(self):
        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")
        store._connect = MagicMock()

        store.update_rarity_levels({})

        store._connect.assert_not_called()

    def test_update_rarity_levels_rejects_bool_level_without_connecting(self):
        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")
        store._connect = MagicMock()

        # bool is an int subclass; the validator must reject it explicitly
        # and fail fast before any database connection is attempted.
        with self.assertRaises(TypeError):
            store.update_rarity_levels({1: True})
        with self.assertRaises(TypeError):
            store.update_rarity_levels({1: False})
        store._connect.assert_not_called()

    def test_fetch_all_words_parses_rows_into_word_objects(self):
        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")
        fake_cursor = _FakeCursor()
        fake_conn = _FakeConnection(fake_cursor)
        store._connect = MagicMock(return_value=fake_conn)
        fake_cursor.fetchall_rows = [[1, "alpha", "noun"], [2, "beta", "verb"]]

        words = store.fetch_all_words()

        self.assertEqual(len(words), 2)
        self.assertEqual(words[0].word_id, 1)
        self.assertEqual(words[0].word, "alpha")
        self.assertEqual(words[0].type, "noun")
        self.assertEqual(words[1].word_id, 2)
        self.assertEqual(words[1].word, "beta")
        self.assertEqual(words[1].type, "verb")

    def test_fetch_all_word_levels_parses_rows_into_word_level_objects(self):
        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")
        fake_cursor = _FakeCursor()
        fake_conn = _FakeConnection(fake_cursor)
        store._connect = MagicMock(return_value=fake_conn)
        fake_cursor.fetchall_rows = [[10, 3, "om", "N"], [20, 5, "a", "V"]]

        levels = store.fetch_all_word_levels()

        self.assertEqual(len(levels), 2)
        self.assertEqual((levels[0].word, levels[0].type), ("om", "N"))
        self.assertEqual(levels[0].word_id, 10)
        self.assertEqual(levels[0].rarity_level, 3)
        self.assertEqual(levels[1].word_id, 20)
        self.assertEqual(levels[1].rarity_level, 5)

    def test_fetch_all_words_empty_table_returns_empty_list(self):
        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")
        fake_cursor = _FakeCursor()
        fake_conn = _FakeConnection(fake_cursor)
        store._connect = MagicMock(return_value=fake_conn)
        fake_cursor.fetchall_rows = []

        words = store.fetch_all_words()

        self.assertEqual(words, [])

    def test_connect_raises_runtime_error_when_psycopg_missing(self):
        import sys

        prev_value = sys.modules.get("psycopg")
        sys.modules["psycopg"] = None
        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")
        try:
            with self.assertRaises(RuntimeError) as ctx:
                store._connect()
            self.assertIn("Missing dependency 'psycopg'", str(ctx.exception))
        finally:
            if prev_value is None:
                sys.modules.pop("psycopg", None)
            elif prev_value is not None:
                sys.modules["psycopg"] = prev_value

    def test_connect_propagates_connection_error_via_sys_modules(self):
        import sys

        fake_psycopg = MagicMock()
        fake_psycopg.connect.side_effect = ConnectionError("simulated connection failure")

        store = WordStore(db_url="postgresql://example.invalid/db", db_user="u", db_password="p")
        sys.modules["psycopg"] = fake_psycopg
        try:
            with self.assertRaises(ConnectionError):
                store._connect()
            self.assertTrue(fake_psycopg.connect.called)
        finally:
            del sys.modules["psycopg"]

    def test_init_resolves_credentials_and_preserves_explicit_empty_password(self):
        saved = {k: os.environ.get(k) for k in (
            "SUPABASE_DB_URL", "SUPABASE_DB_USER", "SUPABASE_DB_PASSWORD"
        )}
        for k in saved:
            os.environ.pop(k, None)
        try:
            # No env: empty url/user fall through to hardcoded defaults, but an
            # explicitly empty password is a meaningful value (no password) and is
            # preserved via the `is not None` check, not collapsed away.
            store = WordStore(db_url="", db_user="", db_password="")
            self.assertEqual(store.db_url, "postgresql://localhost:5432/postgres")
            self.assertEqual(store.db_user, "postgres")
            self.assertEqual(store.db_password, "")
            # Env present: empty url/user resolve from env, while the explicit empty
            # password still wins over the env var.
            with patch.dict(os.environ, {
                "SUPABASE_DB_URL": "env-url",
                "SUPABASE_DB_USER": "env-user",
                "SUPABASE_DB_PASSWORD": "env-pass",
            }):
                store = WordStore(db_url="", db_user="", db_password="")
                self.assertEqual(store.db_url, "env-url")
                self.assertEqual(store.db_user, "env-user")
                self.assertEqual(store.db_password, "")
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


if __name__ == "__main__":
    unittest.main()


def test_guarded_update_aborts_on_stale_second_chunk():
    import pytest
    from classificator.models import WordLevel

    cursor = _FakeCursor()
    connection = _FakeConnection(cursor)
    store = WordStore()
    store._connect = MagicMock(return_value=connection)
    expected = {1: WordLevel(1, 3, "om", "N"), 2: WordLevel(2, 4, "casă", "N")}

    def execute(sql, payload):
        assert "rarity_level IS NOT DISTINCT FROM %s" in sql
        assert "word = %s" in sql and "type IS NOT DISTINCT FROM %s" in sql
        cursor.executemany_calls.append((sql, payload))
        cursor.rowcount = 1 if payload == [(1, 1, 3, "om", "N")] else 0

    cursor.executemany = execute
    with pytest.raises(RuntimeError, match="changed"):
        store.update_rarity_levels_chunked({1: 1, 2: 2}, chunk_size=1, expected=expected)
    assert len(cursor.executemany_calls) == 2
    assert cursor.executemany_calls[1][1] == [(2, 2, 4, "casă", "N")]
    assert connection.commit_calls == 0
