"""O mapa do roadmap: o que conta como aprendido e praticado (docs/roadmap.md)."""

import tempfile
import unittest
from pathlib import Path

from cyberjogo import areas, cli, content, roadmap, tag_content
from cyberjogo.tag_content import Tag

CONTENT = Path(__file__).resolve().parent.parent / "conteudo"


def tags(*items):
    return {"n1": tuple(items)}


OK = {"first_ok": "2026-05-04T09:00:00"}


class TestStates(unittest.TestCase):
    def state(self, themes, tag_list, results):
        sections = (roadmap.Section("S", (roadmap.Topic("T", tuple(("a", theme) for theme in themes)),)),)
        view = roadmap.build(sections, {"a": (tags(*tag_list), results)})
        return view["sections"][0]["topics"][0]["state"], view

    def test_a_topic_needs_every_theme(self):
        items = (Tag("1", "choice", "recordar", ("x",)), Tag("2", "choice", "recordar", ("y",)))
        self.assertEqual(self.state(["x", "y"], items, {"1": OK})[0], "por ver")
        self.assertEqual(self.state(["x", "y"], items, {"1": OK, "2": OK})[0], "aprendido")

    def test_one_question_is_only_a_mention(self):
        items = (Tag("1", "choice", "recordar", ("x",)), Tag("2", "choice", "recordar", ("x",)))
        state, view = self.state(["x"], items, {"1": OK})
        self.assertEqual((state, view["mentioned"], view["learned"]), ("falado", 1, 0))
        self.assertEqual(self.state(["x"], items, {"1": OK, "2": OK})[0], "aprendido")

    def test_only_doing_counts_as_practice(self):
        cases = (("choice", (), "falado"), ("shell", (("ls", "ler"),), "falado"),
                 ("shell", (("ls", "escrever"),), "praticado"), ("code", (), "praticado"), ("lab", (), "praticado"),
                 ("mission", (("ls", "usar"),), "por ver"))
        for kind, tools, expected in cases:
            with self.subTest(kind=kind, tools=tools):
                self.assertEqual(self.state(["x"], [Tag("1", kind, "aplicar", ("x",), tools)], {"1": OK})[0], expected)

    def test_a_wrong_answer_does_not_count(self):
        self.assertEqual(self.state(["x"], [Tag("1", "lab", "aplicar", ("x",))], {"1": {"first_ok": None}})[0], "por ver")

    def test_what_the_game_does_not_teach_is_shown_as_missing_and_counts_in_the_total(self):
        state, view = self.state([], [], {})
        self.assertEqual((state, view["total"], view["taught"]), ("em falta", 1, 0))

    def test_an_area_without_a_map_has_none(self):
        self.assertIsNone(roadmap.build((), {}))


class TestFiles(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "roadmap.toml").write_text(text, encoding="utf-8")
            return roadmap.load_roadmap(Path(folder), "a", {"a": {"x", "y: z"}, "b": {"w"}})

    def test_themes_can_come_from_another_area(self):
        found = self.load('[[seccoes]]\nnome = "S"\n[seccoes.topicos]\n"T" = ["x", "b:w", "y: z"]\n')
        self.assertEqual(found[0].topics[0].themes, (("a", "x"), ("b", "w"), ("a", "y: z")))

    def test_mistakes_are_reported(self):
        head = '[[seccoes]]\nnome = "S"\n[seccoes.topicos]\n'
        for text in (head + '"T" = ["nada"]', head + '"T" = ["b:x"]', head + '"T" = "x"',
                     head + '"T" = []\n' + head + '"T" = []', "x ="):
            with self.subTest(text), self.assertRaises(content.ContentError):
                self.load(text)

    def test_the_real_maps_load_and_the_shared_area_counts_for_both(self):
        maps = cli.load_roadmaps(areas.load_areas(CONTENT))
        for name, least in (("cyber", 240), ("devops", 60), ("backend", 60), ("frontend", 20)):
            topics = [topic for section in maps[name] for topic in section.topics]
            self.assertGreaterEqual(len(topics), least)
            self.assertTrue(any(area == "base" for topic in topics for area, _theme in topic.themes))

    def test_a_topic_only_counts_if_the_area_has_the_chapter_that_teaches_it(self):
        found = areas.load_areas(CONTENT)
        worlds = {}
        for area in found:
            if not area.soon:
                levels = content.load_levels(area.folder)
                loaded = tag_content.load_tags(area.folder, levels)
                for level in levels:
                    for tag in loaded.get(level.id, ()):
                        for theme in tag.topics:
                            worlds.setdefault((area.id, theme), set()).add(f"base:{level.world}" if area.common else str(level.world))
        maps = cli.load_roadmaps(found)
        for area in found:
            for topic in (topic for section in maps.get(area.id, ()) for topic in section.topics):
                for theme in topic.themes:
                    with self.subTest(area=area.id, topic=topic.name, theme=theme):
                        self.assertTrue(worlds[theme] & set(area.chapters))


if __name__ == "__main__":
    unittest.main()
