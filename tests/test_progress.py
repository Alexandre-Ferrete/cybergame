"""Estado do jogador (especificação da fase 2, secção 6; PRG-02, PRG-05, NF-06).

Os estados das versões 1 e 2 usados aqui são escritos à mão a partir do
formato da especificação, e não produzidos pelo código em teste.
"""

import copy
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from cyberjogo import progress
from cyberjogo.model import Exercise, Level

NOW = datetime(2026, 1, 5, 10, 0, 0)          # segunda-feira
STAMP = "2026-01-05T10:00:00"
MIDWEEK = datetime(2026, 1, 8, 23, 59, 59)    # quinta-feira da mesma semana
LATER = datetime(2026, 3, 18, 8, 0, 0)        # quarta-feira; a semana começa a 2026-03-16

INVENTORY_KEYS = ("cards", "tools", "flags", "lab_nodes", "titles")


def level(number: int, kind: str = "lesson", exercises: int = 1) -> Level:
    items = tuple(Exercise("truefalse", f"? {n}", answer=True) for n in range(exercises))
    return Level(f"n{number}", 1, number, f"Nível {number}", kind, "tópico", exercises=items)


LEVELS = [level(1), level(2), level(3)]


def new_weekly(current: str) -> dict:
    """Formato de `weekly.new_weekly` (secção 8), escrito à mão."""
    return {"goal": 6, "paused": False, "freezes": 0, "streak": 0, "since_freeze": 0,
            "active_weeks": 0, "current": current, "levels": [], "pause_mark": False,
            "repair": False, "history": []}


def empty_v2(created_at: str = STAMP, current: str = "2026-01-05") -> dict:
    return {
        "schema_version": 2,
        "created_at": created_at,
        "xp": 0,
        "levels": {},
        "world_bosses": {},
        "inventory": {key: [] for key in INVENTORY_KEYS},
        "active_title": None,
        "weekly": new_weekly(current),
        "session": None,
        "ledger": [],
    }


def entry(stars: int, score: float, attempts: int, passed_at, played_at: str) -> dict:
    return {"best_stars": stars, "best_score": score, "attempts": attempts,
            "first_passed_at": passed_at, "last_played_at": played_at}


def v1_state() -> dict:
    """Estado da versão 1 com níveis concluídos fora de ordem, um empate e um falhado."""
    return {
        "schema_version": 1,
        "created_at": "2025-12-01T09:00:00",
        "xp": 50,
        "levels": {
            "m01-n009": entry(2, 1.0, 1, "2025-12-03T10:00:00", "2025-12-03T10:00:00"),
            "m01-n002": entry(1, 0.8, 2, "2025-12-02T10:00:00", "2025-12-04T10:00:00"),
            "m01-n001": entry(2, 0.95, 3, "2025-12-02T10:00:00", "2025-12-05T10:00:00"),
            "m01-n003": entry(0, 0.5, 1, None, "2025-12-06T10:00:00"),
        },
        "ledger": [
            {"ts": "2025-12-02T10:00:00", "event": "level", "ref": "m01-n001", "xp_delta": 10},
            {"ts": "2025-12-02T10:00:00", "event": "level", "ref": "m01-n002", "xp_delta": 10},
            {"ts": "2025-12-03T10:00:00", "event": "level", "ref": "m01-n009", "xp_delta": 20},
            {"ts": "2025-12-05T10:00:00", "event": "level", "ref": "m01-n001", "xp_delta": 10},
        ],
    }


def migrated_v1(current: str) -> dict:
    """O que a especificação manda obter de `v1_state()`."""
    source = v1_state()
    return {
        "schema_version": 2,
        "created_at": source["created_at"],
        "xp": source["xp"],
        "levels": source["levels"],
        "world_bosses": {},
        "inventory": {"cards": ["m01-n001", "m01-n002", "m01-n009"],
                      "tools": [], "flags": [], "lab_nodes": [], "titles": []},
        "active_title": None,
        "weekly": new_weekly(current),
        "session": None,
        "ledger": source["ledger"],
    }


def rich_v2() -> dict:
    """Estado da versão 2 com todas as partes preenchidas."""
    state = empty_v2()
    state["xp"] = 500
    state["levels"] = {
        "n1": entry(2, 1.0, 1, STAMP, STAMP),
        "n5": entry(0, 0.8, 1, STAMP, STAMP),
        "n10": entry(0, 1.0, 1, STAMP, STAMP),
    }
    state["world_bosses"] = {"n10": {"delivered_at": STAMP, "path": "/tmp/n10.md", "grade": "17", "note": "Bom."}}
    state["inventory"] = {"cards": ["n1"], "tools": ["n5"], "flags": ["n5"],
                          "lab_nodes": ["n10"], "titles": ["n10"]}
    state["active_title"] = "n10"
    state["weekly"].update({"streak": 3, "since_freeze": 3, "active_weeks": 4, "levels": ["n1", "n5", "n10"]})
    state["session"] = {"level_id": "n11", "queue": [2, 0], "missed": [0], "saved_at": STAMP}
    state["ledger"] = [
        {"ts": STAMP, "event": "level", "ref": "n1", "xp_delta": 20},
        {"ts": STAMP, "event": "zone_boss", "ref": "n5", "xp_delta": 80},
        {"ts": STAMP, "event": "world_boss", "ref": "n10", "xp_delta": 400},
    ]
    return state


class TestNewState(unittest.TestCase):
    def test_schema_version_is_two(self):
        self.assertEqual(progress.SCHEMA_VERSION, 2)
        self.assertEqual(progress.XP_PER_STAR, 10)

    def test_layout_of_a_new_state(self):
        self.assertEqual(progress.new_state(NOW), empty_v2())

    def test_weekly_starts_on_the_monday_of_the_current_week(self):
        state = progress.new_state(MIDWEEK)
        self.assertEqual(state, empty_v2(created_at="2026-01-08T23:59:59", current="2026-01-05"))

    def test_created_at_has_no_fraction_of_a_second(self):
        state = progress.new_state(datetime(2026, 1, 5, 10, 0, 0, 987654))
        self.assertEqual(state["created_at"], STAMP)

    def test_each_new_state_is_independent(self):
        first, second = progress.new_state(NOW), progress.new_state(NOW)
        first["inventory"]["cards"].append("x")
        first["levels"]["x"] = {}
        first["ledger"].append({})
        self.assertEqual(second, empty_v2())


class TestIsPassed(unittest.TestCase):
    def test_unknown_level_is_not_passed(self):
        self.assertFalse(progress.is_passed(empty_v2(), "n1"))

    def test_lesson_with_first_passed_at_is_passed(self):
        state = empty_v2()
        state["levels"]["n1"] = entry(1, 0.8, 1, STAMP, STAMP)
        self.assertTrue(progress.is_passed(state, "n1"))

    def test_failed_level_is_not_passed(self):
        state = empty_v2()
        state["levels"]["n1"] = entry(0, 0.5, 3, None, STAMP)
        self.assertFalse(progress.is_passed(state, "n1"))

    def test_boss_with_zero_stars_is_passed(self):
        state = empty_v2()
        state["levels"]["n5"] = entry(0, 0.8, 1, STAMP, STAMP)
        self.assertTrue(progress.is_passed(state, "n5"))

    def test_stars_alone_do_not_make_a_level_passed(self):
        state = empty_v2()
        state["levels"]["n1"] = entry(2, 1.0, 1, None, STAMP)
        self.assertFalse(progress.is_passed(state, "n1"))

    def test_best_stars_of_unknown_level_is_zero(self):
        self.assertEqual(progress.best_stars(empty_v2(), "n1"), 0)

    def test_best_stars_reads_the_entry(self):
        state = empty_v2()
        state["levels"]["n1"] = entry(2, 1.0, 1, STAMP, STAMP)
        self.assertEqual(progress.best_stars(state, "n1"), 2)


class TestUnlock(unittest.TestCase):
    def test_only_first_level_open_at_start(self):
        state = progress.new_state(NOW)
        self.assertTrue(progress.is_unlocked(LEVELS, state, "n1"))
        self.assertFalse(progress.is_unlocked(LEVELS, state, "n2"))
        self.assertFalse(progress.is_unlocked(LEVELS, state, "n3"))

    def test_passing_opens_next(self):
        state = progress.new_state(NOW)
        progress.record_result(state, "n1", 0.8, 1, NOW)
        self.assertTrue(progress.is_unlocked(LEVELS, state, "n2"))
        self.assertFalse(progress.is_unlocked(LEVELS, state, "n3"))

    def test_failing_keeps_next_locked(self):
        state = progress.new_state(NOW)
        progress.record_result(state, "n1", 0.5, 0, NOW)
        self.assertFalse(progress.is_unlocked(LEVELS, state, "n2"))

    def test_passed_level_stays_open_for_replay(self):
        state = progress.new_state(NOW)
        progress.record_result(state, "n1", 1.0, 2, NOW)
        self.assertTrue(progress.is_unlocked(LEVELS, state, "n1"))

    def test_unknown_level_raises_key_error(self):
        with self.assertRaises(KeyError):
            progress.is_unlocked(LEVELS, progress.new_state(NOW), "n99")

    def test_first_level_is_open_whatever_its_kind(self):
        levels = [level(5, "zone_boss"), level(6)]
        self.assertTrue(progress.is_unlocked(levels, empty_v2(), "n5"))


class TestUnlockThroughBosses(unittest.TestCase):
    LEVELS = [level(4), level(5, "zone_boss"), level(6), level(10, "world_boss"), level(11)]

    def test_boss_is_locked_until_the_previous_lesson_is_passed(self):
        state = empty_v2()
        self.assertFalse(progress.is_unlocked(self.LEVELS, state, "n5"))
        state["levels"]["n4"] = entry(1, 0.8, 1, STAMP, STAMP)
        self.assertTrue(progress.is_unlocked(self.LEVELS, state, "n5"))

    def test_failed_zone_boss_keeps_the_next_level_locked(self):
        state = empty_v2()
        state["levels"]["n4"] = entry(2, 1.0, 1, STAMP, STAMP)
        state["levels"]["n5"] = entry(0, 0.6, 2, None, STAMP)
        self.assertFalse(progress.is_unlocked(self.LEVELS, state, "n6"))

    def test_passed_zone_boss_opens_the_next_level(self):
        state = empty_v2()
        state["levels"]["n5"] = entry(0, 0.7, 1, STAMP, STAMP)
        self.assertTrue(progress.is_unlocked(self.LEVELS, state, "n6"))

    def test_world_boss_not_delivered_keeps_the_next_level_locked(self):
        state = empty_v2()
        state["levels"]["n6"] = entry(2, 1.0, 1, STAMP, STAMP)
        self.assertTrue(progress.is_unlocked(self.LEVELS, state, "n10"))
        self.assertFalse(progress.is_unlocked(self.LEVELS, state, "n11"))

    def test_delivered_world_boss_opens_the_next_level(self):
        state = empty_v2()
        state["levels"]["n10"] = entry(0, 1.0, 1, STAMP, STAMP)
        self.assertTrue(progress.is_unlocked(self.LEVELS, state, "n11"))

    def test_bosses_recorded_through_rewards_unlock_the_next_level(self):
        from cyberjogo import rewards

        state = progress.new_state(NOW)
        rewards.record_zone_boss(state, "n5", 0.5, False, NOW)
        self.assertFalse(progress.is_passed(state, "n5"))
        self.assertFalse(progress.is_unlocked(self.LEVELS, state, "n6"))
        rewards.record_zone_boss(state, "n5", 0.8, True, NOW)
        self.assertTrue(progress.is_passed(state, "n5"))
        self.assertTrue(progress.is_unlocked(self.LEVELS, state, "n6"))
        self.assertFalse(progress.is_unlocked(self.LEVELS, state, "n11"))
        rewards.record_world_boss(state, "n10", NOW)
        self.assertTrue(progress.is_passed(state, "n10"))
        self.assertTrue(progress.is_unlocked(self.LEVELS, state, "n11"))


class TestRecordResult(unittest.TestCase):
    def test_pays_only_the_improvement(self):
        state = progress.new_state(NOW)
        self.assertEqual(progress.record_result(state, "n1", 0.8, 1, NOW), 10)
        self.assertEqual(progress.record_result(state, "n1", 0.8, 1, NOW), 0)
        self.assertEqual(progress.record_result(state, "n1", 1.0, 2, NOW), 10)
        self.assertEqual(state["xp"], 20)
        self.assertEqual(state["levels"]["n1"]["attempts"], 3)

    def test_two_stars_at_once_pay_twenty(self):
        state = progress.new_state(NOW)
        self.assertEqual(progress.record_result(state, "n1", 1.0, 2, NOW), 20)

    def test_failed_attempt_pays_nothing(self):
        state = progress.new_state(NOW)
        self.assertEqual(progress.record_result(state, "n1", 0.5, 0, NOW), 0)
        self.assertEqual(state["xp"], 0)
        self.assertEqual(state["ledger"], [])
        self.assertIsNone(state["levels"]["n1"]["first_passed_at"])

    def test_worse_attempt_keeps_best(self):
        state = progress.new_state(NOW)
        progress.record_result(state, "n1", 1.0, 2, NOW)
        progress.record_result(state, "n1", 0.5, 0, NOW)
        self.assertEqual(progress.best_stars(state, "n1"), 2)
        self.assertEqual(state["levels"]["n1"]["best_score"], 1.0)
        self.assertTrue(progress.is_passed(state, "n1"))

    def test_entry_and_ledger_written_by_a_first_pass(self):
        state = progress.new_state(NOW)
        progress.record_result(state, "n1", 0.8, 1, NOW)
        self.assertEqual(state["levels"]["n1"], entry(1, 0.8, 1, STAMP, STAMP))
        self.assertEqual(state["ledger"], [{"ts": STAMP, "event": "level", "ref": "n1", "xp_delta": 10}])

    def test_ledger_matches_xp(self):
        state = progress.new_state(NOW)
        progress.record_result(state, "n1", 0.8, 1, NOW)
        progress.record_result(state, "n2", 1.0, 2, NOW)
        progress.record_result(state, "n1", 1.0, 2, NOW)
        progress.record_result(state, "n3", 0.1, 0, NOW)
        self.assertEqual(state["xp"], 40)
        self.assertEqual(sum(e["xp_delta"] for e in state["ledger"]), state["xp"])

    def test_first_pass_puts_the_card_in_the_inventory(self):
        # Equivale a rewards.record_lesson: o cartão de consulta entra no inventário.
        state = progress.new_state(NOW)
        progress.record_result(state, "n1", 0.8, 1, NOW)
        progress.record_result(state, "n2", 0.2, 0, NOW)
        self.assertEqual(state["inventory"]["cards"], ["n1"])


class TestMigrate(unittest.TestCase):
    def test_version_one_becomes_version_two(self):
        self.assertEqual(progress.migrate(v1_state(), LATER), migrated_v1("2026-03-16"))

    def test_xp_levels_ledger_and_created_at_are_preserved(self):
        migrated = progress.migrate(v1_state(), LATER)
        source = v1_state()
        for key in ("xp", "levels", "ledger", "created_at"):
            with self.subTest(key=key):
                self.assertEqual(migrated[key], source[key])

    def test_cards_ordered_by_first_pass_then_id(self):
        migrated = progress.migrate(v1_state(), LATER)
        self.assertEqual(migrated["inventory"]["cards"], ["m01-n001", "m01-n002", "m01-n009"])

    def test_failed_levels_get_no_card(self):
        migrated = progress.migrate(v1_state(), LATER)
        self.assertNotIn("m01-n003", migrated["inventory"]["cards"])

    def test_weekly_starts_fresh_in_the_week_of_the_migration(self):
        migrated = progress.migrate(v1_state(), LATER)
        self.assertEqual(migrated["weekly"], new_weekly("2026-03-16"))

    def test_empty_version_one_state(self):
        source = {"schema_version": 1, "created_at": "2025-12-01T09:00:00", "xp": 0, "levels": {}, "ledger": []}
        self.assertEqual(progress.migrate(source, NOW), empty_v2(created_at="2025-12-01T09:00:00"))

    def test_version_two_is_returned_unchanged(self):
        self.assertEqual(progress.migrate(rich_v2(), LATER), rich_v2())

    def test_migrating_twice_gives_the_same_result(self):
        once = progress.migrate(v1_state(), NOW)
        twice = progress.migrate(copy.deepcopy(once), LATER)
        self.assertEqual(twice, migrated_v1("2026-01-05"))

    def test_migrated_state_keeps_the_xp_invariant(self):
        migrated = progress.migrate(v1_state(), LATER)
        self.assertEqual(migrated["xp"], 50)
        self.assertEqual(migrated["xp"], sum(e["xp_delta"] for e in migrated["ledger"]))


class StateFileCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "sub" / "progresso.json"

    def write(self, data) -> bytes:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        raw = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
        self.path.write_text(raw, encoding="utf-8")
        return self.path.read_bytes()

    def asides(self) -> list:
        return list(self.path.parent.glob("*corrompido*"))

    def assert_set_aside(self, data) -> None:
        self.write(data)
        state, warning = progress.load(self.path, NOW)
        self.assertEqual(state, empty_v2())
        self.assertIsNotNone(warning)
        self.assertIn("corrompido", warning)
        self.assertFalse(self.path.exists())
        self.assertEqual(len(self.asides()), 1)

    def assert_each_set_aside(self, cases) -> None:
        """Cada caso num ficheiro novo, para os ficheiros postos de lado não se misturarem."""
        for label, data in cases:
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as folder:
                    self.path = Path(folder) / "progresso.json"
                    self.assert_set_aside(data)


class TestSaveLoad(StateFileCase):
    def test_missing_file_gives_new_state(self):
        state, warning = progress.load(self.path, NOW)
        self.assertEqual(state, empty_v2())
        self.assertIsNone(warning)

    def test_missing_file_is_not_created_by_load(self):
        progress.load(self.path, NOW)
        self.assertFalse(self.path.exists())

    def test_round_trip(self):
        state = progress.new_state(NOW)
        progress.record_result(state, "n1", 0.8, 1, NOW)
        progress.save(self.path, state)
        loaded, warning = progress.load(self.path, LATER)
        self.assertEqual(loaded, state)
        self.assertIsNone(warning)

    def test_round_trip_of_a_full_version_two_state(self):
        progress.save(self.path, rich_v2())
        loaded, warning = progress.load(self.path, LATER)
        self.assertEqual(loaded, rich_v2())
        self.assertIsNone(warning)

    def test_hand_written_version_two_file_loads_without_warning(self):
        self.write(rich_v2())
        loaded, warning = progress.load(self.path, LATER)
        self.assertEqual(loaded, rich_v2())
        self.assertIsNone(warning)
        self.assertEqual(self.asides(), [])

    def test_save_creates_missing_folders_and_writes_json(self):
        progress.save(self.path, rich_v2())
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), rich_v2())

    def test_save_replaces_the_previous_file(self):
        progress.save(self.path, rich_v2())
        progress.save(self.path, empty_v2())
        loaded, _ = progress.load(self.path, NOW)
        self.assertEqual(loaded, empty_v2())

    def test_text_with_accents_survives_the_round_trip(self):
        state = rich_v2()
        state["world_bosses"]["n10"]["note"] = "Muito bom: ação, coração, à mão."
        progress.save(self.path, state)
        loaded, _ = progress.load(self.path, NOW)
        self.assertEqual(loaded["world_bosses"]["n10"]["note"], "Muito bom: ação, coração, à mão.")

    def test_corrupt_file_is_set_aside(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{isto não é json", encoding="utf-8")
        state, warning = progress.load(self.path, NOW)
        self.assertEqual(state["xp"], 0)
        self.assertIn("corrompido", warning)
        self.assertFalse(self.path.exists())
        self.assertEqual(len(list(self.path.parent.glob("*.corrompido-*"))), 1)

    def test_set_aside_file_keeps_the_original_bytes(self):
        raw = self.write("{isto não é json")
        progress.load(self.path, NOW)
        self.assertEqual(self.asides()[0].read_bytes(), raw)

    def test_wrong_shape_is_set_aside(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text(json.dumps({"schema_version": 99}), encoding="utf-8")
        _, warning = progress.load(self.path, NOW)
        self.assertIsNotNone(warning)


class TestLoadVersionOne(StateFileCase):
    def test_version_one_file_is_migrated_without_warning(self):
        self.write(v1_state())
        state, warning = progress.load(self.path, LATER)
        self.assertIsNone(warning)
        self.assertEqual(state, migrated_v1("2026-03-16"))

    def test_version_one_file_is_not_set_aside_nor_rewritten(self):
        raw = self.write(v1_state())
        progress.load(self.path, LATER)
        self.assertEqual(self.path.read_bytes(), raw)
        self.assertEqual([p.name for p in self.path.parent.iterdir()], ["progresso.json"])

    def test_next_save_rewrites_the_file_as_version_two(self):
        self.write(v1_state())
        state, _ = progress.load(self.path, LATER)
        progress.save(self.path, state)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), migrated_v1("2026-03-16"))

    def test_invalid_version_one_file_is_set_aside(self):
        broken = v1_state()
        broken["levels"] = []
        self.assert_set_aside(broken)

    def test_version_one_with_text_xp_is_set_aside(self):
        broken = v1_state()
        broken["xp"] = "50"
        self.assert_set_aside(broken)


class TestLoadInvalidVersionTwo(StateFileCase):
    """Uma regra da lista "versão 2 válida" por teste."""

    def broken(self, **changes) -> dict:
        state = rich_v2()
        state.update(changes)
        return state

    def without(self, key: str) -> dict:
        state = rich_v2()
        del state[key]
        return state

    def broken_inventory(self, key: str, value=None) -> dict:
        state = rich_v2()
        if value is None:
            del state["inventory"][key]
        else:
            state["inventory"][key] = value
        return state

    def test_state_that_is_not_a_dictionary(self):
        self.assert_set_aside([rich_v2()])

    def test_json_null(self):
        self.assert_set_aside("null")

    def test_empty_file(self):
        self.assert_set_aside("")

    def test_xp_as_text(self):
        self.assert_set_aside(self.broken(xp="500"))

    def test_xp_as_float(self):
        self.assert_set_aside(self.broken(xp=500.5))

    def test_xp_as_bool(self):
        self.assert_set_aside(self.broken(xp=True))

    def test_xp_missing(self):
        self.assert_set_aside(self.without("xp"))

    def test_levels_not_a_dictionary(self):
        self.assert_set_aside(self.broken(levels=[]))

    def test_levels_missing(self):
        self.assert_set_aside(self.without("levels"))

    def test_world_bosses_not_a_dictionary(self):
        self.assert_set_aside(self.broken(world_bosses=[]))

    def test_world_bosses_missing(self):
        self.assert_set_aside(self.without("world_bosses"))

    def test_weekly_not_a_dictionary(self):
        self.assert_set_aside(self.broken(weekly="2026-01-05"))

    def test_weekly_missing(self):
        self.assert_set_aside(self.without("weekly"))

    def test_ledger_not_a_list(self):
        self.assert_set_aside(self.broken(ledger={}))

    def test_ledger_missing(self):
        self.assert_set_aside(self.without("ledger"))

    def test_inventory_not_a_dictionary(self):
        self.assert_set_aside(self.broken(inventory=[]))

    def test_inventory_missing(self):
        self.assert_set_aside(self.without("inventory"))

    def test_inventory_without_one_of_the_five_keys(self):
        self.assert_each_set_aside((key, self.broken_inventory(key)) for key in INVENTORY_KEYS)

    def test_inventory_key_that_is_not_a_list(self):
        self.assert_each_set_aside((key, self.broken_inventory(key, "n1")) for key in INVENTORY_KEYS)

    def test_session_that_is_neither_null_nor_dictionary(self):
        self.assert_each_set_aside((repr(value), self.broken(session=value)) for value in ([], "n1", 3))

    def test_null_session_is_valid(self):
        self.write(self.broken(session=None))
        state, warning = progress.load(self.path, NOW)
        self.assertIsNone(warning)
        self.assertIsNone(state["session"])

    def test_unknown_version_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(version), self.broken(schema_version=version)) for version in (0, 3, 99, "2", None)
        )

    def test_missing_version_is_set_aside(self):
        self.assert_set_aside(self.without("schema_version"))


class TestSession(unittest.TestCase):
    LEVEL = level(1, exercises=4)

    def setUp(self):
        self.state = empty_v2()

    def with_session(self, **changes) -> dict:
        session = {"level_id": "n1", "queue": [2, 3, 0], "missed": [0, 3], "saved_at": STAMP}
        session.update(changes)
        self.state["session"] = session
        return session

    def assert_unusable(self, **changes) -> None:
        self.with_session(**changes)
        before = copy.deepcopy(self.state)
        self.assertIsNone(progress.get_session(self.state, self.LEVEL))
        self.assertEqual(self.state, before)

    # --- save_session -------------------------------------------------------

    def test_save_session_layout(self):
        progress.save_session(self.state, "n1", [2, 3, 0], [3, 0], NOW)
        self.assertEqual(
            self.state["session"],
            {"level_id": "n1", "queue": [2, 3, 0], "missed": [0, 3], "saved_at": STAMP},
        )

    def test_save_session_keeps_the_queue_order_and_sorts_missed(self):
        progress.save_session(self.state, "n1", [3, 1, 2], [2, 0, 1], NOW)
        self.assertEqual(self.state["session"]["queue"], [3, 1, 2])
        self.assertEqual(self.state["session"]["missed"], [0, 1, 2])

    def test_save_session_stores_copies(self):
        queue, missed = [2, 3], [3]
        progress.save_session(self.state, "n1", queue, missed, NOW)
        queue.append(0)
        missed.append(0)
        self.assertEqual(self.state["session"]["queue"], [2, 3])
        self.assertEqual(self.state["session"]["missed"], [3])

    def test_save_session_does_not_reorder_the_caller_lists(self):
        missed = [3, 0]
        progress.save_session(self.state, "n1", [1], missed, NOW)
        self.assertEqual(missed, [3, 0])

    def test_save_session_replaces_the_previous_one(self):
        progress.save_session(self.state, "n1", [2, 3, 0], [0], NOW)
        progress.save_session(self.state, "n2", [1], [], MIDWEEK)
        self.assertEqual(
            self.state["session"],
            {"level_id": "n2", "queue": [1], "missed": [], "saved_at": "2026-01-08T23:59:59"},
        )

    def test_save_session_changes_nothing_else(self):
        before = copy.deepcopy(self.state)
        progress.save_session(self.state, "n1", [1], [], NOW)
        before["session"] = self.state["session"]
        self.assertEqual(self.state, before)

    # --- get_session --------------------------------------------------------

    def test_get_session_returns_what_was_saved(self):
        progress.save_session(self.state, "n1", [2, 3, 0], [3, 0], NOW)
        self.assertEqual(
            progress.get_session(self.state, self.LEVEL),
            {"level_id": "n1", "queue": [2, 3, 0], "missed": [0, 3], "saved_at": STAMP},
        )

    def test_get_session_does_not_change_the_state(self):
        progress.save_session(self.state, "n1", [2, 3, 0], [3, 0], NOW)
        before = copy.deepcopy(self.state)
        progress.get_session(self.state, self.LEVEL)
        self.assertEqual(self.state, before)

    def test_no_session_gives_none(self):
        self.assertIsNone(progress.get_session(self.state, self.LEVEL))

    def test_session_of_another_level_is_not_usable(self):
        self.assert_unusable(level_id="n2")

    def test_session_stays_stored_when_asked_for_another_level(self):
        progress.save_session(self.state, "n1", [1], [], NOW)
        self.assertIsNone(progress.get_session(self.state, level(2, exercises=4)))
        self.assertIsNotNone(progress.get_session(self.state, self.LEVEL))

    def test_empty_queue_is_allowed(self):
        session = self.with_session(queue=[], missed=[1])
        self.assertEqual(progress.get_session(self.state, self.LEVEL), session)

    def test_empty_missed_is_allowed(self):
        session = self.with_session(queue=[1, 2], missed=[])
        self.assertEqual(progress.get_session(self.state, self.LEVEL), session)

    def test_first_and_last_index_are_allowed(self):
        session = self.with_session(queue=[3, 0], missed=[0, 3])
        self.assertEqual(progress.get_session(self.state, self.LEVEL), session)

    def test_queue_index_past_the_end(self):
        self.assert_unusable(queue=[0, 4])

    def test_queue_negative_index(self):
        self.assert_unusable(queue=[-1, 0])

    def test_missed_index_past_the_end(self):
        self.assert_unusable(missed=[4])

    def test_missed_negative_index(self):
        self.assert_unusable(missed=[-1])

    def test_queue_with_duplicates(self):
        self.assert_unusable(queue=[1, 2, 1])

    def test_missed_with_duplicates(self):
        self.assert_unusable(missed=[0, 0])

    def test_queue_with_bool(self):
        self.assert_unusable(queue=[True, 2])

    def test_missed_with_bool(self):
        self.assert_unusable(missed=[False])

    def test_queue_with_text_float_or_null(self):
        for queue in (["1"], [1.0], [None]):
            with self.subTest(queue=queue):
                self.assert_unusable(queue=queue)

    def test_missed_with_text_float_or_null(self):
        for missed in (["1"], [1.0], [None]):
            with self.subTest(missed=missed):
                self.assert_unusable(missed=missed)

    def test_queue_that_is_not_a_list(self):
        for queue in ("12", None, {"0": 1}, 2):
            with self.subTest(queue=queue):
                self.assert_unusable(queue=queue)

    def test_missed_that_is_not_a_list(self):
        for missed in ("0", None, {}, 0):
            with self.subTest(missed=missed):
                self.assert_unusable(missed=missed)

    def test_session_without_a_required_key(self):
        for key in ("queue", "missed", "level_id"):
            with self.subTest(key=key):
                session = self.with_session()
                del session[key]
                self.assertIsNone(progress.get_session(self.state, self.LEVEL))

    def test_index_valid_for_a_longer_level_is_rejected_for_a_shorter_one(self):
        self.with_session(queue=[3], missed=[])
        self.assertIsNotNone(progress.get_session(self.state, self.LEVEL))
        self.assertIsNone(progress.get_session(self.state, level(1, exercises=3)))

    # --- clear_session ------------------------------------------------------

    def test_clear_session_sets_none(self):
        progress.save_session(self.state, "n1", [1], [], NOW)
        progress.clear_session(self.state)
        self.assertIsNone(self.state["session"])
        self.assertIsNone(progress.get_session(self.state, self.LEVEL))

    def test_clear_session_without_a_session_is_harmless(self):
        progress.clear_session(self.state)
        self.assertEqual(self.state, empty_v2())


class TestSessionOnDisk(StateFileCase):
    def test_session_survives_save_and_load(self):
        state = progress.new_state(NOW)
        progress.save_session(state, "n1", [2, 3, 0], [3, 0], NOW)
        progress.save(self.path, state)
        loaded, warning = progress.load(self.path, LATER)
        self.assertIsNone(warning)
        self.assertEqual(
            progress.get_session(loaded, level(1, exercises=4)),
            {"level_id": "n1", "queue": [2, 3, 0], "missed": [0, 3], "saved_at": STAMP},
        )

    def test_cleared_session_is_saved_as_null(self):
        state = progress.new_state(NOW)
        progress.save_session(state, "n1", [1], [], NOW)
        progress.clear_session(state)
        progress.save(self.path, state)
        self.assertIsNone(json.loads(self.path.read_text(encoding="utf-8"))["session"])


if __name__ == "__main__":
    unittest.main()


# --- regras de validade da versão 2 da especificação (secção 6.2, [v2]) ------------

WEEKLY_KEYS = ("goal", "paused", "freezes", "streak", "since_freeze", "active_weeks",
               "current", "levels", "pause_mark", "repair", "history")
WEEKLY_COUNTERS = ("freezes", "streak", "since_freeze", "active_weeks")
WEEKLY_FLAGS = ("paused", "pause_mark", "repair")


class TestLoadHandEditedVersionTwo(StateFileCase):
    """Um ficheiro editado à mão nunca faz `load` rebentar: é posto de lado com aviso."""

    def changed(self, section: str, key, value) -> dict:
        state = rich_v2()
        state[section][key] = value
        return state

    def weekly_with(self, key: str, value) -> dict:
        return self.changed("weekly", key, value)

    def level_with(self, key: str, value) -> dict:
        state = rich_v2()
        state["levels"]["n1"][key] = value
        return state

    def level_without(self, key: str) -> dict:
        state = rich_v2()
        del state["levels"]["n5"][key]
        return state

    def ledger_with(self, element) -> dict:
        state = rich_v2()
        state["ledger"].insert(1, element)
        return state

    def assert_loads(self, data) -> dict:
        self.write(data)
        state, warning = progress.load(self.path, NOW)
        self.assertIsNone(warning)
        self.assertEqual(state, data)
        self.assertEqual(self.asides(), [])
        return state

    # schema_version

    def test_schema_version_as_text_is_set_aside(self):
        state = rich_v2()
        state["schema_version"] = "2"
        self.assert_set_aside(state)

    def test_schema_version_true_is_set_aside(self):
        # True == 1 em Python: um bool não pode passar por versão 1 nem 2.
        state = rich_v2()
        state["schema_version"] = True
        self.assert_set_aside(state)

    def test_schema_version_false_is_set_aside(self):
        state = rich_v2()
        state["schema_version"] = False
        self.assert_set_aside(state)

    # xp

    def test_negative_xp_is_set_aside(self):
        state = rich_v2()
        state["xp"] = -1
        self.assert_set_aside(state)

    def test_xp_true_is_set_aside(self):
        state = rich_v2()
        state["xp"] = True
        self.assert_set_aside(state)

    def test_xp_zero_is_valid(self):
        self.assert_loads(empty_v2())

    # levels

    def test_level_entry_that_is_not_a_dictionary_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(value), self.changed("levels", "n1", value)) for value in ("x", 3, None, [], True)
        )

    def test_level_best_stars_that_is_not_an_integer_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(value), self.level_with("best_stars", value)) for value in ("2", True, 1.5, None)
        )

    def test_level_attempts_that_is_not_an_integer_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(value), self.level_with("attempts", value)) for value in ("1", True, 1.5, None)
        )

    def test_level_without_best_stars_or_attempts_is_set_aside(self):
        self.assert_each_set_aside((key, self.level_without(key)) for key in ("best_stars", "attempts"))

    def test_level_first_passed_at_that_is_neither_null_nor_text_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(value), self.level_with("first_passed_at", value)) for value in (5, True, 1.5, [], {})
        )

    def test_level_with_null_first_passed_at_is_valid(self):
        state = rich_v2()
        state["levels"]["n2"] = entry(0, 0.5, 1, None, STAMP)
        self.assert_loads(state)

    # ledger

    def test_ledger_element_that_is_not_a_dictionary_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(value), self.ledger_with(value)) for value in ("x", 20, None, [], True)
        )

    def test_ledger_xp_delta_that_is_not_an_integer_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(value), self.ledger_with({"ts": STAMP, "event": "level", "ref": "n1", "xp_delta": value}))
            for value in ("20", True, 1.5, None, [20])
        )

    def test_ledger_element_without_xp_delta_is_set_aside(self):
        self.assert_set_aside(self.ledger_with({"ts": STAMP, "event": "level", "ref": "n1"}))

    def test_bad_last_ledger_element_is_set_aside(self):
        state = rich_v2()
        state["ledger"].append("x")
        self.assert_set_aside(state)

    # world_bosses, inventory, active_title

    def test_world_boss_value_that_is_not_a_dictionary_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(value), self.changed("world_bosses", "n10", value)) for value in ("x", 3, None, [], True)
        )

    def test_inventory_list_with_something_that_is_not_text_is_set_aside(self):
        cases = []
        for key in INVENTORY_KEYS:
            for value in (5, None, True, ["n1"], {}):
                state = rich_v2()
                state["inventory"][key].append(value)
                cases.append((f"{key}: {value!r}", state))
        self.assert_each_set_aside(cases)

    def test_inventory_list_with_a_bad_first_element_is_set_aside(self):
        state = rich_v2()
        state["inventory"]["cards"] = [7, "n1"]
        self.assert_set_aside(state)

    def test_active_title_that_is_neither_null_nor_text_is_set_aside(self):
        cases = []
        for value in (7, 1.5, True, False, ["n10"], {}):
            state = rich_v2()
            state["active_title"] = value
            cases.append((repr(value), state))
        self.assert_each_set_aside(cases)

    def test_null_active_title_is_valid(self):
        state = rich_v2()
        state["active_title"] = None
        self.assert_loads(state)

    # weekly

    def test_empty_weekly_is_set_aside(self):
        state = rich_v2()
        state["weekly"] = {}
        self.assert_set_aside(state)

    def test_weekly_without_one_key_is_set_aside(self):
        cases = []
        for key in WEEKLY_KEYS:
            state = rich_v2()
            del state["weekly"][key]
            cases.append((key, state))
        self.assert_each_set_aside(cases)

    def test_weekly_goal_that_is_not_an_integer_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(value), self.weekly_with("goal", value)) for value in ("6", True, 6.5, None, [6])
        )

    def test_weekly_goal_outside_1_to_21_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(value), self.weekly_with("goal", value)) for value in (0, 22, -3, 1000)
        )

    def test_weekly_goal_at_the_bounds_is_valid(self):
        for goal in (1, 21):
            with self.subTest(goal=goal):
                state = self.assert_loads(self.weekly_with("goal", goal))
                self.assertEqual(state["weekly"]["goal"], goal)

    def test_weekly_counter_that_is_not_an_integer_is_set_aside(self):
        cases = [(f"{key}: {value!r}", self.weekly_with(key, value))
                 for key in WEEKLY_COUNTERS for value in ("1", True, 1.5, None)]
        self.assert_each_set_aside(cases)

    def test_negative_weekly_counter_is_set_aside(self):
        self.assert_each_set_aside((key, self.weekly_with(key, -1)) for key in WEEKLY_COUNTERS)

    def test_weekly_counters_at_zero_are_valid(self):
        state = rich_v2()
        for key in WEEKLY_COUNTERS:
            state["weekly"][key] = 0
        self.assert_loads(state)

    def test_weekly_flag_that_is_not_a_bool_is_set_aside(self):
        cases = [(f"{key}: {value!r}", self.weekly_with(key, value))
                 for key in WEEKLY_FLAGS for value in (0, 1, "false", None)]
        self.assert_each_set_aside(cases)

    def test_weekly_flags_set_to_true_are_valid(self):
        state = rich_v2()
        for key in WEEKLY_FLAGS:
            state["weekly"][key] = True
        self.assert_loads(state)

    def test_weekly_current_that_is_not_an_iso_date_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(value), self.weekly_with("current", value))
            for value in ("ontem", "", "2026-13-01", "2026-02-30", "05/01/2026", 20260105, None, True)
        )

    def test_weekly_levels_that_is_not_a_list_of_texts_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(value), self.weekly_with("levels", value))
            for value in ("n1", {}, None, ["n1", 5], [None], [["n1"]])
        )

    def test_weekly_history_that_is_not_a_list_of_dictionaries_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(value), self.weekly_with("history", value))
            for value in ("x", {}, None, ["2026-01-05"], [3], [[]])
        )

    def test_weekly_with_a_closed_week_in_history_is_valid(self):
        closed = {"week": "2025-12-29", "levels_done": 6, "goal": 6, "status": "met"}
        self.assert_loads(self.weekly_with("history", [closed]))

    def test_set_aside_hand_edited_file_keeps_its_bytes(self):
        state = rich_v2()
        state["weekly"] = {}
        raw = self.write(state)
        progress.load(self.path, NOW)
        self.assertEqual([p.read_bytes() for p in self.asides()], [raw])


class TestLoadHandEditedVersionOne(StateFileCase):
    """As regras [v2] que valem para as duas versões, num ficheiro da versão 1."""

    def v1_level_with(self, key: str, value) -> dict:
        state = v1_state()
        state["levels"]["m01-n001"][key] = value
        return state

    def test_first_passed_at_of_mixed_types_is_set_aside(self):
        # Reproduzido como crash: a migração ordena por first_passed_at.
        state = v1_state()
        state["levels"]["m01-n001"]["first_passed_at"] = 5
        state["levels"]["m01-n002"]["first_passed_at"] = "x"
        self.assert_set_aside(state)

    def test_first_passed_at_that_is_neither_null_nor_text_is_set_aside(self):
        self.assert_each_set_aside(
            (repr(value), self.v1_level_with("first_passed_at", value)) for value in (5, True, 1.5, [])
        )

    def test_level_entry_that_is_not_a_dictionary_is_set_aside(self):
        cases = []
        for value in ("x", 3, None, [], True):
            state = v1_state()
            state["levels"]["m01-n002"] = value
            cases.append((repr(value), state))
        self.assert_each_set_aside(cases)

    def test_best_stars_or_attempts_that_is_not_an_integer_is_set_aside(self):
        cases = [(f"{key}: {value!r}", self.v1_level_with(key, value))
                 for key in ("best_stars", "attempts") for value in ("1", True, None)]
        self.assert_each_set_aside(cases)

    def test_xp_true_is_set_aside(self):
        state = v1_state()
        state["xp"] = True
        self.assert_set_aside(state)

    def test_negative_xp_is_set_aside(self):
        state = v1_state()
        state["xp"] = -50
        self.assert_set_aside(state)

    def test_ledger_element_that_is_not_a_dictionary_is_set_aside(self):
        cases = []
        for value in ("x", 10, None, []):
            state = v1_state()
            state["ledger"].append(value)
            cases.append((repr(value), state))
        self.assert_each_set_aside(cases)

    def test_ledger_xp_delta_that_is_not_an_integer_is_set_aside(self):
        cases = []
        for value in ("10", True, 1.5, None):
            state = v1_state()
            state["ledger"][0]["xp_delta"] = value
            cases.append((repr(value), state))
        self.assert_each_set_aside(cases)

    def test_schema_version_true_with_a_version_one_shape_is_set_aside(self):
        state = v1_state()
        state["schema_version"] = True
        self.assert_set_aside(state)

    def test_schema_version_as_text_is_set_aside(self):
        state = v1_state()
        state["schema_version"] = "1"
        self.assert_set_aside(state)

    def test_version_one_with_a_failed_level_and_zero_xp_still_loads(self):
        state = {"schema_version": 1, "created_at": "2025-12-01T09:00:00", "xp": 0,
                 "levels": {"m01-n003": entry(0, 0.5, 1, None, "2025-12-06T10:00:00")}, "ledger": []}
        self.write(state)
        loaded, warning = progress.load(self.path, LATER)
        self.assertIsNone(warning)
        self.assertEqual(loaded["levels"], state["levels"])
        self.assertEqual(loaded["inventory"]["cards"], [])
        self.assertEqual(self.asides(), [])


# --- regras de validade da versão 3 da especificação (secção 6.2 [v3]) ----------------

NEXT_WEEK = datetime(2026, 1, 12, 9, 0, 0)    # segunda-feira seguinte a NOW
WORLD_BOSS_KEYS = ("delivered_at", "path", "grade", "note")
HISTORY_KEYS = ("week", "levels_done", "goal", "status")
HISTORY_STATUSES = ("met", "frozen", "paused", "missed", "repaired")
V1_LEVEL = "m01-n001"
V2_LEVEL = "n1"


def closed_week(**changes) -> dict:
    """Uma semana fechada no formato da secção 8."""
    week = {"week": "2025-12-29", "levels_done": 6, "goal": 6, "status": "met"}
    week.update(changes)
    return week


class StricterLevelsCase(StateFileCase):
    """Regras [v3] dos valores de `levels`, iguais nas versões 1 e 2 do ficheiro."""

    def base(self, version: int):
        """Devolve o estado válido da versão pedida e o id de um nível seu."""
        return (v1_state(), V1_LEVEL) if version == 1 else (rich_v2(), V2_LEVEL)

    def with_field(self, version: int, key: str, value) -> dict:
        state, level_id = self.base(version)
        state["levels"][level_id][key] = value
        return state

    def without_field(self, version: int, key: str) -> dict:
        state, level_id = self.base(version)
        del state["levels"][level_id][key]
        return state

    def assert_values_set_aside(self, key: str, values) -> None:
        self.assert_each_set_aside(
            (f"v{version} {key}={value!r}", self.with_field(version, key, value))
            for version in (1, 2) for value in values
        )

    def assert_values_load(self, key: str, values) -> None:
        for version in (1, 2):
            for value in values:
                with self.subTest(version=version, value=value):
                    with tempfile.TemporaryDirectory() as folder:
                        self.path = Path(folder) / "progresso.json"
                        data = self.with_field(version, key, value)
                        self.write(data)
                        state, warning = progress.load(self.path, NOW)
                        self.assertIsNone(warning)
                        self.assertEqual(state["schema_version"], 2)
                        self.assertEqual(state["levels"], data["levels"])
                        self.assertTrue(self.path.exists())
                        self.assertEqual(self.asides(), [])


class TestLoadStricterLevels(StricterLevelsCase):
    def test_best_stars_below_zero_is_set_aside(self):
        self.assert_values_set_aside("best_stars", (-1,))

    def test_best_stars_above_three_is_set_aside(self):
        self.assert_values_set_aside("best_stars", (4, 100))

    def test_best_stars_zero_and_three_are_valid(self):
        self.assert_values_load("best_stars", (0, 3))

    def test_negative_attempts_is_set_aside(self):
        self.assert_values_set_aside("attempts", (-1,))

    def test_attempts_zero_is_valid(self):
        self.assert_values_load("attempts", (0,))

    def test_missing_best_score_is_set_aside(self):
        self.assert_each_set_aside(
            (f"v{version}", self.without_field(version, "best_score")) for version in (1, 2)
        )

    def test_best_score_that_is_not_a_number_is_set_aside(self):
        self.assert_values_set_aside("best_score", ("0.8", "", None, [0.8], {}))

    def test_best_score_bool_is_set_aside(self):
        self.assert_values_set_aside("best_score", (True, False))

    def test_best_score_below_zero_is_set_aside(self):
        self.assert_values_set_aside("best_score", (-0.1, -1))

    def test_best_score_above_one_is_set_aside(self):
        self.assert_values_set_aside("best_score", (1.5, 2, 1.0001))

    def test_best_score_zero_and_one_are_valid(self):
        self.assert_values_load("best_score", (0.0, 1.0, 0.5))

    def test_best_score_as_integer_zero_or_one_is_valid(self):
        self.assert_values_load("best_score", (0, 1))

    def test_missing_last_played_at_is_set_aside(self):
        self.assert_each_set_aside(
            (f"v{version}", self.without_field(version, "last_played_at")) for version in (1, 2)
        )

    def test_last_played_at_that_is_neither_null_nor_text_is_set_aside(self):
        self.assert_values_set_aside("last_played_at", (5, 1.5, True, False, [], {}))

    def test_null_last_played_at_is_valid(self):
        self.assert_values_load("last_played_at", (None,))

    def test_bad_entry_after_good_ones_is_set_aside(self):
        # A regra vale para cada valor de `levels`, não só para o primeiro.
        cases = []
        for version in (1, 2):
            state, _ = self.base(version)
            last = list(state["levels"])[-1]
            state["levels"][last]["best_stars"] = 4
            cases.append((f"v{version}", state))
        self.assert_each_set_aside(cases)

    def test_set_aside_file_with_a_bad_level_keeps_its_bytes(self):
        raw = self.write(self.without_field(2, "best_score"))
        progress.load(self.path, NOW)
        self.assertEqual([p.read_bytes() for p in self.asides()], [raw])


class TestLoadStricterWorldBosses(StateFileCase):
    """Só na versão 2: cada valor de `world_bosses` tem as quatro chaves, todas textos."""

    def boss_with(self, key: str, value) -> dict:
        state = rich_v2()
        state["world_bosses"]["n10"][key] = value
        return state

    def test_world_boss_without_one_of_the_four_keys_is_set_aside(self):
        cases = []
        for key in WORLD_BOSS_KEYS:
            state = rich_v2()
            del state["world_bosses"]["n10"][key]
            cases.append((key, state))
        self.assert_each_set_aside(cases)

    def test_empty_world_boss_entry_is_set_aside(self):
        state = rich_v2()
        state["world_bosses"]["n10"] = {}
        self.assert_set_aside(state)

    def test_world_boss_key_that_is_not_text_is_set_aside(self):
        self.assert_each_set_aside(
            (f"{key}={value!r}", self.boss_with(key, value))
            for key in WORLD_BOSS_KEYS for value in (None, 17, 1.5, True, [], {})
        )

    def test_bad_second_world_boss_is_set_aside(self):
        state = rich_v2()
        state["world_bosses"]["n20"] = {"delivered_at": STAMP, "path": "/tmp/n20.md", "grade": "12"}
        self.assert_set_aside(state)

    def test_world_boss_with_empty_grade_note_and_path_is_valid(self):
        # São os valores por omissão de `rewards.record_world_boss` (secção 7).
        state = rich_v2()
        state["world_bosses"]["n10"].update({"grade": "", "note": "", "path": ""})
        self.write(state)
        loaded, warning = progress.load(self.path, NOW)
        self.assertIsNone(warning)
        self.assertEqual(loaded, state)
        self.assertEqual(self.asides(), [])

    def test_version_one_file_needs_no_world_bosses(self):
        self.write(v1_state())
        loaded, warning = progress.load(self.path, LATER)
        self.assertIsNone(warning)
        self.assertEqual(loaded["world_bosses"], {})


class TestLoadStricterHistory(StateFileCase):
    """Só na versão 2: cada elemento de `weekly.history` segue o formato da secção 8."""

    def history_of(self, *weeks) -> dict:
        state = rich_v2()
        state["weekly"]["history"] = list(weeks)
        return state

    def assert_weeks_set_aside(self, key: str, values) -> None:
        self.assert_each_set_aside(
            (f"{key}={value!r}", self.history_of(closed_week(**{key: value}))) for value in values
        )

    def assert_week_loads(self, **changes) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self.path = Path(folder) / "progresso.json"
            data = self.history_of(closed_week(**changes))
            self.write(data)
            state, warning = progress.load(self.path, NOW)
            self.assertIsNone(warning)
            self.assertEqual(state, data)
            self.assertEqual(self.asides(), [])

    def test_empty_history_entry_is_set_aside(self):
        self.assert_set_aside(self.history_of({}))

    def test_history_entry_without_one_key_is_set_aside(self):
        cases = []
        for key in HISTORY_KEYS:
            week = closed_week()
            del week[key]
            cases.append((key, self.history_of(week)))
        self.assert_each_set_aside(cases)

    def test_history_week_that_is_not_an_iso_date_is_set_aside(self):
        self.assert_weeks_set_aside("week", ("ontem", "", "2025-13-01", "2025-02-30", "29/12/2025",
                                             20251229, None, True))

    def test_history_levels_done_negative_is_set_aside(self):
        self.assert_weeks_set_aside("levels_done", (-1,))

    def test_history_levels_done_that_is_not_an_integer_is_set_aside(self):
        self.assert_weeks_set_aside("levels_done", (True, False, "6", 1.5, None))

    def test_history_levels_done_zero_is_valid(self):
        self.assert_week_loads(levels_done=0, status="missed")

    def test_history_goal_outside_1_to_21_is_set_aside(self):
        self.assert_weeks_set_aside("goal", (0, 22, -1))

    def test_history_goal_that_is_not_an_integer_is_set_aside(self):
        self.assert_weeks_set_aside("goal", (True, "6", 6.5, None))

    def test_history_goal_at_the_bounds_is_valid(self):
        for goal in (1, 21):
            with self.subTest(goal=goal):
                self.assert_week_loads(goal=goal)

    def test_history_status_outside_the_five_is_set_aside(self):
        self.assert_weeks_set_aside("status", ("other", "", "MET", None, 1, True, ["met"]))

    def test_each_of_the_five_statuses_is_valid(self):
        for status in HISTORY_STATUSES:
            with self.subTest(status=status):
                self.assert_week_loads(status=status)

    def test_bad_last_history_entry_is_set_aside(self):
        self.assert_set_aside(self.history_of(closed_week(), closed_week(week="2026-01-05", status="other")))

    def test_history_with_several_valid_weeks_loads(self):
        data = self.history_of(*(closed_week(status=status) for status in HISTORY_STATUSES))
        self.write(data)
        state, warning = progress.load(self.path, NOW)
        self.assertIsNone(warning)
        self.assertEqual(state, data)


class TestLoadDeeplyNestedJson(StateFileCase):
    """`load` nunca levanta exceção: inclui o `RecursionError` de um JSON muito aninhado."""

    def test_two_hundred_thousand_brackets_are_set_aside(self):
        self.assert_set_aside("[" * 200000)

    def test_deeply_nested_file_keeps_its_bytes_when_set_aside(self):
        raw = self.write("[" * 200000)
        progress.load(self.path, NOW)
        self.assertEqual([p.read_bytes() for p in self.asides()], [raw])

    def test_deeply_nested_value_inside_a_state_is_set_aside(self):
        self.assert_set_aside('{"schema_version": 2, "levels": ' + "[" * 200000)


class TestAcceptedStateCanBePlayed(StricterLevelsCase):
    """Um estado que `load` aceita não rebenta mais tarde (razão das regras [v3])."""

    def load_valid(self, data) -> dict:
        self.write(data)
        state, warning = progress.load(self.path, NOW)
        self.assertIsNone(warning)
        return state

    def test_levels_at_the_valid_bounds_can_be_passed_to_record_lesson(self):
        from cyberjogo import rewards

        for version in (1, 2):
            for stars, score, played in ((0, 0, None), (3, 1, None), (3, 1.0, STAMP)):
                with self.subTest(version=version, stars=stars, score=score):
                    data, level_id = self.base(version)
                    data["levels"][level_id].update(
                        {"best_stars": stars, "best_score": score, "attempts": 0, "last_played_at": played}
                    )
                    state = self.load_valid(data)
                    xp_before = state["xp"]
                    outcome = rewards.record_lesson(state, level_id, 0.95, 2, LATER)
                    expected = max(0, 2 - stars) * 10
                    self.assertEqual(outcome["xp"], expected)
                    self.assertEqual(state["xp"], xp_before + expected)
                    saved = state["levels"][level_id]
                    self.assertEqual(saved["attempts"], 1)
                    self.assertEqual(saved["best_stars"], max(stars, 2))
                    self.assertEqual(saved["best_score"], max(score, 0.95))
                    self.assertEqual(saved["last_played_at"], "2026-03-18T08:00:00")

    def test_history_with_a_missed_week_can_be_repaired_by_roll(self):
        from cyberjogo import weekly

        data = rich_v2()
        goal = 3
        data["weekly"].update({
            "goal": goal, "repair": True, "streak": 2,
            "levels": [f"n{n}" for n in range(1, goal + 3)],          # objetivo + 2
            "history": [closed_week(week="2025-12-22", status="met"),
                        closed_week(week="2025-12-29", levels_done=0, goal=goal, status="missed")],
        })
        state = self.load_valid(data)
        closed = weekly.roll(state["weekly"], NEXT_WEEK.date())
        self.assertEqual(closed, [{"week": "2026-01-05", "levels_done": goal + 2, "goal": goal, "status": "met"}])
        self.assertEqual([week["status"] for week in state["weekly"]["history"]], ["met", "repaired", "met"])
        self.assertEqual(state["weekly"]["streak"], 3)
        self.assertIs(state["weekly"]["repair"], False)
        self.assertEqual(state["weekly"]["current"], "2026-01-12")

    def test_history_with_each_status_can_be_rolled(self):
        from cyberjogo import weekly

        data = rich_v2()
        data["weekly"]["history"] = [closed_week(status=status) for status in HISTORY_STATUSES]
        state = self.load_valid(data)
        closed = weekly.roll(state["weekly"], NEXT_WEEK.date())
        self.assertEqual(len(closed), 1)
        self.assertEqual(len(state["weekly"]["history"]), len(HISTORY_STATUSES) + 1)

    def test_delivered_world_boss_can_receive_its_grade_later(self):
        from cyberjogo import rewards

        state = self.load_valid(rich_v2())
        outcome = rewards.record_world_boss(state, "n10", LATER, grade="18", note="Melhorou.", path="/tmp/novo.md")
        self.assertEqual(outcome["xp"], 0)
        self.assertEqual(outcome["loot"], [])
        self.assertIs(outcome["first_time"], False)
        self.assertEqual(
            state["world_bosses"]["n10"],
            {"delivered_at": STAMP, "path": "/tmp/novo.md", "grade": "18", "note": "Melhorou."},
        )
        self.assertEqual(state["xp"], 500)
        self.assertEqual(state["levels"]["n10"]["last_played_at"], "2026-03-18T08:00:00")
