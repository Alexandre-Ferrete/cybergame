"""Testes do conteúdo real dos níveis 1, 2 e 5 no formato `case` (especificação da fase 2, V7.14).

Leem a pasta `conteudo` do repositório, sem lhe tocar. Os valores que V7.14 manda
manter sem alterações (títulos, ligações, cartões, consulta, ferramenta, flag e o
exercício `code` do boss) estão escritos aqui tal como estavam antes do bloco v7;
os textos dos cartões e da consulta são comparados pelo seu SHA-256.
"""

import contextlib
import functools
import hashlib
import io
import re
import unittest
from pathlib import Path

from cyberjogo import content, grading

REAL_CONTENT = Path(__file__).resolve().parent.parent / "conteudo" / "cyber"
SOLUTIONS = REAL_CONTENT / "mundo-01" / "solucoes"
CASE_NUMBERS = (1, 2, 5)
CLASSIC_NUMBERS = (3, 4) + tuple(range(6, 16))


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# Valores de antes do bloco v7, que V7.14 manda manter.
UNCHANGED = {
    1: {
        "id": "m01-n001",
        "title": "O que há dentro de um computador",
        "kind": "lesson",
        "roadmap": "Computer Hardware Components",
        "links": (
            ("What is computer hardware? (IBM)", "https://www.ibm.com/think/topics/hardware"),
            ("Vídeo: Computer Components for Dummies", "https://www.youtube.com/watch?v=cZs6kh0WFRY"),
        ),
        "cards": (
            ("CPU, RAM e armazenamento", "b61a16cfe7e0d4b62ec3327fea633c1ef5c10c816987c8503abaea2c17faab99"),
            ("Motherboard e firmware", "61aa646b871b612e05a6b1498a13976de4818d03010c97bd004faf789fe29a5e"),
            ("Placa de rede e MAC address", "f5ee72dd834e05f7a647d9467fff89088ea95fce2f7175a49de566a298acc896"),
            ("Porque é que o hardware interessa à segurança",
             "b8cacee0c8dabe435247a5435a4ce31037285e5819cb05a7f29b23645252dd9f"),
        ),
        "reference": "12e74d35e266a0b67343cedd0323758f7e1882ee3e9ab27a2ce088a853434d51",
    },
    2: {
        "id": "m01-n002",
        "title": "Ligações sem fios",
        "kind": "lesson",
        "roadmap": "Connection Types and their function",
        "links": (
            ("Network connection types explained", "https://nordvpn.com/blog/network-connection-types/"),
            ("Bluetooth in Cyber Security", "https://www.zenarmor.com/docs/network-basics/what-is-bluetooth"),
            ("Vídeo: That's How Wi-Fi Works", "https://youtu.be/hePLDVbULZc"),
        ),
        "cards": (
            ("WiFi e Bluetooth", "c985a38c0dea539e679de1c9ff50e53cdc60063e3d2076e19c56e41f34180adc"),
            ("NFC e infravermelhos", "8cdfe3da5a070cfe2a13b8018944203bea563491554f91f8ba6874359ed88554"),
            ("Alcance e superfície de ataque", "adca3a311686716ac9a93b8e59c27d855cbf7fe202d4cefeba78b663abb740e1"),
        ),
        "reference": "40222d23b8eebabde418dbbe7229a1f4181fc60550e542ec283682e3ea145936",
    },
    5: {
        "id": "m01-n005",
        "title": "Boss: auditoria ao escritório",
        "kind": "zone_boss",
        "roadmap": "Fundamental IT Skills",
        "links": (("Cyber Security Roadmap (roadmap.sh)", "https://roadmap.sh/cyber-security"),),
        "cards": (
            ("A tua primeira auditoria", "77bea111f67e20506c737e004b05c87a292a99178781037f8cf56e09b091bffa"),
        ),
        "reference": None,
    },
}

BOOT_STEPS = (
    "Carregas no botão de ligar",
    "O firmware (UEFI) arranca e testa o hardware",
    "O bootloader carrega o sistema operativo",
    "Aparece o ecrã de início de sessão",
)

BOSS_TOOL = "Classificador de ligações"
BOSS_FLAG = "FLAG{cabos_portas_e_um_script}"
CONNECTION_TYPE_STARTER = (
    'def connection_type(name):\n'
    '    # name é um texto em minúsculas, por exemplo "wifi" ou "usb"\n'
    '    # devolve "sem fios", "com fios" ou "desconhecida"\n'
    '    pass\n'
)
CONNECTION_TYPE_HINTS = (
    "Começa por um só caso: como dirias se name é uma das quatro ligações sem fios? Já o fizeste no nível 4.",
    "Depois de um if com return, podes escrever outro if para o grupo seguinte.",
    "Se nenhum dos dois if devolveu nada, o nome não está em nenhuma lista: o último return trata desse caso.",
)
CONNECTION_TYPE_CHECKS = (
    ("WiFi", ("wifi",), "sem fios"),
    ("Bluetooth", ("bluetooth",), "sem fios"),
    ("NFC", ("nfc",), "sem fios"),
    ("Infravermelhos", ("infravermelhos",), "sem fios"),
    ("Ethernet", ("ethernet",), "com fios"),
    ("USB", ("usb",), "com fios"),
    ("HDMI", ("hdmi",), "com fios"),
    ("DisplayPort", ("displayport",), "com fios"),
    ("Thunderbolt", ("thunderbolt",), "com fios"),
    ("Um nome que não está no inventário", ("fax",), "desconhecida"),
    ("Texto vazio", ("",), "desconhecida"),
)

MAC_ACCEPTED = (
    "    link/ether 08:00:27:4e:66:a1 brd ff:ff:ff:ff:ff:ff",
    "   Physical Address. . . . . . . . . : 00-1A-2B-3C-4D-5E",
    "   Endereço Físico . . . . . . . . . : 00-1A-2B-3C-4D-5E",
    "\tether a4:83:e7:12:34:56",
)
MAC_REJECTED = (
    "    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00",
    "ff:ff:ff:ff:ff:ff",
    "192.168.1.23",
    "08:00:27:4e:66",
)

# Temas das 10 perguntas do boss 5 que se mantêm, com palavras que os identificam.
BOSS5_TOPICS = {
    "cifra do disco": ("cifr",),
    "MAC spoofing": ("mac",),
    "firmware": ("firmware",),
    "alcance": ("alcance", "distância"),
    "Bluetooth desligado": ("bluetooth",),
    "juice jacking": ("juice jacking", "carreg"),
    "Thunderbolt e DMA": ("thunderbolt", "dma"),
    "USB-C": ("usb-c",),
    "caixa desconhecida no cabo de rede": ("caixa",),
    "escuta em rede por cabo": ("cabo",),
}


@functools.lru_cache(maxsize=None)
def world1() -> tuple:
    levels = content.load_levels(REAL_CONTENT)
    return tuple(sorted((lv for lv in levels if lv.world == 1), key=lambda lv: lv.number))


def level(number: int):
    found = [lv for lv in world1() if lv.number == number]
    if len(found) != 1:
        raise AssertionError(f"o Mundo 1 devia ter exatamente um nível com o número {number}")
    return found[0]


def of_type(lv, kind: str) -> list:
    return [(position, ex) for position, ex in enumerate(lv.exercises, start=1) if ex.type == kind]


def diagrams_of(lv) -> list:
    found = [lv.guess.diagram] if lv.guess is not None and lv.guess.diagram is not None else []
    return found + [ex.diagram for ex in lv.exercises if ex.diagram is not None]


def exercise_text(ex) -> str:
    """Texto de um exercício que o jogador lê, em minúsculas."""
    parts = [ex.prompt, ex.explanation, ex.teach, ex.evidence, ex.result]
    parts += list(ex.options) + list(ex.items) + list(ex.answers)
    parts += [f"{command.input}\n{command.output}" for command in ex.commands]
    return "\n".join(parts).lower()


def correct_option(ex) -> str:
    return ex.options[ex.answer]


# --------------------------------------------------------------------------
# V7.17: "texto anterior" e "texto próprio" de um exercício
# --------------------------------------------------------------------------


def commands_text(ex) -> list:
    return [part for command in ex.commands for part in (command.input, command.output)]


def earlier_text(lv, position: int) -> str:
    """Texto anterior (V7.17) do exercício na posição `position` (1..n), em minúsculas."""
    parts = [lv.hook]
    if lv.guess is not None:
        parts += [lv.guess.prompt, *lv.guess.options, *lv.guess.consequences, lv.guess.teach]
    for ex in lv.exercises[: position - 1]:
        parts += [ex.prompt, *ex.options, *ex.items, ex.evidence, ex.explanation, ex.teach, ex.result]
        parts += commands_text(ex)
    return "\n".join(parts).lower()


def own_text(ex) -> str:
    """Texto próprio (V7.17) de um exercício, em minúsculas."""
    return "\n".join([ex.prompt, ex.evidence, *commands_text(ex)]).lower()


def flat(text: str) -> str:
    """Minúsculas e espaços seguidos reduzidos a um, para procurar um texto noutro."""
    return " ".join(text.lower().split())


def appears(needle: str, haystack: str) -> bool:
    return flat(needle) in flat(haystack)


def first_word(text: str) -> str:
    return text.split()[0]


def has_word(word: str, text: str) -> bool:
    """`word` aparece em `text` como palavra inteira (sem distinguir maiúsculas).

    Usado para o nome do programa: `ip` não deve contar por aparecer dentro de `tipo`.
    """
    return re.search(rf"(?<![\w-]){re.escape(word.lower())}(?![\w-])", text.lower()) is not None


def host_name(host: str) -> str:
    """Nome de máquina de um `host` como `analista@soc:~$`: o que está entre `@` e `:`."""
    return host.split("@", 1)[1].split(":", 1)[0]


def slice_exercises(types: tuple) -> list:
    """(nível, posição, exercício) de cada exercício dos tipos dados nos níveis 1, 2 e 5."""
    return [
        (lv, position, ex)
        for lv in (level(number) for number in CASE_NUMBERS)
        for position, ex in enumerate(lv.exercises, start=1)
        if ex.type in types
    ]


def command_shells(numbers: tuple) -> list:
    return [
        (lv, position, ex)
        for lv, position, ex in slice_exercises(("shell",))
        if ex.expect == "command" and lv.number in numbers
    ]


def teach_and_explanations(lv) -> list:
    texts = [lv.guess.teach] if lv.guess is not None else []
    return texts + [f"{ex.teach}\n{ex.explanation}" for ex in lv.exercises]


NMCLI_ACCEPTED = (
    "nmcli -f SSID,SECURITY device wifi list",
    "nmcli device wifi list",
    "nmcli dev wifi",
    "nmcli d wifi list",
    "sudo nmcli device wifi list",
)
NMCLI_REJECTED = (
    "nmcli device wifi connect CafeDoCanto password x",
    "nmcli device wifi rescan",
    "nmcli device wifi show-password",
    "nmcli dxyz wifi",
    "nmcli",
)
MAC_NAME_ACCEPTED = ("MAC address", "MAC-address", "endereço físico", "physical address", "hardware address")


class TestTextHelpersV717(unittest.TestCase):
    """Controlo das ajudas: sem isto os testes de V7.17 poderiam passar por engano."""

    def test_earlier_text_of_the_first_exercise_is_hook_and_guess(self):
        lv = level(1)
        text = earlier_text(lv, 1)
        self.assertIn(flat(lv.hook)[:30], flat(text))
        self.assertIn(flat(lv.guess.teach)[:30], flat(text))
        self.assertNotIn(flat(lv.exercises[0].prompt), flat(text))

    def test_earlier_text_grows_with_the_earlier_exercises(self):
        lv = level(1)
        self.assertIn(flat(lv.exercises[0].prompt), flat(earlier_text(lv, 2)))
        self.assertIn(flat(lv.exercises[0].explanation), flat(earlier_text(lv, 2)))

    def test_has_word_needs_a_whole_word(self):
        self.assertTrue(has_word("ip", "corre ip link"))
        self.assertFalse(has_word("ip", "de que tipo é"))

    def test_host_name(self):
        self.assertEqual(host_name("analista@soc:~$"), "soc")
        self.assertEqual(host_name("ana@portatil-07:/tmp$"), "portatil-07")


class TestTermShownBeforeAskedV717(unittest.TestCase):
    def test_v7_17_short_answer_appears_in_the_earlier_text(self):
        shorts = slice_exercises(("short",))
        self.assertGreaterEqual(len(shorts), 1)
        for lv, position, ex in shorts:
            with self.subTest(level=lv.id, position=position, answer=ex.answers[0]):
                self.assertTrue(appears(ex.answers[0], earlier_text(lv, position)))

    def test_v7_17_command_shell_program_appears_before_or_in_the_prompt(self):
        shells = command_shells(CASE_NUMBERS)
        self.assertGreaterEqual(len(shells), 1)
        for lv, position, ex in shells:
            program = first_word(ex.answers[0])
            with self.subTest(level=lv.id, position=position, program=program):
                self.assertTrue(has_word(program, earlier_text(lv, position) + "\n" + ex.prompt))

    def test_v7_17_command_shell_whole_answer_was_shown_before(self):
        level_two_inputs = [command.input for ex in level(2).exercises for command in ex.commands]
        for lv, position, ex in command_shells(CASE_NUMBERS):
            answer = ex.answers[0]
            with self.subTest(level=lv.id, position=position, answer=answer):
                shown = appears(answer, earlier_text(lv, position))
                if lv.number == 5:
                    shown = shown or any(flat(answer) == flat(command) for command in level_two_inputs)
                self.assertTrue(shown)

    def test_v7_17_answer_is_not_in_its_own_prompt(self):
        for lv, position, ex in slice_exercises(("short", "shell")):
            with self.subTest(level=lv.id, position=position, answer=ex.answers[0]):
                self.assertFalse(appears(ex.answers[0], ex.prompt))


class TestLevelOneV717(unittest.TestCase):
    def setUp(self):
        self.lv = level(1)
        shorts = [(p, ex) for p, ex in of_type(self.lv, "short") if flat(ex.answers[0]) == "mac address"]
        self.assertEqual(len(shorts), 1, "o nível 1 devia ter um short cuja resposta mostrada é MAC address")
        self.short_position, self.short = shorts[0]
        missions = [(p, ex) for p, ex in of_type(self.lv, "mission") if ex.patterns]
        self.assertEqual(len(missions), 1)
        self.mission_position, self.mission = missions[0]

    def test_v7_17_mac_mission_comes_before_the_mac_address_short(self):
        self.assertLess(self.mission_position, self.short_position)

    def test_v7_17_mac_mission_prompt_says_mac_address(self):
        self.assertIn("MAC address", self.mission.prompt)

    def test_v7_17_mac_address_short_accepts_the_other_names(self):
        for text in MAC_NAME_ACCEPTED:
            with self.subTest(text=text):
                self.assertIs(grading.grade(self.short, text), True)

    def test_v7_17_mac_address_short_still_rejects_other_terms(self):
        for text in ("IP address", "RAM", "endereço IP", ""):
            with self.subTest(text=text):
                self.assertIs(grading.grade(self.short, text), False)

    def test_v7_17_boot_order_prompt_does_not_say_seized(self):
        orders = of_type(self.lv, "order")
        self.assertGreaterEqual(len(orders), 1)
        for position, ex in orders:
            with self.subTest(position=position):
                self.assertNotIn("apreendido", ex.prompt.lower())

    def test_v7_17_some_teach_or_explanation_mentions_cpu(self):
        self.assertTrue(any("CPU" in text for text in teach_and_explanations(self.lv)))


class TestLevelTwoV717(unittest.TestCase):
    def setUp(self):
        self.lv = level(2)
        self.answer_shells = [(p, ex) for p, ex in of_type(self.lv, "shell") if ex.expect == "answer"]
        self.assertGreaterEqual(len(self.answer_shells), 1)

    def test_v7_17_answer_shell_explains_the_evil_twin(self):
        texts = [f"{ex.explanation}\n{ex.teach}".lower() for _, ex in self.answer_shells]
        self.assertTrue(any("evil twin" in text for text in texts), texts)

    def test_v7_17_answer_shell_says_the_access_point_sees_the_traffic(self):
        # Verificação por palavras-chave: a explicação fala do tráfego que passa pelo ponto de acesso.
        texts = [f"{ex.explanation}\n{ex.teach}".lower() for _, ex in self.answer_shells]
        self.assertTrue(any("evil twin" in text and "tráfego" in text for text in texts), texts)

    def test_v7_17_later_command_shell_repeats_a_command_of_the_answer_shell(self):
        found = []
        for answer_position, answer_shell in self.answer_shells:
            inputs = {flat(command.input) for command in answer_shell.commands}
            for position, ex in of_type(self.lv, "shell"):
                if position > answer_position and ex.expect == "command" and flat(ex.answers[0]) in inputs:
                    found.append(position)
        self.assertGreaterEqual(len(found), 1)

    def test_v7_17_nfc_appears_before_the_nfc_short(self):
        shorts = [(p, ex) for p, ex in of_type(self.lv, "short")
                  if any(flat(answer) == "nfc" for answer in ex.answers)]
        self.assertGreaterEqual(len(shorts), 1, "o nível 2 devia ter um short cuja resposta é NFC")
        for position, _ex in shorts:
            with self.subTest(position=position):
                self.assertIn("nfc", earlier_text(self.lv, position))

    def test_v7_17_ten_metres_appears_before_the_range_order(self):
        orders = [p for p, ex in of_type(self.lv, "order") if ex.items == ("NFC", "Bluetooth", "WiFi")]
        self.assertEqual(len(orders), 1)
        self.assertIn("10 metros", flat(earlier_text(self.lv, orders[0])))

    def test_v7_17_wpa3_and_shared_wpa2_password(self):
        # Verificação por palavras-chave: WPA3, WPA2, palavra-passe partilhada e decifrar no mesmo texto.
        keys = ("WPA3", "wpa2", "partilhad", "decifr")
        texts = teach_and_explanations(self.lv)
        matching = [t for t in texts if "WPA3" in t and all(key in t.lower() for key in keys[1:])]
        self.assertGreaterEqual(len(matching), 1, texts)


class TestLevelFiveV717(unittest.TestCase):
    def setUp(self):
        self.lv = level(5)

    def test_v7_17_order_prompt_says_typical(self):
        orders = of_type(self.lv, "order")
        self.assertGreaterEqual(len(orders), 1)
        for position, ex in orders:
            with self.subTest(position=position):
                self.assertIn("típic", ex.prompt.lower())

    def test_v7_17_ip_neigh_explanation_is_not_certain(self):
        shells = [ex for _, ex in of_type(self.lv, "shell")
                  if any(first_word(c.input) == "ip" and "neigh" in c.input.split()[1:2] for c in ex.commands)]
        self.assertGreaterEqual(len(shells), 1, "o nível 5 devia ter um shell de ip neigh")
        for ex in shells:
            self.assertIn("provavelmente", ex.explanation.lower())


class TestSliceShellsV717(unittest.TestCase):
    def test_v7_17_hostname_output_is_the_host_name(self):
        found = 0
        for lv, position, ex in slice_exercises(("shell",)):
            host = ex.host or "analista@soc:~$"
            for command in ex.commands:
                if command.input.strip() == "hostname":
                    found += 1
                    with self.subTest(level=lv.id, position=position, host=host):
                        self.assertEqual(command.output.strip(), host_name(host))
        self.assertGreaterEqual(found, 1, "nenhum shell da fatia corre hostname")

    def nmcli_shells(self) -> list:
        return [(lv, p, ex) for lv, p, ex in command_shells((2, 5)) if ex.answers[0].startswith("nmcli")]

    def test_v7_17_nmcli_list_shell_exists(self):
        self.assertGreaterEqual(len(self.nmcli_shells()), 1)

    def test_v7_17_nmcli_list_shell_accepts_the_list_variants(self):
        for lv, position, ex in self.nmcli_shells():
            for text in NMCLI_ACCEPTED:
                with self.subTest(level=lv.id, position=position, text=text):
                    self.assertIs(grading.grade(ex, text), True)

    def test_v7_17_nmcli_list_shell_rejects_other_nmcli_commands(self):
        for lv, position, ex in self.nmcli_shells():
            for text in NMCLI_REJECTED:
                with self.subTest(level=lv.id, position=position, text=text):
                    self.assertIs(grading.grade(ex, text), False)


class TestRealContentLoads(unittest.TestCase):
    def test_v7_real_content_loads(self):
        self.assertEqual(len(content.load_levels(REAL_CONTENT)), 15)

    def test_v7_validar_says_fifteen_levels(self):
        from cyberjogo import cli

        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
            code = cli.run(["--validar", "--conteudo", str(REAL_CONTENT)])
        self.assertEqual(code, 0)
        self.assertIn("Conteúdo válido: 15 níveis.", stdout.getvalue())


class TestFormats(unittest.TestCase):
    def test_v7_levels_one_two_and_five_are_case(self):
        for number in CASE_NUMBERS:
            with self.subTest(number=number):
                self.assertEqual(level(number).format, "case")

    def test_v7_tickets(self):
        for number in CASE_NUMBERS:
            with self.subTest(number=number):
                self.assertEqual(level(number).ticket, number)

    def test_v7_other_levels_stay_classic(self):
        for number in CLASSIC_NUMBERS:
            with self.subTest(number=number):
                lv = level(number)
                self.assertEqual(lv.format, "classic")
                self.assertEqual(lv.ticket, 0)
                self.assertIsNone(lv.guess)
                self.assertEqual(lv.hook, "")

    def test_v7_minutes_ranges(self):
        ranges = {1: (6, 12), 2: (6, 12), 5: (25, 45)}
        for number, (low, high) in ranges.items():
            with self.subTest(number=number):
                self.assertGreaterEqual(level(number).minutes, low)
                self.assertLessEqual(level(number).minutes, high)

    def test_v7_case_levels_have_hook_and_guess(self):
        for number in CASE_NUMBERS:
            with self.subTest(number=number):
                lv = level(number)
                self.assertTrue(lv.hook.strip())
                self.assertIsNotNone(lv.guess)


class TestUnchangedFields(unittest.TestCase):
    def test_v7_id_title_kind_and_roadmap(self):
        for number, expected in UNCHANGED.items():
            with self.subTest(number=number):
                lv = level(number)
                self.assertEqual(lv.world, 1)
                self.assertEqual(lv.number, number)
                self.assertEqual(lv.id, expected["id"])
                self.assertEqual(lv.title, expected["title"])
                self.assertEqual(lv.kind, expected["kind"])
                self.assertEqual(lv.roadmap, expected["roadmap"])

    def test_v7_links(self):
        for number, expected in UNCHANGED.items():
            with self.subTest(number=number):
                found = tuple((link.label, link.url) for link in level(number).links)
                self.assertEqual(found, expected["links"])

    def test_v7_cards(self):
        for number, expected in UNCHANGED.items():
            with self.subTest(number=number):
                found = tuple((card.title, sha(card.text)) for card in level(number).cards)
                self.assertEqual(found, expected["cards"])

    def test_v7_lesson_reference(self):
        for number in (1, 2):
            with self.subTest(number=number):
                self.assertEqual(sha(level(number).reference), UNCHANGED[number]["reference"])

    def test_v7_boss_tool_and_flag(self):
        boss = level(5).boss
        self.assertEqual(boss.tool, BOSS_TOOL)
        self.assertEqual(boss.flag, BOSS_FLAG)


class TestLevelOne(unittest.TestCase):
    def setUp(self):
        self.lv = level(1)

    def test_v7_hook_is_the_seized_laptop(self):
        hook = self.lv.hook.lower()
        self.assertIn("portátil", hook)
        self.assertIn("ligado", hook)
        self.assertIn("desbloqueado", hook)

    def test_v7_guess_teach_has_ram_and_volatile(self):
        self.assertIn("RAM", self.lv.guess.teach)
        self.assertIn("volátil", self.lv.guess.teach)

    def test_v7_guess_has_a_boxes_diagram_with_ram(self):
        diagram = self.lv.guess.diagram
        self.assertIsNotNone(diagram)
        self.assertEqual(diagram.kind, "boxes")
        self.assertIn("RAM", diagram.labels)

    def test_v7_six_to_eight_exercises_of_at_least_four_types(self):
        self.assertGreaterEqual(len(self.lv.exercises), 6)
        self.assertLessEqual(len(self.lv.exercises), 8)
        self.assertGreaterEqual(len({ex.type for ex in self.lv.exercises}), 4)

    def test_v7_choice_whose_right_option_is_ram(self):
        found = [ex for _, ex in of_type(self.lv, "choice") if "RAM" in correct_option(ex)]
        self.assertGreaterEqual(len(found), 1)

    def test_v7_choice_whose_right_option_is_encryption(self):
        found = [ex for _, ex in of_type(self.lv, "choice") if "cifr" in correct_option(ex).lower()]
        self.assertGreaterEqual(len(found), 1)

    def test_v7_order_keeps_the_boot_steps_with_a_chain(self):
        orders = [ex for _, ex in of_type(self.lv, "order") if ex.items == BOOT_STEPS]
        self.assertEqual(len(orders), 1)
        self.assertIsNotNone(orders[0].diagram)
        self.assertEqual(orders[0].diagram.kind, "chain")

    def test_v7_truefalse_about_firmware(self):
        found = [ex for _, ex in of_type(self.lv, "truefalse") if "firmware" in ex.prompt.lower()]
        self.assertGreaterEqual(len(found), 1)

    def test_v7_exercise_about_an_unknown_mac_in_the_router_log(self):
        found = [ex for ex in self.lv.exercises
                 if "router" in ex.prompt.lower() and "mac" in ex.prompt.lower()]
        self.assertGreaterEqual(len(found), 1)

    def test_v7_last_exercise_is_the_usb_stick(self):
        self.assertIn("pen USB", self.lv.exercises[-1].prompt)


class TestLevelOneMacMission(unittest.TestCase):
    def setUp(self):
        missions = [(p, ex) for p, ex in of_type(level(1), "mission") if ex.patterns]
        self.assertEqual(len(missions), 1, "o nível 1 devia ter exatamente uma missão com patterns")
        self.position, self.ex = missions[0]

    def test_v7_prompt_names_the_commands(self):
        self.assertIn("ip link", self.ex.prompt)
        self.assertIn("ipconfig /all", self.ex.prompt)

    def test_v7_prompt_says_the_paste_is_checked_locally_and_not_kept(self):
        prompt = self.ex.prompt.lower()
        self.assertIn("computador", prompt)
        self.assertIn("guardad", prompt)

    def test_v7_target_is_the_players_computer(self):
        self.assertIn("computador", self.ex.target.lower())

    def test_v7_has_a_hint(self):
        self.assertGreaterEqual(len(self.ex.hints), 1)

    def test_v7_accepts_real_mac_lines(self):
        for text in MAC_ACCEPTED:
            with self.subTest(text=text):
                self.assertIs(grading.grade(self.ex, text), True)

    def test_v7_rejects_what_is_not_a_mac_of_a_card(self):
        for text in MAC_REJECTED:
            with self.subTest(text=text):
                self.assertIs(grading.grade(self.ex, text), False)

    def test_v7_rejects_the_prompt_and_each_hint(self):
        for text in (self.ex.prompt,) + self.ex.hints:
            with self.subTest(text=text[:40]):
                self.assertIs(grading.grade(self.ex, text), False)

    def test_v7_solution_file(self):
        path = SOLUTIONS / f"m01-n001-ex{self.position:02d}.txt"
        self.assertTrue(path.is_file(), path)
        self.assertIs(grading.grade(self.ex, path.read_text(encoding="utf-8")), True)

    def test_v7_teach_or_explanation_mentions_mac_spoofing(self):
        self.assertIn("spoofing", f"{self.ex.teach}\n{self.ex.explanation}".lower())


class TestLevelTwo(unittest.TestCase):
    def setUp(self):
        self.lv = level(2)

    def test_v7_has_a_teaser(self):
        self.assertTrue(self.lv.teaser.strip())

    def test_v7_17_seven_or_eight_exercises_of_at_least_four_types(self):
        # V7.17 muda o intervalo de V7.14 (6 a 8) para 7 ou 8.
        self.assertIn(len(self.lv.exercises), (7, 8))
        self.assertGreaterEqual(len({ex.type for ex in self.lv.exercises}), 4)

    def test_v7_has_a_shell_that_expects_an_answer(self):
        found = [ex for _, ex in of_type(self.lv, "shell") if ex.expect == "answer"]
        self.assertGreaterEqual(len(found), 1)

    def test_v7_bars_diagram_of_the_ranges(self):
        bars = [d for d in diagrams_of(self.lv) if d.kind == "bars"]
        self.assertGreaterEqual(len(bars), 1)
        matching = [d for d in bars if d.labels == ("NFC", "Bluetooth", "WiFi")]
        self.assertGreaterEqual(len(matching), 1)
        for diagram in matching:
            values = diagram.values
            self.assertTrue(all(a < b for a, b in zip(values, values[1:])), values)

    def test_v7_order_of_the_ranges_is_kept(self):
        found = [ex for _, ex in of_type(self.lv, "order") if ex.items == ("NFC", "Bluetooth", "WiFi")]
        self.assertEqual(len(found), 1)


class TestLevelFive(unittest.TestCase):
    def setUp(self):
        self.lv = level(5)

    def test_v7_has_an_emblem(self):
        self.assertGreaterEqual(len(self.lv.boss.emblem), 2)

    def test_v7_hook_or_guess_mentions_the_owners_authorisation(self):
        guess = self.lv.guess
        text = "\n".join([self.lv.hook, guess.prompt, guess.teach, *guess.consequences]).lower()
        self.assertIn("autoriza", text)

    def test_v7_eight_to_twelve_exercises(self):
        self.assertGreaterEqual(len(self.lv.exercises), 8)
        self.assertLessEqual(len(self.lv.exercises), 12)

    def test_v7_has_a_shell(self):
        self.assertGreaterEqual(len(of_type(self.lv, "shell")), 1)

    def test_v7_topics_of_the_old_questions_are_kept(self):
        text = "\n".join(exercise_text(ex) for ex in self.lv.exercises if ex.type != "code")
        for topic, keys in BOSS5_TOPICS.items():
            with self.subTest(topic=topic):
                self.assertTrue(any(key in text for key in keys), keys)

    def test_v7_code_is_last_and_only(self):
        codes = of_type(self.lv, "code")
        self.assertEqual(len(codes), 1)
        self.assertEqual(codes[0][0], len(self.lv.exercises))

    def test_v7_code_exercise_is_unchanged(self):
        ex = self.lv.exercises[-1]
        self.assertEqual(ex.function, "connection_type")
        self.assertEqual(ex.starter, CONNECTION_TYPE_STARTER)
        self.assertEqual(ex.hints, CONNECTION_TYPE_HINTS)
        self.assertEqual(len(ex.checks), 11)
        found = tuple((check.name, tuple(check.args), check.expected) for check in ex.checks)
        self.assertEqual(found, CONNECTION_TYPE_CHECKS)

    def test_v7_code_solution_file_has_its_position(self):
        path = SOLUTIONS / f"m01-n005-ex{len(self.lv.exercises):02d}.py"
        self.assertTrue(path.is_file(), path)


class TestSliceShells(unittest.TestCase):
    def slice_exercises(self) -> list:
        return [ex for number in CASE_NUMBERS for ex in level(number).exercises]

    def test_v7_a_shell_expects_a_command_already_used_in_the_slice(self):
        exercises = self.slice_exercises()
        candidates = [
            (index, ex) for index, ex in enumerate(exercises)
            if ex.type == "shell" and ex.expect == "command" and ex in level(2).exercises + level(5).exercises
        ]
        self.assertGreaterEqual(len(candidates), 1, "os níveis 2 e 5 deviam ter um shell com expect = command")
        used = []
        for index, ex in candidates:
            earlier = exercises[:index]
            seen = "\n".join(
                [e.prompt for e in earlier]
                + [hint for e in earlier for hint in e.hints]
                + [command.input for e in earlier for command in e.commands]
                + [command.input for command in ex.commands]
            )
            command = " ".join(ex.answers[0].split())
            if command and command in " ".join(seen.split()):
                used.append(command)
        self.assertGreaterEqual(len(used), 1, "nenhum shell pede um comando já usado antes na fatia")

    def test_v7_shells_are_not_practical_and_have_no_solution_file(self):
        for number in CASE_NUMBERS:
            lv = level(number)
            for position, _ex in of_type(lv, "shell"):
                with self.subTest(level=lv.id, position=position):
                    for suffix in (".py", ".txt"):
                        self.assertFalse((SOLUTIONS / f"{lv.id}-ex{position:02d}{suffix}").exists())


if __name__ == "__main__":
    unittest.main()
