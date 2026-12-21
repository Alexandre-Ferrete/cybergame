"""Testes de cyberjogo.art (especificação da fase 2, V7.5).

Diagramas e arte gerados por código: funções puras que devolvem linhas de texto.
Os exemplos exatos são os da especificação; o resto são propriedades de
alinhamento verificadas para vários tamanhos de texto.
"""

import unicodedata
import unittest

BOX_CHARS = "┌┐└┘│─"
SAMPLE_CHARS = "┌─┐│└┘╭╮╰╯█▓▒░▀▄▌▐▶▼●◉○◆◇▲×·✔✘★☆"

LABEL_SETS = (
    ("RAM", "Disco"),
    ("a", "b"),
    ("Botão de ligar", "Firmware", "Bootloader"),
    ("x", "um texto comprido", "yy", "SO"),
    ("NFC", "Bluetooth", "WiFi"),
)


def art():
    from cyberjogo import art as module

    return module


def diagram(*args, **kwargs):
    from cyberjogo.model import Diagram

    return Diagram(*args, **kwargs)


def columns(line: str, chars: str) -> list[int]:
    return [i for i, ch in enumerate(line) if ch in chars]


def contains_block(lines, block) -> bool:
    """Verdadeiro se `block` aparece em `lines` como linhas seguidas."""
    lines, block = list(lines), list(block)
    return any(lines[i:i + len(block)] == block for i in range(len(lines) - len(block) + 1))


class TestConstants(unittest.TestCase):
    def test_v7_max_width(self):
        self.assertEqual(art().MAX_WIDTH, 72)

    def test_v7_bar_width(self):
        self.assertEqual(art().BAR_WIDTH, 24)


# --------------------------------------------------------------------------
# boxes_lines
# --------------------------------------------------------------------------


class TestBoxesLines(unittest.TestCase):
    def test_v7_spec_example_exact(self):
        self.assertEqual(
            art().boxes_lines(("RAM", "Disco")),
            (
                "┌─────┐     ┌───────┐",
                "│ RAM │ ──▶ │ Disco │",
                "└─────┘     └───────┘",
            ),
        )

    def test_v7_returns_a_tuple_of_texts(self):
        lines = art().boxes_lines(("RAM", "Disco"))
        self.assertIsInstance(lines, tuple)
        self.assertTrue(all(isinstance(line, str) for line in lines))

    def test_v7_without_arrows_the_gap_is_five_spaces(self):
        self.assertEqual(
            art().boxes_lines(("RAM", "Disco"), arrows=False),
            (
                "┌─────┐     ┌───────┐",
                "│ RAM │     │ Disco │",
                "└─────┘     └───────┘",
            ),
        )

    def test_v7_notes_add_a_line_centred_in_the_box(self):
        lines = art().boxes_lines(("RAM", "Disco"), ("volátil", "persistente"))
        # Largura interior: max(len(label), len(note)) + 2.
        self.assertEqual(
            lines,
            (
                "┌" + "─" * 9 + "┐     ┌" + "─" * 13 + "┐",
                "│" + "RAM".center(9) + "│ ──▶ │" + "Disco".center(13) + "│",
                "│" + "volátil".center(9) + "│     │" + "persistente".center(13) + "│",
                "└" + "─" * 9 + "┘     └" + "─" * 13 + "┘",
            ),
        )

    def test_v7_an_empty_note_gives_a_blank_centred_line(self):
        lines = art().boxes_lines(("RAM", "Disco"), ("volátil", ""))
        self.assertEqual(lines[2], "│" + "volátil".center(9) + "│     │" + " " * 7 + "│")

    def test_v7_all_empty_notes_add_no_line(self):
        self.assertEqual(
            art().boxes_lines(("RAM", "Disco"), ("", "")),
            art().boxes_lines(("RAM", "Disco")),
        )

    def test_v7_three_boxes_have_an_arrow_between_each_pair(self):
        lines = art().boxes_lines(("a", "b", "c"))
        self.assertEqual(lines[1], "│ a │ ──▶ │ b │ ──▶ │ c │")
        self.assertEqual(lines[0], "┌───┐     ┌───┐     ┌───┐")

    def test_v7_all_lines_have_the_same_length(self):
        for labels in LABEL_SETS:
            for arrows in (True, False):
                for with_notes in (False, True):
                    notes = tuple("n" * (i * 4) for i in range(len(labels))) if with_notes else ()
                    with self.subTest(labels=labels, arrows=arrows, notes=notes):
                        lines = art().boxes_lines(labels, notes, arrows)
                        self.assertEqual(len({len(line) for line in lines}), 1, lines)

    def test_v7_corners_and_sides_line_up(self):
        for labels in LABEL_SETS:
            for arrows in (True, False):
                for with_notes in (False, True):
                    notes = tuple("nota" * i for i in range(len(labels))) if with_notes else ()
                    with self.subTest(labels=labels, arrows=arrows, notes=notes):
                        lines = art().boxes_lines(labels, notes, arrows)
                        top, middle, bottom = lines[0], lines[1:-1], lines[-1]
                        self.assertEqual(len(lines), 4 if with_notes else 3)
                        lefts = columns(top, "┌")
                        rights = columns(top, "┐")
                        self.assertEqual(len(lefts), len(labels))
                        self.assertEqual(len(rights), len(labels))
                        self.assertEqual(columns(bottom, "└"), lefts)
                        self.assertEqual(columns(bottom, "┘"), rights)
                        for line in middle:
                            self.assertEqual(columns(line, "│"), sorted(lefts + rights))

    def test_v7_gap_between_boxes_is_five_columns(self):
        for labels in LABEL_SETS:
            with self.subTest(labels=labels):
                top = art().boxes_lines(labels)[0]
                lefts, rights = columns(top, "┌"), columns(top, "┐")
                for right, left in zip(rights, lefts[1:]):
                    self.assertEqual(left - right - 1, 5)

    def test_v7_inner_width_is_longest_text_plus_two(self):
        top = art().boxes_lines(("abc", "d"), ("", "notalonga"))[0]
        lefts, rights = columns(top, "┌"), columns(top, "┐")
        self.assertEqual(rights[0] - lefts[0] - 1, 5)
        self.assertEqual(rights[1] - lefts[1] - 1, 11)

    def test_v7_labels_appear_in_order(self):
        line = art().boxes_lines(("Primeiro", "Segundo", "Terceiro"))[1]
        self.assertLess(line.index("Primeiro"), line.index("Segundo"))
        self.assertLess(line.index("Segundo"), line.index("Terceiro"))


# --------------------------------------------------------------------------
# chain_lines
# --------------------------------------------------------------------------


class TestChainLines(unittest.TestCase):
    def test_v7_exact_lines(self):
        self.assertEqual(
            art().chain_lines(("Botão de ligar", "Firmware", "Bootloader", "Sistema operativo")),
            (
                " 1 ● Botão de ligar",
                "   ▼",
                " 2 ● Firmware",
                "   ▼",
                " 3 ● Bootloader",
                "   ▼",
                " 4 ● Sistema operativo",
            ),
        )

    def test_v7_has_two_n_minus_one_lines(self):
        for n in (2, 3, 6):
            with self.subTest(n=n):
                labels = tuple(f"passo {i}" for i in range(n))
                self.assertEqual(len(art().chain_lines(labels)), 2 * n - 1)

    def test_v7_markers_are_all_in_column_three(self):
        labels = tuple("x" * (i + 1) for i in range(12))
        for line in art().chain_lines(labels):
            with self.subTest(line=line):
                self.assertIn(line[3], "●▼")
                self.assertEqual(columns(line, "●▼"), [3])

    def test_v7_numbers_count_from_one_right_aligned(self):
        labels = tuple(f"l{i}" for i in range(11))
        lines = art().chain_lines(labels)
        self.assertEqual(lines[0], " 1 ● l0")
        self.assertEqual(lines[-1], "11 ● l10")

    def test_v7_no_trailing_spaces(self):
        for line in art().chain_lines(("a", "bb", "c")):
            with self.subTest(line=line):
                self.assertEqual(line, line.rstrip())


# --------------------------------------------------------------------------
# bars_lines
# --------------------------------------------------------------------------


class TestBarsLines(unittest.TestCase):
    def test_v7_exact_lines_without_notes(self):
        # 1 * 24 / 50 = 0.48 arredonda a 0, mas o mínimo é 1; 10 * 24 / 50 = 4.8 dá 5.
        self.assertEqual(
            art().bars_lines(("NFC", "Bluetooth", "WiFi"), (1, 10, 50)),
            (
                "NFC" + " " * 6 + "  " + "█",
                "Bluetooth" + "  " + "█" * 5,
                "WiFi" + " " * 5 + "  " + "█" * 24,
            ),
        )

    def test_v7_exact_lines_with_notes(self):
        lines = art().bars_lines(("NFC", "WiFi"), (1, 4), ("cm", ""))
        self.assertEqual(
            lines,
            (
                "NFC " + "  " + "█" * 6 + " " * 18 + "  " + "cm",
                "WiFi" + "  " + "█" * 24,
            ),
        )

    def test_v7_largest_value_gives_bar_width(self):
        for values in ((1, 2), (1000, 3, 7), (5, 5), (999, 1000)):
            with self.subTest(values=values):
                labels = tuple(f"l{i}" for i in range(len(values)))
                lines = art().bars_lines(labels, values)
                biggest = values.index(max(values))
                self.assertEqual(lines[biggest].count("█"), art().BAR_WIDTH)

    def test_v7_bar_length_is_rounded_with_minimum_one(self):
        cases = {(1, 1000): 1, (100, 1000): 2, (500, 1000): 12, (250, 1000): 6, (2, 3): 16}
        for (value, top), expected in cases.items():
            with self.subTest(value=value, top=top):
                lines = art().bars_lines(("a", "b"), (value, top))
                self.assertEqual(lines[0].count("█"), expected)

    def test_v7_bars_start_in_the_same_column(self):
        for labels in LABEL_SETS:
            for with_notes in (False, True):
                values = tuple(range(1, len(labels) + 1))
                notes = tuple("nota" if i % 2 else "" for i in range(len(labels))) if with_notes else ()
                with self.subTest(labels=labels, notes=notes):
                    lines = art().bars_lines(labels, values, notes)
                    starts = {line.index("█") for line in lines}
                    self.assertEqual(starts, {max(len(label) for label in labels) + 2})

    def test_v7_notes_start_in_the_same_column(self):
        lines = art().bars_lines(("a", "bbbb", "cc"), (3, 100, 40), ("um", "dois", "três"))
        width = 4 + 2 + art().BAR_WIDTH + 2
        for line, note in zip(lines, ("um", "dois", "três")):
            with self.subTest(line=line):
                self.assertEqual(line[width:], note)

    def test_v7_no_trailing_spaces(self):
        lines = art().bars_lines(("a", "bbbb", "cc"), (3, 100, 40), ("um", "", ""))
        for line in lines:
            with self.subTest(line=line):
                self.assertEqual(line, line.rstrip())


# --------------------------------------------------------------------------
# diagram_lines
# --------------------------------------------------------------------------


class TestDiagramLines(unittest.TestCase):
    def test_v7_boxes_uses_boxes_lines_with_the_fields(self):
        d = diagram("boxes", ("RAM", "Disco"), notes=("volátil", "persistente"), arrows=False)
        self.assertEqual(
            art().diagram_lines(d),
            art().boxes_lines(("RAM", "Disco"), ("volátil", "persistente"), False),
        )

    def test_v7_chain_uses_chain_lines(self):
        d = diagram("chain", ("a", "b", "c"))
        self.assertEqual(art().diagram_lines(d), art().chain_lines(("a", "b", "c")))

    def test_v7_bars_uses_bars_lines_with_the_fields(self):
        d = diagram("bars", ("NFC", "WiFi"), notes=("cm", "dezenas de m"), values=(1, 50))
        self.assertEqual(
            art().diagram_lines(d),
            art().bars_lines(("NFC", "WiFi"), (1, 50), ("cm", "dezenas de m")),
        )

    def test_v7_caption_is_the_last_line(self):
        d = diagram("chain", ("a", "b"), caption="Uma legenda.")
        self.assertEqual(art().diagram_lines(d), art().chain_lines(("a", "b")) + ("Uma legenda.",))

    def test_v7_empty_caption_adds_no_line(self):
        d = diagram("boxes", ("RAM", "Disco"))
        self.assertEqual(art().diagram_lines(d), art().boxes_lines(("RAM", "Disco")))

    def test_v7_unknown_kind_is_a_value_error(self):
        with self.assertRaises(ValueError):
            art().diagram_lines(diagram("pie", ("a", "b")))

    def test_v7_notes_count_mismatch_is_a_value_error(self):
        for d in (
            diagram("boxes", ("a", "b"), notes=("x",)),
            diagram("boxes", ("a", "b"), notes=("x", "y", "z")),
            diagram("bars", ("a", "b"), notes=("x",), values=(1, 2)),
        ):
            with self.subTest(diagram=d):
                with self.assertRaises(ValueError):
                    art().diagram_lines(d)

    def test_v7_values_count_mismatch_is_a_value_error(self):
        for values in ((), (1,), (1, 2, 3)):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    art().diagram_lines(diagram("bars", ("a", "b"), values=values))

    def test_v7_line_of_exactly_max_width_is_accepted(self):
        label = "x" * (72 - len(" 1 ● "))
        lines = art().diagram_lines(diagram("chain", (label, "b")))
        self.assertEqual(max(len(line) for line in lines), 72)

    def test_v7_line_over_max_width_is_a_value_error(self):
        label = "x" * (73 - len(" 1 ● "))
        with self.assertRaises(ValueError):
            art().diagram_lines(diagram("chain", (label, "b")))

    def test_v7_wide_boxes_are_a_value_error(self):
        labels = tuple("y" * 15 for _ in range(4))  # 4 * 19 + 3 * 5 = 91 colunas
        with self.assertRaises(ValueError):
            art().diagram_lines(diagram("boxes", labels))

    def test_v7_caption_over_max_width_is_a_value_error(self):
        with self.assertRaises(ValueError):
            art().diagram_lines(diagram("chain", ("a", "b"), caption="z" * 73))

    def test_v7_caption_of_max_width_is_accepted(self):
        lines = art().diagram_lines(diagram("chain", ("a", "b"), caption="z" * 72))
        self.assertEqual(lines[-1], "z" * 72)


# --------------------------------------------------------------------------
# progress_bar
# --------------------------------------------------------------------------


class TestProgressBar(unittest.TestCase):
    def test_v7_mapping(self):
        cases = {
            (0, 10, 20): "░" * 20,
            (10, 10, 20): "█" * 20,
            (9, 10, 20): "█" * 18 + "░" * 2,
            (1, 3, 20): "█" * 6 + "░" * 14,
            (2, 3, 20): "█" * 13 + "░" * 7,
            (1, 1, 1): "█",
            (0, 1, 1): "░",
            (5, 12, 16): "█" * 6 + "░" * 10,
        }
        for (done, total, width), expected in cases.items():
            with self.subTest(done=done, total=total, width=width):
                self.assertEqual(art().progress_bar(done, total, width), expected)

    def test_v7_length_is_always_width(self):
        for total in (1, 3, 7, 12):
            for done in range(total + 1):
                for width in (1, 5, 20):
                    with self.subTest(done=done, total=total, width=width):
                        self.assertEqual(len(art().progress_bar(done, total, width)), width)

    def test_v7_only_full_when_done_equals_total(self):
        for done, total, width in ((99, 100, 10), (19, 20, 4), (11, 12, 16), (2, 3, 1)):
            with self.subTest(done=done, total=total, width=width):
                self.assertIn("░", art().progress_bar(done, total, width))

    def test_v7_invalid_arguments_are_value_errors(self):
        for done, total, width in ((0, 0, 10), (0, -1, 10), (1, 2, 0), (1, 2, -3), (-1, 2, 10), (3, 2, 10)):
            with self.subTest(done=done, total=total, width=width):
                with self.assertRaises(ValueError):
                    art().progress_bar(done, total, width)


# --------------------------------------------------------------------------
# track_line
# --------------------------------------------------------------------------


class TestTrackLine(unittest.TestCase):
    def test_v7_spec_examples(self):
        self.assertEqual(art().track_line(0, 3), "▲─·─·─·─◆")
        self.assertEqual(art().track_line(2, 3), "×─×─▲─·─◆")
        self.assertEqual(art().track_line(4, 3), "×─×─×─×─▲")
        self.assertEqual(art().track_line(9, 3), art().track_line(4, 3))

    def test_v7_other_positions(self):
        self.assertEqual(art().track_line(1, 3), "×─▲─·─·─◆")
        self.assertEqual(art().track_line(3, 3), "×─×─×─▲─◆")
        self.assertEqual(art().track_line(0, 0), "▲─◆")
        self.assertEqual(art().track_line(1, 0), "×─▲")
        self.assertEqual(art().track_line(5, 0), "×─▲")

    def test_v7_length(self):
        for limit in range(0, 8):
            for misses in range(0, limit + 4):
                with self.subTest(misses=misses, limit=limit):
                    self.assertEqual(len(art().track_line(misses, limit)), 2 * (limit + 2) - 1)

    def test_v7_negative_arguments_are_value_errors(self):
        for misses, limit in ((-1, 3), (0, -1), (-2, -2)):
            with self.subTest(misses=misses, limit=limit):
                with self.assertRaises(ValueError):
                    art().track_line(misses, limit)


# --------------------------------------------------------------------------
# emblem_lines
# --------------------------------------------------------------------------


class TestEmblemLines(unittest.TestCase):
    def test_v7_each_pair_of_rows_gives_half_blocks(self):
        self.assertEqual(art().emblem_lines(("#.#.", "..##")), ("▀ █▄",))

    def test_v7_four_rows_give_two_lines(self):
        rows = ("##", "#.", ".#", "..")
        self.assertEqual(art().emblem_lines(rows), ("█▀", " ▀"))

    def test_v7_trailing_spaces_are_kept(self):
        self.assertEqual(art().emblem_lines(("#..", "#..")), ("█  ",))

    def test_v7_returns_a_tuple(self):
        self.assertIsInstance(art().emblem_lines(["#", "#"]), tuple)

    def test_v7_boundaries_are_accepted(self):
        self.assertEqual(art().emblem_lines(("#", ".")), ("▀",))
        rows = tuple("#" * 16 for _ in range(8))
        self.assertEqual(art().emblem_lines(rows), tuple("█" * 16 for _ in range(4)))

    def test_v7_invalid_rows_are_value_errors(self):
        cases = (
            (),
            ("#",),
            ("#", "#", "#"),
            tuple("#" for _ in range(10)),
            ("", ""),
            ("#" * 17, "#" * 17),
            ("##", "#"),
            ("#x", "##"),
            ("# ", "##"),
            ("#O", ".."),
        )
        for rows in cases:
            with self.subTest(rows=rows):
                with self.assertRaises(ValueError):
                    art().emblem_lines(rows)


# --------------------------------------------------------------------------
# glyph_sample
# --------------------------------------------------------------------------


class TestGlyphSample(unittest.TestCase):
    def setUp(self):
        self.lines = art().glyph_sample()
        self.text = "\n".join(self.lines)

    def test_v7_contains_every_listed_character(self):
        for ch in SAMPLE_CHARS:
            with self.subTest(char=ch):
                self.assertIn(ch, self.text)

    def test_v7_no_line_is_longer_than_max_width(self):
        self.assertTrue(self.lines)
        for line in self.lines:
            with self.subTest(line=line):
                self.assertIsInstance(line, str)
                self.assertLessEqual(len(line), art().MAX_WIDTH)

    def test_v7_every_character_takes_one_column(self):
        for ch in set(self.text) - {"\n"}:
            with self.subTest(char=ch):
                self.assertNotIn(unicodedata.east_asian_width(ch), ("W", "F"))
                self.assertEqual(unicodedata.combining(ch), 0)

    def test_v7_includes_a_chain(self):
        markers = [line for line in self.lines if len(line) > 3 and line[3] in "●▼"]
        self.assertTrue(any(line.strip() == "▼" for line in markers))
        self.assertTrue(any(line[:2].strip().isdigit() and line[3:5] == "● " for line in markers))

    def test_v7_includes_boxes_with_aligned_corners(self):
        tops = [i for i, line in enumerate(self.lines) if "┌" in line and "┐" in line]
        self.assertTrue(tops)
        found = False
        for i in tops:
            lefts = columns(self.lines[i], "┌")
            for j in range(i + 2, len(self.lines)):
                if columns(self.lines[j], "└") == lefts:
                    found = True
                    break
        self.assertTrue(found)

    def test_v7_includes_a_track_line(self):
        self.assertTrue(any("─◆" in line or "─▲" in line for line in self.lines))

    def test_v7_includes_a_progress_bar(self):
        self.assertTrue(any("█░" in line for line in self.lines))

    def test_v7_includes_an_emblem(self):
        self.assertTrue(any(("▀" in line or "▄" in line) for line in self.lines))


class TestNoIO(unittest.TestCase):
    def test_v7_functions_are_deterministic(self):
        self.assertEqual(art().glyph_sample(), art().glyph_sample())
        self.assertEqual(art().boxes_lines(("a", "b")), art().boxes_lines(("a", "b")))


if __name__ == "__main__":
    unittest.main()
