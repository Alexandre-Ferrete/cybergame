"""Testes de cyberjogo.grading (especificação da fase 2, secção 3, e V7.4)."""

import unittest

from cyberjogo import grading
from cyberjogo.model import Exercise


def pattern_mission(*patterns: str) -> Exercise:
    return Exercise("mission", "?", target="O teu próprio computador", patterns=patterns)


def confirm_mission() -> Exercise:
    return Exercise("mission", "?", target="O teu próprio computador", confirm=True)


def code_exercise() -> Exercise:
    return Exercise("code", "?", function="f", starter="def f():\n    pass\n")


class TestGradePhase1(unittest.TestCase):
    def test_choice(self):
        ex = Exercise("choice", "?", options=("a", "b"), answer=1)
        self.assertIs(grading.grade(ex, 1), True)
        self.assertIs(grading.grade(ex, 0), False)

    def test_truefalse(self):
        ex = Exercise("truefalse", "?", answer=False)
        self.assertIs(grading.grade(ex, False), True)
        self.assertIs(grading.grade(ex, True), False)

    def test_short_ignores_case_and_spaces(self):
        ex = Exercise("short", "?", answers=("MAC address",))
        self.assertIs(grading.grade(ex, "  mac   ADDRESS "), True)
        self.assertIs(grading.grade(ex, "IP address"), False)

    def test_short_accepts_any_listed_answer(self):
        ex = Exercise("short", "?", answers=("MAC address", "endereço MAC", "MAC"))
        self.assertIs(grading.grade(ex, "Endereço mac"), True)
        self.assertIs(grading.grade(ex, "mac"), True)
        self.assertIs(grading.grade(ex, ""), False)

    def test_order(self):
        ex = Exercise("order", "?", items=("a", "b", "c"))
        self.assertIs(grading.grade(ex, ("a", "b", "c")), True)
        self.assertIs(grading.grade(ex, ("b", "a", "c")), False)


class TestGradeMissionWithPatterns(unittest.TestCase):
    def test_mis02_single_pattern_found(self):
        ex = pattern_mission(r"\d+\.\d+\.\d+\.\d+")
        self.assertIs(grading.grade(ex, "inet 192.168.1.20 netmask 255.255.255.0"), True)

    def test_mis02_single_pattern_not_found(self):
        ex = pattern_mission(r"\d+\.\d+\.\d+\.\d+")
        self.assertIs(grading.grade(ex, "não tenho rede"), False)

    def test_mis02_all_patterns_must_match(self):
        ex = pattern_mission(r"Mem", r"Swap", r"\d+")
        self.assertIs(grading.grade(ex, "Mem: 7900\nSwap: 2047"), True)
        self.assertIs(grading.grade(ex, "Mem: 7900"), False)
        self.assertIs(grading.grade(ex, "Swap: 2047"), False)
        self.assertIs(grading.grade(ex, "Mem e Swap sem números"), False)

    def test_mis02_only_the_last_pattern_fails(self):
        ex = pattern_mission(r"a", r"b", r"c")
        self.assertIs(grading.grade(ex, "a b"), False)
        self.assertIs(grading.grade(ex, "c b a"), True)

    def test_mis02_pattern_is_searched_anywhere_in_the_text(self):
        ex = pattern_mission(r"ttl=\d+")
        self.assertIs(grading.grade(ex, "64 bytes from 127.0.0.1: icmp_seq=1 ttl=64 time=0.03 ms"), True)

    def test_mis02_patterns_ignore_case(self):
        ex = pattern_mission(r"ubuntu", r"LTS")
        self.assertIs(grading.grade(ex, "Description: UBUNTU 24.04 lts"), True)

    def test_mis02_anchors_work_on_each_line_of_a_paste(self):
        ex = pattern_mission(r"^inet 127\.0\.0\.1", r"^fim$")
        text = "lo: flags=73<UP,LOOPBACK>\ninet 127.0.0.1 netmask 255.0.0.0\nfim\nresto"
        self.assertIs(grading.grade(ex, text), True)

    def test_mis02_anchored_pattern_fails_when_no_line_starts_with_it(self):
        ex = pattern_mission(r"^inet ")
        self.assertIs(grading.grade(ex, "lo: flags=73\n    inet 127.0.0.1"), False)

    def test_mis02_empty_text_is_wrong(self):
        ex = pattern_mission(r"\S+")
        self.assertIs(grading.grade(ex, ""), False)

    def test_mis02_empty_text_is_wrong_even_if_the_patterns_match_it(self):
        for pattern in (r".*", r"^$", r"\s*", r"^"):
            with self.subTest(pattern=pattern):
                ex = pattern_mission(pattern)
                self.assertIs(grading.grade(ex, ""), False)

    def test_mis02_blank_text_is_wrong_even_if_the_patterns_match_it(self):
        ex = pattern_mission(r"\s+")
        for text in (" ", "   ", "\n", " \t\n  \n"):
            with self.subTest(text=text):
                self.assertIs(grading.grade(ex, text), False)

    def test_mis02_non_blank_text_with_permissive_pattern_is_right(self):
        self.assertIs(grading.grade(pattern_mission(r"\S+"), "  meu-portatil\n"), True)


class TestGradeMissionWithConfirm(unittest.TestCase):
    def test_mis02_true_is_correct(self):
        self.assertIs(grading.grade(confirm_mission(), True), True)

    def test_mis02_false_is_wrong(self):
        self.assertIs(grading.grade(confirm_mission(), False), False)

    def test_mis02_only_the_value_true_is_correct(self):
        for answer in (1, 1.0, "sim", "True", "true", "x", None, [True], ""):
            with self.subTest(answer=answer):
                self.assertIs(grading.grade(confirm_mission(), answer), False)


class TestGradeCode(unittest.TestCase):
    def test_grade_raises_value_error_for_code(self):
        for answer in ("def f(): pass", True, None):
            with self.subTest(answer=answer):
                with self.assertRaises(ValueError):
                    grading.grade(code_exercise(), answer)


class TestCorrectAnswerText(unittest.TestCase):
    def test_choice_shows_the_right_option(self):
        ex = Exercise("choice", "?", options=("SSD", "RAM", "NIC"), answer=1)
        text = grading.correct_answer_text(ex)
        self.assertIn("RAM", text)
        self.assertNotIn("SSD", text)
        self.assertNotIn("NIC", text)

    def test_truefalse_text_depends_on_the_answer(self):
        true_text = grading.correct_answer_text(Exercise("truefalse", "?", answer=True))
        false_text = grading.correct_answer_text(Exercise("truefalse", "?", answer=False))
        self.assertTrue(true_text.strip())
        self.assertTrue(false_text.strip())
        self.assertNotEqual(true_text, false_text)

    def test_short_shows_an_accepted_answer(self):
        ex = Exercise("short", "?", answers=("MAC address", "MAC"))
        self.assertIn("MAC", grading.correct_answer_text(ex))

    def test_order_shows_the_items_in_the_right_order(self):
        ex = Exercise("order", "?", items=("SYN", "SYN-ACK", "ACK-final"))
        text = grading.correct_answer_text(ex)
        first = text.index("SYN")
        second = text.index("SYN-ACK")
        third = text.index("ACK-final")
        self.assertLess(first, second)
        self.assertLess(second, third)

    def test_cod05_raises_value_error_for_code(self):
        with self.assertRaises(ValueError):
            grading.correct_answer_text(code_exercise())

    def test_raises_value_error_for_mission_with_patterns(self):
        with self.assertRaises(ValueError):
            grading.correct_answer_text(pattern_mission(r"\S+"))

    def test_raises_value_error_for_mission_with_confirm(self):
        with self.assertRaises(ValueError):
            grading.correct_answer_text(confirm_mission())


class TestNormalise(unittest.TestCase):
    def test_ignores_case_and_extra_spaces(self):
        self.assertEqual(grading.normalise("  MAC   Address "), grading.normalise("mac address"))

    def test_different_texts_stay_different(self):
        self.assertNotEqual(grading.normalise("mac address"), grading.normalise("ip address"))


class TestParseOrder(unittest.TestCase):
    def test_maps_positions_to_items(self):
        self.assertEqual(grading.parse_order("3 1 2", ("x", "y", "z")), ("z", "x", "y"))

    def test_accepts_commas(self):
        self.assertEqual(grading.parse_order("2,1", ("x", "y")), ("y", "x"))

    def test_rejects_invalid(self):
        for text in ("1 1 2", "1 2", "1 2 4", "a b c", "", "0 1 2"):
            with self.subTest(text=text):
                self.assertIsNone(grading.parse_order(text, ("x", "y", "z")))


class TestScore(unittest.TestCase):
    def test_lic05_constants(self):
        self.assertEqual(grading.PASS_RATIO, 0.7)
        self.assertEqual(grading.TWO_STAR_RATIO, 0.9)

    def test_lic05_star_thresholds(self):
        self.assertEqual(grading.stars(0.0), 0)
        self.assertEqual(grading.stars(0.69), 0)
        self.assertEqual(grading.stars(0.70), 1)
        self.assertEqual(grading.stars(0.89), 1)
        self.assertEqual(grading.stars(0.90), 2)

    def test_stars_never_above_two(self):
        for score in (0.95, 0.99, 1.0):
            with self.subTest(score=score):
                self.assertEqual(grading.stars(score), 2)

    def test_stars_from_real_ratios(self):
        # 7 em 10 passa com 1 estrela; 9 em 10 dá 2; 6 em 10 não passa.
        self.assertEqual(grading.stars(grading.ratio(6, 10)), 0)
        self.assertEqual(grading.stars(grading.ratio(7, 10)), 1)
        self.assertEqual(grading.stars(grading.ratio(9, 10)), 2)
        self.assertEqual(grading.stars(grading.ratio(10, 10)), 2)

    def test_ratio(self):
        self.assertEqual(grading.ratio(3, 4), 0.75)
        self.assertEqual(grading.ratio(0, 4), 0.0)
        self.assertEqual(grading.ratio(4, 4), 1.0)

    def test_ratio_of_empty_lesson(self):
        self.assertEqual(grading.ratio(0, 0), 0.0)


class TestNormaliseV3(unittest.TestCase):
    """[v3] Secção 3: `normalise` ignora também os acentos e a pontuação final."""

    FINAL_PUNCTUATION = (".", ",", ";", ":", "!", "?")

    def test_lic03_spec_example_accents_and_case_are_ignored(self):
        self.assertEqual(grading.normalise("Endereço MAC"), grading.normalise("endereco mac"))
        self.assertEqual(grading.normalise("Endereço MAC"), "endereco mac")

    def test_lic03_spec_example_final_full_stop_is_removed(self):
        self.assertEqual(grading.normalise("3C."), "3c")

    def test_lic03_spec_example_spaces_before_final_punctuation_are_removed(self):
        self.assertEqual(grading.normalise("6 bytes ."), "6 bytes")

    def test_lic03_spec_example_spaces_accents_and_exclamation_mark(self):
        self.assertEqual(grading.normalise("  Autenticação   Multifator!"), "autenticacao multifator")

    def test_lic03_hyphen_in_the_middle_is_kept(self):
        self.assertEqual(grading.normalise("multi-fator"), "multi-fator")
        self.assertNotEqual(grading.normalise("multi-fator"), grading.normalise("multifator"))

    def test_lic03_punctuation_in_the_middle_is_kept(self):
        self.assertEqual(grading.normalise("1.5"), "1.5")
        self.assertEqual(grading.normalise("a, b; c: d! e? f"), "a, b; c: d! e? f")

    def test_lic03_middle_punctuation_is_kept_when_final_punctuation_is_removed(self):
        self.assertEqual(grading.normalise("1.5."), "1.5")
        self.assertEqual(grading.normalise("192.168.1.1!"), "192.168.1.1")

    def test_lic03_each_final_punctuation_character_is_removed(self):
        for mark in self.FINAL_PUNCTUATION:
            with self.subTest(mark=mark):
                self.assertEqual(grading.normalise("porta" + mark), "porta")

    def test_lic03_several_final_punctuation_characters_in_a_row_are_removed(self):
        for ending in ("...", "?!", "!!!", ".,;:!?", " ...", "?  "):
            with self.subTest(ending=ending):
                self.assertEqual(grading.normalise("porta" + ending), "porta")

    def test_lic03_text_with_only_punctuation_gives_empty_text(self):
        for text in (".", "...", "?!", ".,;:!?", " . ", "  ?!  "):
            with self.subTest(text=text):
                self.assertEqual(grading.normalise(text), "")

    def test_lic03_empty_and_blank_text_give_empty_text(self):
        for text in ("", " ", " \t\n "):
            with self.subTest(text=text):
                self.assertEqual(grading.normalise(text), "")

    def test_lic03_punctuation_at_the_start_is_kept(self):
        self.assertEqual(grading.normalise(".com"), ".com")
        self.assertEqual(grading.normalise("?a"), "?a")

    def test_lic03_other_final_characters_are_kept(self):
        for text in ("c#", "a-", "(b)", "50%", "a/", 'x"', "wpa2*"):
            with self.subTest(text=text):
                self.assertEqual(grading.normalise(text), text)

    def test_lic03_cedilla_becomes_c(self):
        self.assertEqual(grading.normalise("ç"), "c")
        self.assertEqual(grading.normalise("Ç"), "c")
        self.assertEqual(grading.normalise("cabeçalho"), "cabecalho")

    def test_lic03_portuguese_accents_are_removed(self):
        pairs = (
            ("á", "a"), ("à", "a"), ("â", "a"), ("ã", "a"), ("é", "e"), ("ê", "e"),
            ("í", "i"), ("ó", "o"), ("ô", "o"), ("õ", "o"), ("ú", "u"),
            ("Á", "a"), ("Õ", "o"), ("É", "e"),
        )
        for accented, plain in pairs:
            with self.subTest(letter=accented):
                self.assertEqual(grading.normalise(accented), plain)

    def test_lic03_decomposed_accents_are_removed_too(self):
        # "e" seguido do acento agudo combinante (U+0301): a mesma letra em forma decomposta.
        self.assertEqual(grading.normalise("memo\u0301ria"), "memoria")
        self.assertEqual(grading.normalise("memória"), "memoria")

    def test_lic03_case_and_inner_spaces_still_ignored(self):
        self.assertEqual(grading.normalise("  MAC \t  Address\n"), "mac address")

    def test_lic03_different_words_stay_different(self):
        self.assertNotEqual(grading.normalise("endereço MAC"), grading.normalise("endereço IP"))
        self.assertNotEqual(grading.normalise("3C"), grading.normalise("3D"))


class TestGradeShortV3(unittest.TestCase):
    """[v3] Uma resposta `short` certa escrita à pressa não é dada como errada."""

    def exercise(self) -> Exercise:
        return Exercise("short", "?", answers=("endereço MAC",))

    def test_lic03_answer_without_accents_is_accepted(self):
        self.assertIs(grading.grade(self.exercise(), "endereco mac"), True)

    def test_lic03_answer_in_capitals_with_final_full_stop_is_accepted(self):
        self.assertIs(grading.grade(self.exercise(), "ENDEREÇO MAC."), True)

    def test_lic03_exact_answer_is_accepted(self):
        self.assertIs(grading.grade(self.exercise(), "endereço MAC"), True)

    def test_lic03_different_answer_is_rejected(self):
        self.assertIs(grading.grade(self.exercise(), "endereço IP"), False)

    def test_lic03_empty_and_punctuation_only_answers_are_rejected(self):
        for answer in ("", "   ", ".", "?!"):
            with self.subTest(answer=answer):
                self.assertIs(grading.grade(self.exercise(), answer), False)

    def test_lic03_accepted_answer_written_without_accents_matches_an_accented_reply(self):
        ex = Exercise("short", "?", answers=("autenticacao multifator",))
        self.assertIs(grading.grade(ex, "Autenticação Multifator!"), True)

    def test_lic03_accepted_answer_with_final_punctuation_matches_a_plain_reply(self):
        ex = Exercise("short", "?", answers=("3C.",))
        self.assertIs(grading.grade(ex, "3c"), True)

    def test_lic03_hyphen_still_makes_a_different_answer(self):
        ex = Exercise("short", "?", answers=("multifator",))
        self.assertIs(grading.grade(ex, "multi-fator"), False)
        self.assertIs(grading.grade(ex, "Multifator."), True)


class TestNormaliseV4(unittest.TestCase):
    """[v4] A pontuação final e os espaços são retirados até não sobrar nenhum."""

    def test_lic03_spec_example_punctuation_space_punctuation(self):
        self.assertEqual(grading.normalise("porta! ?"), "porta")

    def test_lic03_spec_example_several_groups_separated_by_spaces(self):
        self.assertEqual(grading.normalise("ok . , ;"), "ok")

    def test_lic03_many_alternating_spaces_and_punctuation_are_removed(self):
        self.assertEqual(grading.normalise("sim !  ! :  ?  . "), "sim")

    def test_lic03_middle_punctuation_survives_repeated_final_removal(self):
        self.assertEqual(grading.normalise("1.5 . ."), "1.5")
        self.assertEqual(grading.normalise("a, b ; :"), "a, b")

    def test_lic03_only_spaced_punctuation_gives_empty_text(self):
        self.assertEqual(grading.normalise(" . , ; : ! ? "), "")

    def test_lic03_short_answer_with_spaced_final_punctuation_is_accepted(self):
        ex = Exercise("short", "?", answers=("porta",))
        self.assertIs(grading.grade(ex, "Porta! ?"), True)
        self.assertIs(grading.grade(ex, "portas! ?"), False)


class TestParseOrderCompactV4(unittest.TestCase):
    """[v4] Algarismos sem separadores, quando não há ambiguidade (até 9 itens)."""

    FOUR = ("a", "b", "c", "d")

    def test_lic03_spec_example_four_digits_without_separators(self):
        self.assertEqual(grading.parse_order("2431", self.FOUR), ("b", "d", "c", "a"))

    def test_lic03_compact_form_equals_the_separated_forms(self):
        for text in ("2 4 3 1", "2,4,3,1"):
            with self.subTest(text=text):
                self.assertEqual(grading.parse_order(text, self.FOUR), ("b", "d", "c", "a"))
                self.assertEqual(grading.parse_order("2431", self.FOUR), grading.parse_order(text, self.FOUR))

    def test_lic03_identity_and_reverse_orders(self):
        self.assertEqual(grading.parse_order("1234", self.FOUR), self.FOUR)
        self.assertEqual(grading.parse_order("4321", self.FOUR), ("d", "c", "b", "a"))

    def test_lic03_surrounding_spaces_are_ignored(self):
        self.assertEqual(grading.parse_order("  2431 \n", self.FOUR), ("b", "d", "c", "a"))

    def test_lic03_compact_text_that_is_not_a_permutation_gives_none(self):
        for text in ("2231", "243", "0123", "24315", "1235", "1111", "5678"):
            with self.subTest(text=text):
                self.assertIsNone(grading.parse_order(text, self.FOUR))

    def test_lic03_compact_text_with_other_characters_gives_none(self):
        for text in ("24a1", "2.431", "-2431", "+2431", "24 31"):
            with self.subTest(text=text):
                self.assertIsNone(grading.parse_order(text, self.FOUR))

    def test_lic03_digits_of_other_alphabets_are_not_positions(self):
        # Só os algarismos ASCII contam: U+0662 U+0664 U+0663 U+0661 não é "2431".
        self.assertIsNone(grading.parse_order("\u0662\u0664\u0663\u0661", self.FOUR))

    def test_lic03_two_items(self):
        self.assertEqual(grading.parse_order("21", ("x", "y")), ("y", "x"))
        self.assertIsNone(grading.parse_order("22", ("x", "y")))

    def test_lic03_nine_items_still_accept_the_compact_form(self):
        nine = tuple("abcdefghi")
        self.assertEqual(grading.parse_order("987654321", nine), tuple("ihgfedcba"))
        self.assertEqual(grading.parse_order("123456789", nine), nine)

    def test_lic03_ten_items_need_separators(self):
        ten = tuple("abcdefghij")
        for text in ("12345678910", "10987654321", "1234567890", "0123456789"):
            with self.subTest(text=text):
                self.assertIsNone(grading.parse_order(text, ten))

    def test_lic03_ten_items_with_separators_still_work(self):
        ten = tuple("abcdefghij")
        self.assertEqual(grading.parse_order("10 9 8 7 6 5 4 3 2 1", ten), tuple("jihgfedcba"))
        self.assertEqual(grading.parse_order("1,2,3,4,5,6,7,8,9,10", ten), ten)

    def test_lic03_order_exercise_answered_in_compact_form_is_graded_like_the_separated_one(self):
        ex = Exercise("order", "?", items=("um", "dois", "três"))
        for shown in (("três", "um", "dois"), ("dois", "três", "um")):
            with self.subTest(shown=shown):
                positions = [shown.index(item) + 1 for item in ex.items]
                separated = grading.parse_order(" ".join(str(n) for n in positions), shown)
                compact = grading.parse_order("".join(str(n) for n in positions), shown)
                self.assertEqual(separated, ex.items)
                self.assertEqual(compact, ex.items)
                self.assertIs(grading.grade(ex, compact), True)


def shell_exercise(answers=("CafeLivre",), patterns=()) -> Exercise:
    return Exercise("shell", "?", answers=tuple(answers), patterns=tuple(patterns))


class TestGradeShellV7(unittest.TestCase):
    """V7.4: o tipo shell compara com answers (normalise) ou com todos os patterns."""

    def test_v7_exact_answer_is_right(self):
        self.assertIs(grading.grade(shell_exercise(), "CafeLivre"), True)

    def test_v7_different_answer_is_wrong(self):
        self.assertIs(grading.grade(shell_exercise(), "Escritorio"), False)

    def test_v7_answer_is_normalised_like_short(self):
        ex = shell_exercise(answers=("Endereço físico",))
        for text in ("endereco fisico", "  ENDEREÇO   físico. ", "Endereço Físico!"):
            with self.subTest(text=text):
                self.assertIs(grading.grade(ex, text), True)

    def test_v7_accepted_answer_written_with_final_punctuation_matches(self):
        ex = shell_exercise(answers=("ip link.",))
        self.assertIs(grading.grade(ex, "IP LINK"), True)

    def test_v7_any_listed_answer_is_right(self):
        ex = shell_exercise(answers=("ip link", "ip link show", "ip a"))
        self.assertIs(grading.grade(ex, "ip link show"), True)
        self.assertIs(grading.grade(ex, "ip a"), True)
        self.assertIs(grading.grade(ex, "ip route"), False)

    def test_v7_answer_must_match_whole_not_a_part(self):
        ex = shell_exercise(answers=("ip link",))
        self.assertIs(grading.grade(ex, "ip link set eth0 down"), False)
        self.assertIs(grading.grade(ex, "ip"), False)

    def test_v7_all_patterns_found_is_right_even_if_no_answer_matches(self):
        ex = shell_exercise(answers=("ip link",), patterns=(r"\bip\b", r"\blink\b"))
        self.assertIs(grading.grade(ex, "sudo ip -c link"), True)

    def test_v7_one_pattern_missing_is_wrong(self):
        ex = shell_exercise(answers=("ip link",), patterns=(r"\bip\b", r"\blink\b"))
        self.assertIs(grading.grade(ex, "ip addr"), False)

    def test_v7_patterns_ignore_case(self):
        ex = shell_exercise(answers=("x",), patterns=(r"cafelivre",))
        self.assertIs(grading.grade(ex, "CAFELIVRE"), True)

    def test_v7_patterns_run_on_text_with_whitespace_collapsed(self):
        # O texto é " ".join(answer.split()): tabulações, mudanças de linha e espaços
        # repetidos passam a um espaço, e as pontas ficam sem espaços.
        ex = shell_exercise(answers=("x",), patterns=(r"^ip link$",))
        self.assertIs(grading.grade(ex, "  ip\t \n link \n"), True)

    def test_v7_pattern_with_single_space_matches_across_lines(self):
        ex = shell_exercise(answers=("x",), patterns=(r"nmcli device",))
        self.assertIs(grading.grade(ex, "nmcli\n\ndevice"), True)

    def test_v7_answers_still_count_when_patterns_fail(self):
        ex = shell_exercise(answers=("CafeLivre",), patterns=(r"^nunca$",))
        self.assertIs(grading.grade(ex, "cafelivre"), True)

    def test_v7_without_patterns_only_answers_count(self):
        ex = shell_exercise(answers=("CafeLivre",))
        self.assertIs(grading.grade(ex, "Cafe"), False)

    def test_v7_empty_text_is_wrong(self):
        ex = shell_exercise(answers=("CafeLivre",), patterns=(r".*",))
        self.assertIs(grading.grade(ex, ""), False)

    def test_v7_blank_text_is_wrong(self):
        ex = shell_exercise(answers=("CafeLivre",), patterns=(r".*",))
        for text in (" ", "   ", "\t\n "):
            with self.subTest(text=repr(text)):
                self.assertIs(grading.grade(ex, text), False)

    def test_v7_non_text_values_are_wrong(self):
        ex = shell_exercise(answers=("1", "True", "None"), patterns=(r".*",))
        for value in (None, 1, True, 0, 1.5, ["1"], ("True",), {"a": 1}):
            with self.subTest(value=value):
                self.assertIs(grading.grade(ex, value), False)


class TestCorrectAnswerTextShellV7(unittest.TestCase):
    def test_v7_shows_the_first_answer(self):
        ex = shell_exercise(answers=("CafeLivre", "cafe livre"))
        self.assertEqual(grading.correct_answer_text(ex), "CafeLivre")

    def test_v7_first_answer_even_with_patterns(self):
        ex = shell_exercise(answers=("ip link", "ip l"), patterns=(r"ip",))
        self.assertEqual(grading.correct_answer_text(ex), "ip link")

    def test_v7_shows_the_answer_exactly_as_written(self):
        ex = shell_exercise(answers=("Endereço Físico",))
        self.assertEqual(grading.correct_answer_text(ex), "Endereço Físico")


if __name__ == "__main__":
    unittest.main()
