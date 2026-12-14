# Pendentes da fase 2

Problemas em aberto no fim da ronda de correções (texto original das avaliações, em inglês).

## Lista do orquestrador

- RESOLVIDO na terceira ronda de correções (v6), decisão do utilizador: ritmo dos níveis 7 e 13. O byte_to_hex passou do nível 7 para o nível 9 (último exercício, com um cartão novo sobre //, % e indexação; solução em solucoes/m01-n009-ex07.py) e o enunciado do is_valid_ipv4 do nível 13 foi encurtado (no máximo 120 palavras e 4 exemplos; checks, pistas e explicação iguais). Para o nível 9 ficar com 2 práticos, saiu a missão de confirmação (o processo com mais CPU); o convite ficou numa frase da explicação do último truefalse, com top -o cpu para o macOS. As durações continuam estimadas, não medidas com um jogador. Original: MAJOR (pacing, estimated not measured): levels 7 and 13 probably take 20 to 45 minutes against the 10 to 15 minute target. Level 7 has two new code exercises (is_hex_text, byte_to_hex with 12 checks); level 13 ends with is_valid_ipv4 (21 checks, long prompt). Suggested: move byte_to_hex out of level 7 (to level 6 or 9), shorten the level 13 prompt, or show an estimated duration per level.
- RESOLVIDO na revisão da ronda v6: o realce num nível bloqueado passou a ver-se no mapa, e o enunciado do byte_to_hex (nível 9) ficou autónomo (exemplos de //, % e indexação, sem remeter para os cartões). O enunciado do is_valid_ipv4 voltou a dizer que as partes com zeros à esquerda não são testadas.
- Em aberto: os checks do is_hex_text (nível 7) deixam passar uma solução com int(text, 16) que só exclui o 'x' (aceita '+1f', '1_f', ' 1f', '1f\n'); juntar esses checks obriga a subir o limite de 8 checks.
- Em aberto: no mapa, home, end, pageup e pagedown podem deixar nenhuma linha realçada.
- Em aberto (estimado, não medido): o nível 9 leva agora cerca de 20 a 33 minutos, e os níveis 4, 6, 9, 13 e 14 devem passar do alvo de 10 a 15 minutos.
- Content, check gaps that let wrong code earn full marks (all reproduced by the reviewer): is_valid_ipv4 (level 13) lacks 255.255.255.255, 0.0.0.0, '-0.1.2.3', tab and carriage-return cases; is_hex_text (level 7) lacks ' 1f', '1f ', '1f\n', '+1f', '1_f'; normalise_mac (level 10) lacks leading and trailing space cases; is_wireless (level 4) and connection_type (level 5) accept a substring test on one long text (add 'fi' and 'net' cases).
- Content, pedagogy: split, replace, len (level 10 boss) and split, int() (level 13) are introduced only in optional hints, not in a card or prompt. Hints in level 6 (count_ones hint 2) and level 7 (is_hex_text hints 2 and 3) describe the whole solution, against COD-05.
- Content, facts (minor): level 3 and level 5 say updates fix ChoiceJacking without noting that some Android manufacturers lagged; levels 13 and 14 say the router's address is the public one, which is not true under CGNAT; DHCP is described but never named in levels 13 and 14; level 12 mentions Google Slides in an explanation but not in the card and omits LibreOffice.
- Content, short answers reject reasonable variants: 'journalctl -xe', 'journalctl -f' (level 11); 'nslookup google.com', 'dig +short example.com' (level 14); 'comando hostname' (level 9); several Portuguese MFA phrasings (level 12); 'o MAC address', 'mac-address' (level 1); '1,024' (level 6). Suggested: say '(só o nome do comando)' in the prompts, or a general rule ignoring a leading article and trailing arguments.
- Content, missions: the level 11 free-space pattern needs 6 or more digits, so a nearly full disk is rejected; the level 9 platform mission rejects systems other than Windows, Linux and macOS.
- Content, world boss (level 15) uses nothing from level 4 and level 7 only indirectly.
- RESOLVIDO na terceira ronda de correções (v6), decisão do utilizador: as setas do mapa param nos níveis bloqueados e enter mostra o aviso 'Bloqueado' (secção 9.2 da especificação). Original: Decision needed: the 'Bloqueado' notice on the map cannot be reached with the keyboard alone, because Textual's arrows skip disabled options. Either let the arrows stop on locked levels or accept the legend as enough. Recorded in the spec as open.
- RESOLVIDO na terceira ronda de correções (v6), decisão do utilizador: sair do exercício ou do jogo põe o evento de cancelamento e o runner termina o processo do jogador (secções 4 e 9.4 da especificação). Original: Decision needed: quitting the game while player code is still running keeps the terminal busy until the exercise timeout (5 s by default, up to 60 s). Measured by the test audit; unspecified. Suggested: terminate the child process when the screen is left.
- Test holes (small): no test distinguishes casefold from lower in grading.normalise; no test covers loot duplication when an id is already in the inventory but first_passed_at is null (hand-edited state only).
- Mildly code-fitted assertions in tests/test_ui_fase2.py (lines about 'Objetivo: 1 níveis' and the word 'pausa'): harmless, could be removed or tied to the spec.
- UI minor items from the playability evaluation: inventory lines lose their hanging indent; no key to reread theory cards during exercises or after resuming; the world boss statement needs about twelve PgDn at 80x24 and the tutor comment is a single-line input; the save-failure toast is nine lines and repeats; a long --estado path is cut with an ellipsis on the zone boss result; the map cursor does not land on the level marked 'a meio' when a replay is in progress; the third star slot is always shown although spaced review does not exist yet.
- UI minor: after a failed validation on the level 14 mission at 80x24 the statement scrolls by one line; the level 9 title was shortened after the UI agent's check, so the #where wrap it reported should be rechecked.
- CLI: `--validar` accepts a world with a missing level number (reports 14 valid levels), which would silently shift zones and bosses; argparse help and errors are in English; the reason inside the new unreadable-file ContentError is the operating system's English text.
- README says 'cerca de 1500 testes, perto de 7 minutos'; the suite now has 1703 tests and takes about 10 minutes (586 s). It is close to the 600 s foreground limit, so run it in the background or by module.
- Not verified on real machines: Windows and macOS output for the missions of levels 9, 11 and 14; 'top -o cpu' on macOS; manage-bde, lsblk -f and fdesetup outputs quoted in level 15; df -h Gi/Mi units on macOS; a real bracketed paste in a terminal; a state folder without write permission (the session runs as root); liveness of the 31 external links (the proxy blocked them); Python 3.11 (only 3.13 was run).
- docs/pendentes-fase2.md was not updated in this round (no agent owned it); it should be brought in line with this list. Nothing was committed: all changes are uncommitted in the working tree of branch claude/fase-2.

## Avaliação de jogabilidade

```json
{
 "how_tested": "Nothing in the repository was modified: `git status` and `git diff` hashes were identical before and after, and the code I tested (a copy of cyberjogo/ and conteudo/ taken at 11:36 UTC) was still byte-identical to the repository at the end. I did not run the unittest suite. Everything I wrote is under /tmp/claude-0/s/824332470104/scratchpad/wf/play-r2/b/ (older files directly in play-r2/ are from an earlier run, not mine).\n\nHow I played:\n- Drove the real GameApp with Textual's pilot (run_test, key presses, temporary state files) through drv.py and scenario scripts s1_full.py, s2a.py, s2b.py, s2c.py, s3.py and s4.py. Each screen's text and footer bindings were dumped to log-*.txt.\n- Exported about 1100 SVG screenshots, converted them to PNG with Playwright/Chromium and looked at contact sheets (sheets/*.png) at 80x24 and 100x30, plus 60x15.\n- s1: all 15 levels answered well at both sizes, covering the map, inventory, weekly screen, every card, question and result, both zone bosses, the world boss delivery (first F5 warns, second delivers) and reopening it to save a grade and comment.\n- s2a (80x24): Enter on a locked level, Ctrl+C, stray keys; previous-card key; Enter with no option, empty and blank short answers, malformed order input; lesson failed at 2/6, quit mid-lesson, resumed in a new app instance, then 5/6, a perfect replay, a 0 XP replay and a failed replay; opening another level while one is in progress; weekly goal bounds and pause.\n- s2b (80x24): the first code exercise with 19 broken solutions (untouched skeleton, syntax error, wrong result, print instead of return, NameError, wrong arity, missing or non-callable function, empty file, mixed tabs, input(), sys.exit in the function and at import, infinite loop in the function and at import, 5 MB of output, wrong type, recursion, non-UTF-8 file), all hints, deleted file with F5 and F4, no editor and invalid editor, skip once and twice, typical beginner mistakes on the second exercise, then correct solutions.\n- s2c (80x24): zone boss failed at 7/11 then passed; long test reports followed by hints; all three missions with empty, wrong, typed and pasted text (a real Paste event with prompt and command lines); beginner solutions for normalise_mac and is_valid_ipv4; world boss with Esc, the unanswered-file warning, delivery after editing the file, long grade and comment; then the clock moved 1, 2 and 5 weeks ahead.\n- s3: a partly finished game with the clock moved 1, 2, 3, 4 and 9 weeks ahead; seven kinds of damaged state file; state path replaced by a folder mid-lesson, then the whole state folder deleted mid-lesson; 60x15, 40x10 and 120x40.\n- s4: Esc and F8 while player code was stuck in an infinite loop (checked with pgrep that the child process was gone within 6 s), Ctrl+Q mid-lesson and resume.\n- pty_run.py: the real `python -m cyberjogo` in a pseudo-terminal: first paint in 0.28 s, resume of a lesson in progress, F4 launching a fake editor through CYBERJOGO_EDITOR, F5 passing, Ctrl+C notice, q exiting with status 0.\n- matrix.py: about 190 answer variants fed to the real grading and runner functions (mission pastes in Windows, macOS, Linux and WSL formats, short-answer spellings, order formats, alternative code solutions).\n- CLI: --validar, missing and empty content folder, broken TOML, invalid answer index, unknown exercise type, a missing level file, --estado pointing at a folder and at an uncreatable path.\n- Content: read all 15 TOML levels in full for factual accuracy and pt-PT, and scanned for em dashes and Brazilian forms. Time per level is an estimate from word counts at 170 words per minute plus my own guess of practical time (pace.py); it was not measured with a person.\n\nNot tested: a state folder without write permission (the session runs as root), and whether the external links resolve.\n\nOn the verdict: the game is clear, robust and playable end to end, and every major finding of the previous playability round that I rechecked is fixed. I call it good with one item I would still fix before closing the phase: the length of levels 7 and 13.",
 "verdict": "good",
 "findings": [
  {
   "severity": "major",
   "area": "Pacing (levels 7 and 13)",
   "description": "Estimated, not measured. Reading and answering the non-practical parts takes 4 to 10 minutes in every lesson, so levels 1, 2, 3, 8 and 12 land at or under the 10 to 15 minute target. Level 7 has two code exercises that each bring something new (is_hex_text with 8 tests, byte_to_hex with 12 tests using //, % and indexing): for a learner with little Python I estimate 26 to 46 minutes. Level 13 ends with is_valid_ipv4 (21 tests, a prompt that needs two PgDn presses at 80x24): about 21 to 36 minutes. Both are two to three times the target that motivated the split into 15 levels. Quit and resume works well, which softens this, but the learner cannot tell beforehand that these two lessons are long.",
   "suggestion": "Move byte_to_hex out of level 7 (to level 9, which has no code, or make it optional), and trim the level 13 test list to the cases the prompt lists. Alternatively show an estimated duration per level on the map or the first card so the learner can pick a level that fits the session."
  },
  {
   "severity": "minor",
   "area": "Difficulty curve (boss of level 10)",
   "description": "The curve is otherwise well stepped: a one-line sum in level 4, if/in in the level 5 boss, the first for loop in level 6, character validation in level 7. The level 10 boss then needs split, replace and len, which no lesson has used; the prompt itself says the hints cover 'the text methods that are missing'. A natural beginner solution passed 12 of 17 tests, then 15 of 17, and only the third hint points to the last two cases. So new Python is first met inside a boss, behind F2.",
   "suggestion": "Introduce split, replace and len before the boss, for example in one short exercise in level 7 or 9, or name them in the boss's theory card instead of only in the hints."
  },
  {
   "severity": "minor",
   "area": "Short-answer matching",
   "description": "Reproduced with the grading function. Reasonable answers are marked wrong: 'o MAC address' and 'mac-address' (level 1), 'journalctl -xe' and 'journalctl -f' (level 11), 'nslookup google.com' and 'dig +short example.com' (level 14), 'autenticação em dois passos', 'autenticação multi fator' and 'two factor' (level 12), '1,024' (level 6). Since lessons have 6 to 8 exercises, one such false negative costs the second star, and the feedback then shows the learner an answer that means the same as theirs.",
   "suggestion": "Add a general rule instead of longer lists: ignore a leading article (o, a, os, as, um, uma), and for command answers accept the listed command followed by any arguments. Add the few missing synonyms."
  },
  {
   "severity": "minor",
   "area": "Rewards display",
   "description": "Every lesson shows three star slots on the map (★★☆) and every result screen repeats that the third star comes from spaced review, which is not available yet. A lesson answered perfectly therefore always looks incomplete, twelve times over, for something the learner cannot act on. Separately, a whole World 1 (800 XP) does not reach the first rank change at 1500 XP, so the rank line never changes during the first 15 levels.",
   "suggestion": "Until review exists, draw two slots (or dim the third) and say it once, for example in the map legend. The rank threshold follows the requirements; just be aware the rank gives no feedback during World 1."
  },
  {
   "severity": "minor",
   "area": "Inventory layout",
   "description": "Reproduced at 80x24 and 100x30: in the inventory, wrapped lines of reference cards and links return to column 0, so the indentation that separates levels and cards is lost and the list is hard to scan. The lesson result screen shows the same card with a correct hanging indent.",
   "suggestion": "Render the inventory with the same hanging-indent text used on the result screen."
  },
  {
   "severity": "minor",
   "area": "Theory during exercises",
   "description": "Once the questions start there is no key to look back at the theory cards, and a resumed lesson skips them (the screen does say it is resuming). The reference card is only granted after passing. A learner who comes back days later to a lesson in progress has to answer from memory or abandon the attempt to reread.",
   "suggestion": "Add a key on question screens that shows the lesson's cards (read only) and returns to the same question."
  },
  {
   "severity": "minor",
   "area": "World boss screen",
   "description": "At 80x24 the statement is 115 lines beyond the first view (about twelve PgDn presses). The tutor's comment is a single-line input: 120 characters scroll sideways out of view while typing, and a real comment will be several sentences.",
   "suggestion": "Open the screen with a short summary and say that the full statement is in the delivery file (F4). Use a multi-line box for the comment, or let the learner paste it."
  },
  {
   "severity": "minor",
   "area": "Save-failure notice",
   "description": "Reproduced by replacing the state path with a folder mid-lesson. The game keeps running and the map shows a clear line, which is right. But every failed save also raises a nine-line toast; two of them covered the right half of the 80x24 map, on top of the line that already says the same.",
   "suggestion": "Keep the toast to one short line (for example 'Progresso não gravado: vê o aviso no mapa') and show it once until a save succeeds."
  },
  {
   "severity": "minor",
   "area": "Long paths on the zone boss result",
   "description": "Reproduced at 80x24: the line 'Os teus scripts estão em <path>' is cut with an ellipsis when the path is longer than the line (here '.../state-full-80x24/t…'), so the folder cannot be read. With the default ~/.cyberjogo path it fits; it only happens with a long --estado path.",
   "suggestion": "Let that line wrap like the file path on the code exercise screen."
  },
  {
   "severity": "minor",
   "area": "Small items",
   "description": "(1) With a replayed level in progress, the map cursor lands on the next unfinished level, not on the one marked 'a meio', so resuming needs an extra arrow key. (2) `--validar` accepted a content folder with level 3 missing ('Conteúdo válido: 14 níveis'), which would shift zones and bosses silently. (3) A function returning 1.0 for 1, or 1/0 for True/False, passes the code tests; harmless, but the level 4 explanation says the tests distinguish None from False, which is true only for None. (4) `--help` and argument errors are in English (argparse defaults).",
   "suggestion": "(1) Prefer the in-progress level for the initial cursor. (2) Have the validator reject gaps in level numbering within a world. (3) No change needed, or compare types as well as values. (4) Optional: translate the argparse headings."
  }
 ],
 "strengths": [
  "It is clear what to do next on every screen I visited: the footer lists only the keys that apply, a hint line above it changes with the situation (for example 'Escolhe primeiro uma opção com as setas', 'Cola primeiro o resultado na caixa', 'PgDn: mais texto'), and the map cursor lands on the next level to play.",
  "The previous round's major findings that I rechecked are fixed: mission errors and the allowed-target line are now visible at 80x24, the test report shows the call, the expected and the obtained value plus the line number for exceptions, the world boss counts for the whole weekly goal, finished games pause automatically, and wording is 'não cumprida' with no repair nagging.",
  "Player code is handled robustly: all 19 broken solutions produced a clear pt-PT message, infinite loops were cut at 5 seconds with a useful note, leaving or skipping while code was running did not hang and left no stray process, a deleted file was recreated, and F5 can be retried without penalty.",
  "Feedback teaches: a wrong answer shows what was answered, the right answer and a short explanation; a failed lesson lists the missed questions, says how many more were needed and still shows the links; hints are graded and never give the solution.",
  "Rewards are calm and informative: stars follow first-try accuracy, a replay shows 0 XP with the reason, a failed replay takes nothing away, the boss bonus is explained, nothing is random, and idle weeks are listed neutrally.",
  "Quit and resume works in every variant tried (Esc, Ctrl+Q, new app instance, mid code exercise): the map shows 'a meio', the lesson resumes on the right question with the missed set intact, and opening another level first warns that the session would be lost.",
  "The real terminal run worked end to end: first paint in 0.28 s, F4 launched the configured editor and returned, F5 passed, Ctrl+C explained how to quit, q exited with status 0.",
  "Error handling is solid: seven kinds of damaged state file were set aside with a warning, a failed save and a deleted state folder did not crash the game, and CLI errors name the file and the field.",
  "Missions accept real output from Windows, macOS, Linux and WSL, including pastes with the prompt and command lines, and reject loopback, netmask, IPv6 and link-local lines. Every mission states its allowed target and stays on the learner's own machine.",
  "I found no factual errors in the 15 levels, including the checkable details (private ranges, unit arithmetic, CompTIA steps, ChoiceJacking, platform and df behaviour, BitLocker, LUKS and FileVault commands). The text is consistent pt-PT with English technical terms, no em dashes and no Brazilian forms.",
  "Layout holds at 80x24 and 100x30: only four theory cards need scrolling at 80x24 and none at 100x30, and the game stays usable at 60x15."
 ]
}
```

## Auditoria dos testes

```json
{
 "suite_passed": true,
 "suite_result": "Real repository (/home/user/cybergame, branch claude/fase-2, working tree as found), command `/home/user/cybergame/.venv/bin/python -B -m unittest`:\n\nRan 1703 tests in 586.578s\n\nOK (skipped=2)\n\nNo failures, no errors. The 2 skips are permission tests that only run as a non-root user (tests/test_cli.py test_prg04_folder_without_write_permission_is_a_problem and tests/test_content.py test_cnt03_file_with_read_permission_removed_is_a_content_error); both cases are also covered by tests that simulate the failure (os.access replaced, open() made to fail). The run took about 10 minutes partly because I was running other things at the same time; the three UI modules are the slow part. The audit copy at /tmp/claude-0/s/824332470104/scratchpad/wf/audit-r2 was byte-identical to the repository at the end of the audit (diff -rq empty), and its unmutated suite also passed.",
 "failures": [],
 "mutants": [
  {
   "file": "cyberjogo/grading.py",
   "mutation": "G1 stars: score >= TWO_STAR_RATIO changed to >",
   "caught": true
  },
  {
   "file": "cyberjogo/grading.py",
   "mutation": "G2 stars: score >= PASS_RATIO changed to >",
   "caught": true
  },
  {
   "file": "cyberjogo/grading.py",
   "mutation": "G3 mission: all(patterns) changed to any(patterns)",
   "caught": true
  },
  {
   "file": "cyberjogo/grading.py",
   "mutation": "G4 mission: dropped the 'blank text is always wrong' check",
   "caught": true
  },
  {
   "file": "cyberjogo/grading.py",
   "mutation": "G5 parse_order: len(shown) <= 9 changed to <= 10. Survived the full suite, but it is an EQUIVALENT mutant: 10 single digits can never be a permutation of 1..10, so behaviour does not change. Not a hole.",
   "caught": false
  },
  {
   "file": "cyberjogo/grading.py",
   "mutation": "G6 mission: re.MULTILINE flag removed",
   "caught": true
  },
  {
   "file": "cyberjogo/grading.py",
   "mutation": "G7 normalise: final punctuation/space removal done once instead of repeatedly",
   "caught": true
  },
  {
   "file": "cyberjogo/grading.py",
   "mutation": "G8 parse_order: len(shown) <= 9 changed to < 9 (compact form refused for 9 items)",
   "caught": true
  },
  {
   "file": "cyberjogo/grading.py",
   "mutation": "G9 normalise: text.casefold() changed to text.lower(). SURVIVED the full suite: no test uses a text where casefold and lower differ (for example 'ß' vs 'ss', final sigma). Small real hole; the spec names casefold explicitly.",
   "caught": false
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "P1 get_session: dropped the no-duplicates check on queue/missed",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "P2 save_session: missed stored unsorted",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "P3 load validation: best_stars upper bound 3 changed to 2",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "P4 is_unlocked: index == 0 changed to index <= 1 (second level always open)",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "P5 migrate: inventory.cards sorted by id only instead of by first_passed_at then id (survived in the previous round; now caught, 65 failing tests)",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "P6 load: corrupted file deleted instead of renamed aside",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "P7 all_done: empty level list counts as done",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "P8 load validation: dropped best_score <= 1",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "X22 load: a version 1 file is rewritten on disk during load",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "C1 timeout: <= 60 changed to < 60",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "C2 duplicate code function in a level: count > 1 changed to > 2",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "C3 mission coherence: only 'patterns and confirm' is an error (neither is accepted)",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "C4 flag: fullmatch changed to match",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "C5 dropped 'world boss must be the last level of its world'",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "C6 function name: keyword check dropped",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "C7 reference of a lesson may be blank",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "C8 kind vs number: only 'lesson on a multiple of 5' is an error (boss on a non-multiple accepted)",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "X15 level id: fullmatch changed to match",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "X21 dropped the duplicate level number check",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "R1 timeout shifted: subprocess timeout = exercise.timeout + 4 (timeout effectively ignored within the allowed bound)",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "R2 tuple-to-list conversion no longer recurses into dict values",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "R3 read_report: number of results == checks changed to >=",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "R4 player file executed with __name__ == '__main__' instead of 'jogador'",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "R5 line validation: bool accepted and line >= 0 instead of >= 1",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "R6 child stdin no longer DEVNULL (inherits the game's stdin)",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "R7 exception line: first player frame instead of the deepest one",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "R8 child ends with sys.exit instead of os._exit (leftover threads/atexit delay the result)",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "R9 check catches Exception instead of BaseException (SystemExit inside the function)",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "R10 ensure_file overwrites an existing player file",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "R11 child stderr no longer discarded",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "X18 CheckResult.call not cut to REPR_LIMIT",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "X19 temporary folder created with mkdtemp and never removed",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "X20 comparison 'got == expected' extended with 'got is True and expected == 1'. Survived, but EQUIVALENT: True == 1 already holds in Python, so nothing changes. Not a hole (side note: by the spec's '==' rule a function returning 1 passes a check that expects true, and vice versa).",
   "caught": false
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "W1 rank: xp >= threshold changed to >",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "W2 lesson_xp: max(0, ...) dropped (negative XP when repeating with fewer stars)",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "W3 zone boss first-try bonus: attempts == 0 changed to <= 1",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "W4 _grant: 'if level_id not in owned' replaced by always appending. SURVIVED the full suite. Near-equivalent: _grant is only called when first_time is true, so a duplicate can only appear from an inconsistent hand-edited state (id already in the inventory while first_passed_at is null). No test covers that state.",
   "caught": false
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "W5 record_world_boss later call also overwrites delivered_at",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "W6 week counted even when the attempt does not pass",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "W7 record_lesson: type check on earned_stars dropped (1.0, True accepted)",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "W8 first world boss delivery no longer sets active_title",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "X3 _pay: ledger entry written with 0 XP (xp > 0 changed to >= 0; survived in the previous round, now caught)",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "X8 best_score no longer rounded to 4 places",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "X13 record_world_boss later call no longer updates last_played_at",
   "caught": true
  },
  {
   "file": "cyberjogo/weekly.py",
   "mutation": "K1 freeze earned after 5 met weeks instead of 4",
   "caught": true
  },
  {
   "file": "cyberjogo/weekly.py",
   "mutation": "K2 repair: done >= goal + 2 changed to >",
   "caught": true
  },
  {
   "file": "cyberjogo/weekly.py",
   "mutation": "K3 week close: pause_mark = paused (idle ignored)",
   "caught": true
  },
  {
   "file": "cyberjogo/weekly.py",
   "mutation": "K4 week close: boss_week not reset",
   "caught": true
  },
  {
   "file": "cyberjogo/weekly.py",
   "mutation": "K5 freezes not capped at 2",
   "caught": true
  },
  {
   "file": "cyberjogo/weekly.py",
   "mutation": "K6 status: repair_target shown even with streak 0",
   "caught": true
  },
  {
   "file": "cyberjogo/weekly.py",
   "mutation": "X6 add_level: active_weeks incremented for every level",
   "caught": true
  },
  {
   "file": "cyberjogo/weekly.py",
   "mutation": "X12 not-met week with repair pending: streak no longer reset",
   "caught": true
  },
  {
   "file": "cyberjogo/weekly.py",
   "mutation": "X16 set_idle(True) no longer sets pause_mark",
   "caught": true
  },
  {
   "file": "cyberjogo/delivery.py",
   "mutation": "D1 write_delivery overwrites an existing delivery file",
   "caught": true
  },
  {
   "file": "cyberjogo/workspace.py",
   "mutation": "D2 code_file: exNN numbered from 0 instead of 1",
   "caught": true
  },
  {
   "file": "cyberjogo/cli.py",
   "mutation": "L1 state_problem: os.access write check dropped",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/lesson.py",
   "mutation": "U1 zone boss pass: score >= PASS_RATIO changed to > (boss at exactly 70% fails)",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/lesson.py",
   "mutation": "U2 second skip of a code/mission exercise treated like the first (goes back to the queue)",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/lesson.py",
   "mutation": "U4 mission: a wrong paste counts as a miss",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/lesson.py",
   "mutation": "U5 explanation shown after a skip (COD-05)",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/lesson.py",
   "mutation": "U6 second F5 while checks are running starts another run",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/lesson.py",
   "mutation": "U7 check_action for hint/check/skip returns 'phase == question' instead of 'a practical exercise is open'. Survived, but EQUIVALENT for behaviour: action_hint, action_check and action_skip each re-check _practical() themselves, so F2/F5/F8 still do nothing on choice questions (and tests test_function_keys_do_nothing_on_a_choice_question / _on_a_card exist). Only the footer would show the keys. Not a hole.",
   "caught": false
  },
  {
   "file": "cyberjogo/ui/lesson.py",
   "mutation": "U8 hints: hints_shown may go one past len(hints)",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/lesson.py",
   "mutation": "U10 lesson end: sync_week() not called before the final save",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/app.py",
   "mutation": "U9 save_state catches only PermissionError instead of OSError",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/worldboss.py",
   "mutation": "B1 world boss: confirmation for an unanswered delivery file skipped",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/worldboss.py",
   "mutation": "B2 world boss: grade stored without strip()",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/worldboss.py",
   "mutation": "B3 world boss: delivery file compared with the template without strip()",
   "caught": true
  },
  {
   "file": "conteudo/mundo-01/nivel-010.toml",
   "mutation": "CM1 flag of boss 10 made equal to the flag of boss 5",
   "caught": true
  },
  {
   "file": "conteudo/mundo-01/nivel-014.toml",
   "mutation": "CM2 'dig' removed from the accepted answers of the nslookup question",
   "caught": true
  },
  {
   "file": "conteudo/mundo-01/nivel-006.toml",
   "mutation": "CM3 '1.024' removed from the accepted answers of the 1 KiB question",
   "caught": true
  },
  {
   "file": "conteudo/mundo-01/nivel-004.toml",
   "mutation": "CM4 roadmap changed from 'Python' to 'Fundamental IT Skills'",
   "caught": true
  },
  {
   "file": "conteudo/mundo-01/nivel-012.toml",
   "mutation": "CM5 '2SV' removed from the accepted answers of the MFA question",
   "caught": true
  },
  {
   "file": "conteudo/mundo-01/solucoes/m01-n003-ex08.py",
   "mutation": "CM6 orphan solution file from the old 10-level layout added to solucoes/",
   "caught": true
  }
 ],
 "tests_fitted_to_code": [
  "No test imports or asserts on a private helper (no `module._name` access, no use of runner._CHILD, lesson.py helper functions or internal attributes such as _note/_follow); constants are asserted against literals from the spec, not against the code's own constants. I read the runner, progress and rewards tests closely and sampled the UI and content tests by their asserted strings; I did not read all 16 700 lines of tests.",
  "tests/test_ui_fase2.py lines 2957 and 2969: assertNotIn(\"Objetivo: 1 níveis\", text) on the weekly screen. The label 'Objetivo:' is the implementation's wording, not the spec's; this negative assertion passes for any other wording. Harmless, because the regex checks next to it (GOAL_ONE_IN_PLURAL) do the real work, but that line on its own tests nothing specified.",
  "tests/test_ui_fase2.py lines 2392 and 2399: assertIn(\"pausa\", text.lower()) on the weekly screen. The spec only says the screen shows 'the state of the pause'; the word itself is the implementation's choice. Mild.",
  "tests/test_progress.py TestMigrateIgnoresExtraKeysV5: the tests treat `ledger` and `created_at` as version 1 keys that are kept (comment on V1_EXTRA_KEYS: 'a versão 1 só tem schema_version, created_at, xp, levels e ledger'). That matches the code and section 6.2, but not the literal v5 sentence, which lists `ledger` among the keys to ignore (see spec_violations). The tests follow the sensible reading; the spec text is what needs fixing."
 ],
 "spec_gaps": [
  "grading.normalise uses casefold (spec section 3): no test has a text where casefold and lower differ, so replacing casefold with lower survives the whole suite (mutant G9). One case such as normalise('STRASSE') == normalise('straße') would close it.",
  "Inventory lists 'without repetitions' / loot 'only what is new' (sections 6.1 and 7): not tested for a state where the id is already in the inventory but first_passed_at is null (mutant W4 survives). Only reachable with a hand-edited state file.",
  "Unspecified and untested, found while checking safety: quitting the game while the player's code is still running. F5 runs runner.run_checks in a Textual thread worker; Escape returns to the map at once (0.15 s) and the result is discarded as specified, but if the player then quits, the Python process does not exit until the child reaches its timeout. Measured with a 15 s exercise and an infinite loop: the interpreter exited 14.7 s after 'q'. It is bounded by exercise.timeout (5 s by default, 60 s at most by content rules) and the child is killed, so nothing hangs forever, but the terminal looks stuck for that long. Reproduction script: /tmp/claude-0/s/824332470104/scratchpad/wf/audit-tools/quit_during_check.py. The spec says nothing about it; worth a decision (for example terminating the child when the screen is left).",
  "GameApp.clock defaulting to datetime.now and the `python` argument of run_checks with a value other than sys.executable are only lightly exercised (one test passes python=sys.executable). Low risk."
 ],
 "spec_violations": [
  "No place found where the code contradicts the spec in the modules I read in full (grading, runner, rewards, weekly, progress, content, model, delivery, workspace, cli) or in the parts of ui/lesson.py, ui/app.py and ui/worldboss.py I read (skip, check, finish, save_state, sync_week, deliver). The UI screens were not read end to end.",
  "Spec inconsistency rather than a code fault (docs/especificacao-fase2.md, v5 block, 'Secção 6.2, migrate'): the text says that in a version 1 state only schema_version, xp and levels are read and that `ledger` is one of the extra keys to ignore. progress.migrate keeps `ledger` and `created_at` from the version 1 state, as the older section 6.2 text requires ('xp, levels, ledger e created_at ficam iguais') and as the invariant xp == sum of the ledger needs. Code and tests agree with each other; the v5 sentence should drop `ledger` from its list of extra keys and mention created_at. The document header also still says 'Versão 4' although it has a normative v5 block.",
  "Player code safety (step 4): nothing failed. Tried 34 player files against runner.run_checks with a 2 s timeout, each checked for status, elapsed time under timeout + 3, no leftover in the temp folder and the player file unchanged: infinite loop at import and inside the function (timeout at 2.00 s); a function that ignores SIGTERM/SIGINT and sleeps (2.00 s, child killed); sys.exit at import (error, SystemExit with line) and inside the function (failed, per check); os._exit at import and in the function, os.abort, a segfault via ctypes (all 'error', 0.03 s); KeyboardInterrupt, unbounded recursion, MemoryError; 200 MB to stdout plus 50 MB to stderr (passed in 0.37 s, nothing reached the game's output); a 50 million character return value and exception text (0.27 s and 0.07 s, cut to 200 characters); a 5 million character exception class name; __repr__/__eq__ that raise SystemExit/KeyboardInterrupt; a __repr__ that never returns (timeout); a self-referencing list; reading stdin (EOF at once); a non-daemon thread and an atexit handler that sleep 60 s (result at once); syntax error, NUL byte, non-UTF-8 bytes; json.dump or os._exit replaced by the player; all file descriptors closed; a grandchild process left running, with and without a loop; an `if __name__ == '__main__'` block with input() (not run); a directory or missing file as the player path. run_checks never raised and never exceeded the timeout.",
  "Separate process and writes (step 4): the player's file is only ever executed in a child started with subprocess.run (python -I -X utf8 -c), with stdin/stdout/stderr on DEVNULL and timeout=exercise.timeout; the game process never imports it. All filesystem writes in cyberjogo/ are: the state file and its .tmp and .corrompido-* siblings (progress.py), the state folder (cli.state_problem), trabalho/<level>/exNN_<function>.py (runner.ensure_file), entregas/<level>.md (delivery.write_delivery) and a tempfile.TemporaryDirectory that is removed before run_checks returns. Nothing writes anywhere else."
 ]
}
```

## Revisão do conteúdo

```json
{
 "how_checked": "Read all 15 level files and the 11 reference solutions under /home/user/cybergame/conteudo/mundo-01/, plus docs/requisitos.md (section 3, LIC/COD/MIS rules), README.md, docs/pendentes-fase2.md (previous review), cyberjogo/grading.py, the key bindings and skip logic in cyberjogo/ui/lesson.py and the report code in cyberjogo/runner.py (to confirm what level 4 says about F2/F4/F5/F8, the 'chamada feita' in the report and the skip rule). I did not modify the repository; the only file written is /tmp/claude-0/s/824332470104/scratchpad/wf/content-r2/check.py.\n\nExecuted with the project's own loader, grader and runner (check.py):\n- All 15 levels load.\n- Each of the 8 code exercises was run against its reference solution, 1 to 3 alternative correct solutions (sum, dict, str.count, regex fullmatch, string.hexdigits, format/hex, ipaddress) and 3 to 10 deliberately wrong ones. All references and correct alternatives pass. Wrong solutions that pass are listed in the findings.\n- The 3 pasted-mission patterns were run against 16, 9 and 35 sample outputs (platform.platform() for Windows 10/11, Linux, WSL2, macOS, Darwin; ip addr, old and new ifconfig, macOS ifconfig, ipconfig in English and Portuguese, loopback, netmask, gateway, DNS, 169.254, IPv6 lines). These samples are written from documentation and from this Linux machine, not captured on Windows or macOS.\n- Every short-answer exercise was tried with spelling variants.\n- Arithmetic recomputed by hand: 0x2a=42, 0x10=16, 0011 1100=3c, 1010 1111=af, 500 GB=465.66 GiB (466G rounded up by df -h), 2 GiB=2 147 483 648 bytes, 100 Mbit/s=12.5 MB/s, 10 GB at 100 Mbit/s=800 s, GiB/GB=7.4%, SHA-256=64 hex digits, 48 bits=6 bytes.\n- Word counts per level and searches for em dashes and Brazilian vocabulary (none found).\n\nWeb-checked (search only): ChoiceJacking (USENIX Security 2025, TU Graz; iOS 18.4 and Android 15 fixes; Samsung One UI 7 gap), CompTIA's troubleshooting steps, the Windows 11 platform.platform() bug (bpo-45382), macOS top default sort key (pid). Checked against the local roadmap clone: the 10 roadmap-derived links match the roadmap files exactly. Checked from my own knowledge of the primary documentation, not fetched: RFC 1918 ranges, RFC 3927 (169.254), systemd-resolved stub 127.0.0.53, journalctl -b, df -h units, manage-bde / lsblk -f / fdesetup output, net user / getent passwd / dscl, Thunderbolt PCIe/DMA, MAC randomisation defaults, Python int()/isdigit() behaviour (the last one also by running it).\n\nNot checked: link liveness. All 31 link hosts are refused by the session proxy (HTTP 403 on connect), so no link was opened.\n\nVerdict rationale: I found no wrong answer key, no question with two defensible answers and no order exercise with more than one right order. There is one factual overstatement (ChoiceJacking fix) and one simplification (NAT under CGNAT). 'needs_work' is for check gaps in four code exercises that let wrong code earn full marks, Python tools that the two hardest code exercises need but that only the optional hints introduce, and hints that spell out the solution in three exercises.",
 "verdict": "needs_work",
 "findings": [
  {
   "severity": "minor",
   "level": "m01-n003",
   "kind": "fact",
   "description": "The USB card and the reference say of ChoiceJacking 'as atualizações corrigem a falha', and the level 5 boss repeats 'mantém o sistema atualizado'. That holds for iOS 18.4 and for Google's Android 15 on Pixel, but press coverage of the paper reports that Samsung phones on One UI 7 did not ask for authentication even after the Android 15 update, and that rollout varies by manufacturer. A learner with such a phone is told an update makes them safe when it may not.",
   "suggestion": "Reword to 'as atualizações do iOS e do Android corrigem a falha, mas nem todos os fabricantes de Android a aplicaram logo: a tomada elétrica continua a ser a opção segura'. Apply the same wording in the level 3 reference and the level 5 explanation.",
   "source": "https://www.usenix.org/conference/usenixsecurity25/presentation/draschbacher and https://www.kaspersky.com/blog/data-theft-during-charging-choicejacking-protection/53497/"
  },
  {
   "severity": "minor",
   "level": "m01-n013",
   "kind": "fact",
   "description": "The NAT explanation says 'todos os dispositivos da tua casa aparecem na internet com o mesmo endereço: o que o operador deu ao router', and the level 14 mission explanation says 'Na internet apareces com outro, o que o operador deu ao router'. With carrier-grade NAT, common on mobile and some fixed connections, the address the operator gives the router is itself not public (100.64.0.0/10) and is translated again. The world boss asks the learner to say whether each address is private or public, so a learner who sees 100.x on the router will be confused.",
   "suggestion": "Add 'Alguns operadores fazem ainda um segundo NAT na rede deles (CGNAT): nesse caso o endereço do router também não é público'. One sentence in the level 13 explanation is enough.",
   "source": "RFC 6598 (shared address space 100.64.0.0/10 for CGN): https://www.rfc-editor.org/rfc/rfc6598"
  },
  {
   "severity": "minor",
   "level": "m01-n013",
   "kind": "exercise",
   "description": "is_valid_ipv4 has three check gaps, all confirmed by running wrong solutions that pass all 21 checks. (1) The only valid address with 255 has it in the last part, so a solution that uses '< 255' for the first three parts passes while rejecting 255.255.255.0. (2) A solution that blacklists '+', '_', space and newline and then calls int() passes, but accepts '-0.0.0.0', a tab ('\\t1.2.3.4') and a carriage return ('1.2.3.4\\r'), all ASCII and all excluded by the prompt ('só algarismos'). (3) There is no valid address with 0 in the first part.",
   "suggestion": "Add checks: [\"255.255.255.255\"] true, [\"0.0.0.0\"] true, [\"-0.1.2.3\"] false, [\"1.2.3.4\\r\"] false and [\"\\t1.2.3.4\"] false.",
   "source": "Executed: /tmp/claude-0/s/824332470104/scratchpad/wf/content-r2/check.py (W_254, W_int_nosign and W_tab passed)"
  },
  {
   "severity": "minor",
   "level": "m01-n007",
   "kind": "exercise",
   "description": "is_hex_text accepts four wrong solutions (confirmed by running them): try int(text, 16) with a guard for 'x' (accepts '+1f', ' 1f', '1_f'); text.strip() before validating (accepts ' 1f '); re.match with '$' (accepts '1f\\n'); and c.isdigit() or c in 'abcdef' (accepts non-ASCII digits). The prompt says every character must be a hexadecimal digit, and this is the pattern the level 10 boss builds on, where the same traps are checked.",
   "suggestion": "Add checks expected false for [\" 1f\"], [\"1f \"], [\"1f\\n\"], [\"+1f\"] and [\"1_f\"]. For isdigit, either add one non-ASCII digit check or keep the note that already exists in the level 10 explanation.",
   "source": "Executed: check.py (W_int_x, W_strip, W_re_match_dollar and W_isdigit passed)"
  },
  {
   "severity": "minor",
   "level": "m01-n010",
   "kind": "exercise",
   "description": "normalise_mac has no check with a space before or after an otherwise valid address, although the prompt says 'Nada pode vir antes nem depois dos seis grupos'. A solution that calls text.lstrip(' ') first passes all 17 checks (confirmed). Only the trailing newline is covered. The c.isdigit() solution also still passes; the explanation now mentions it as a curiosity, which I accept as a decision, but the prompt's '0 a 9' is not enforced.",
   "suggestion": "Add checks expected \"\" for [\" 00:1a:2b:3c:4d:5e\"] and [\"00:1a:2b:3c:4d:5e \"].",
   "source": "Executed: check.py (W_space_lead and W_isdigit passed)"
  },
  {
   "severity": "minor",
   "level": "m01-n004",
   "kind": "exercise",
   "description": "is_wireless (level 4) and connection_type (level 5 boss) accept a substring test on one long text, for example name != \"\" and name in \"wifi bluetooth nfc infravermelhos\". That solution says True for 'fi', 'blue' or 'i' (confirmed that it passes all checks in both exercises). The prompt recommends the in operator and level 7 later teaches that in also works on texts, so this is a likely beginner mistake that the game rewards with full marks.",
   "suggestion": "Add one check to each exercise with a fragment of a valid name, for example [\"fi\"] expected false in level 4 and [\"net\"] expected \"desconhecida\" in level 5. Mention in the level 4 explanation that in on a text looks for a piece of text, which is why the list is used.",
   "source": "Executed: check.py (W_substr_guard passed in m01-n004 and m01-n005)"
  },
  {
   "severity": "minor",
   "level": "m01-n010",
   "kind": "pedagogy",
   "description": "The two hardest code exercises need Python tools that no card and no prompt introduces. In the level 10 boss, replace and split appear only in hint 2; the prompt says 'as pistas falam dos métodos de texto que faltam'. In level 13, split appears only in hint 1 and int() only in hint 3, while the prompt names neither. Level 4 promised 'O resto aparece um degrau de cada vez', and levels 6 and 7 do introduce for, lower, in, // and % in the prompt itself. A learner who does not press F2 has no way to find split.",
   "suggestion": "Introduce them in the prompts the same way levels 6 and 7 do, with one example each and no solution: '\"a-b\".replace(\"-\", \":\") dá \"a:b\"', '\"a:b\".split(\":\") dá [\"a\", \"b\"]' in level 10, and in level 13 a reminder of split plus 'int(\"12\") dá o número 12'. Add split, replace, len and int to the reference of the level that first uses them.",
   "source": "docs/requisitos.md LIC-01 and section 3; conteudo/mundo-01/nivel-004.toml card 3"
  },
  {
   "severity": "minor",
   "level": "m01-n006",
   "kind": "exercise",
   "description": "Some hints describe the whole solution in words, against the level 4 card's own promise 'F2 dá uma pista (nunca a solução)'. Level 6 count_ones hint 2 gives the full algorithm (loop over bits, if the character equals \"1\", add 1 to the variable). Level 7 is_hex_text hints 2 and 3 together give the digit string, the lower call, the loop, the early return False and the final return True. Level 4 total_ports hint 2 gives the one-line answer, which is acceptable for a warm-up but should not be the model for the others.",
   "suggestion": "Turn the last step of each hint into a question, as byte_to_hex and is_valid_ipv4 already do. Level 6 hint 2: 'Dentro do ciclo, que pergunta fazes a cada carácter, e o que fazes à tua variável quando a resposta é sim?'. Level 7 hint 3: 'Quantos caracteres errados chegam para a resposta ser False? E em que sítio da função já podes ter a certeza de que é True?'.",
   "source": "docs/requisitos.md COD-05"
  },
  {
   "severity": "minor",
   "level": "m01-n007",
   "kind": "pedagogy",
   "description": "Levels 7 and 13 probably exceed the 10 to 15 minute target. Level 7 has 3 cards (320 words), 5 questions and two code exercises (8 and 12 checks), the second needing integer division, remainder and indexing for the first time. Level 13 has 2 cards, 5 questions and a code exercise with 21 checks and a 180-word prompt. My estimate is 20 to 25 minutes each for the beginner the game is aimed at. This is an estimate from word counts and exercise type, not a measurement.",
   "suggestion": "In level 7, keep is_hex_text (the boss depends on it) and move byte_to_hex to level 6 in place of or after count_ones, or make it the only code exercise of a short level. In level 13, shorten the list of examples in the prompt to four and leave the rest to the report, which now shows the call made.",
   "source": "docs/requisitos.md section 3 (lesson: 10 to 15 minutes)"
  },
  {
   "severity": "minor",
   "level": "m01-n011",
   "kind": "exercise",
   "description": "Short answers that ask for a command reject reasonable full commands. Level 11 accepts 'journalctl' and 'journalctl -b' but rejects 'journalctl -xe' and 'journalctl -f'. Level 14 accepts 'nslookup example.com' but rejects 'nslookup google.com' and 'dig +short example.com'. Level 9 rejects 'comando hostname'. Level 12 rejects 'autenticação de múltiplos fatores', 'autenticação por dois fatores', 'autenticação de dois passos' and 'multifator'. Levels 1 and 2 still reject 'MAC-address', 'Media Access Control address' and 'near field communication', which the previous review listed; there the prompt limits the form ('duas palavras', 'sigla'), so it is defensible.",
   "suggestion": "Add '(só o nome do comando)' to the prompts of levels 9, 11 and 14, so the accepted form is stated. Add the four Portuguese MFA variants to level 12. Optionally add the level 1 and 2 variants.",
   "source": "Executed: check.py, short-answer section"
  },
  {
   "severity": "minor",
   "level": "m01-n011",
   "kind": "exercise",
   "description": "The free-space mission pattern needs 6 or more digits. A disk with less than 1 MB free, or completely full (the command prints 0), is rejected, which is exactly the case the explanation calls out ('Um valor perto de zero explica muitas avarias'). The level 9 platform mission rejects systems other than Windows, Linux and macOS (for example FreeBSD-14.0-RELEASE-amd64-64bit-ELF). Both are rare.",
   "suggestion": "Change the level 11 pattern to '^\\s*\\d+\\s*$' (the hint already says what a normal value looks like). For level 9, either accept any '^\\s*[A-Za-z]+-\\d\\S+' or say in the prompt that the mission covers Windows, Linux and macOS.",
   "source": "Executed: check.py (m11 '0' and '12345' rejected; m9 FreeBSD rejected)"
  },
  {
   "severity": "minor",
   "level": "m01-n014",
   "kind": "coverage",
   "description": "Levels 13 and 14 explain that the router 'atribuiu' the address and that 169.254.x.x means the machine received no address, but never name DHCP, the mechanism behind both. The learner will see 'DHCP Enabled' and 'DHCP Server' in the ipconfig /all output that the mission and the world boss ask for.",
   "suggestion": "Add one line to the level 14 configuration card: 'O endereço é normalmente atribuído pelo router através do DHCP (vês como no Mundo 3)', and use the name in the 169.254 line of the reference.",
   "source": "/home/user/nilbuild/developer-roadmap/roadmaps/cyber-security/content/dhcp@R5HEeh6jwpQDo27rz1KSH.md; RFC 3927 https://www.rfc-editor.org/rfc/rfc3927"
  },
  {
   "severity": "minor",
   "level": "m01-n015",
   "kind": "pedagogy",
   "description": "The world boss now uses levels 1, 2, 3, 6, 8, 9, 11, 12, 13 and 14 (GB and GiB, MAC address, local accounts with commands for the three systems, logs and the three network tests were added). It still asks for nothing from level 4 (scripts) and uses level 7 only through the MAC address. That is a small gap in 'junta tudo o que viste no Mundo 1'.",
   "suggestion": "Add an optional item: 'Extra: usa uma das tuas ferramentas (o normalizador de MAC addresses do nível 10 ou o is_valid_ipv4 do nível 13) sobre os valores do teu inventário e cola o resultado'.",
   "source": "docs/requisitos.md section 3 (world boss uses everything before it)"
  },
  {
   "severity": "minor",
   "level": "m01-n012",
   "kind": "pedagogy",
   "description": "The explanation of exercise 1 names Google Slides as the equivalent of PowerPoint, but the card lists only Gmail, Drive, Docs, Sheets, Calendar and Meet. LibreOffice, which the roadmap topic names as one of three suites, is not mentioned.",
   "suggestion": "Add Slides to the Google line of the card, and one sentence: 'Há também suites instaladas no computador e sem conta, como o LibreOffice (Writer, Calc, Impress)'.",
   "source": "/home/user/nilbuild/developer-roadmap/roadmaps/cyber-security/content/understand-basics-of-popular-suites@_7RjH4Goi0x6Noy6za0rP.md"
  }
 ],
 "unverified": [
  "Liveness of all 31 external links: every link host is refused by the session proxy. Only confirmed that the 10 roadmap-derived URLs match the local roadmap clone.",
  "pt-PT Windows labels: the Event Viewer log names 'Aplicação, Sistema e Segurança' (level 11) and the ipconfig line 'Endereço IPv4' (level 14 hint). The mission pattern only needs the substring 'IPv4', so validation does not depend on the exact label.",
  "Real Windows and macOS output for the level 9, 11 and 14 missions: samples were written from documentation; only Linux output was produced on a real machine.",
  "The Python release that fixed platform.platform() showing Windows 11 as 10 (bpo-45382). The bug is confirmed; the fix version is not (a forum post says 3.12). The content only says 'versões antigas do Python', which is safe.",
  "macOS top sorting by pid by default: the man page gives pid as the default key for -o; that the default display is in descending pid order is inferred, not stated.",
  "Whether the ChoiceJacking gap on Samsung One UI 7 has since been closed: the reports are from 2025 press coverage, not a vendor security bulletin.",
  "'Bluetooth: cerca de 10 metros' and 'NFC: poucos centímetros' are typical figures for common device classes; treated as acceptable simplifications, not checked against the Bluetooth Core Specification.",
  "That manage-bde -status is available and readable on Windows Home editions with Device Encryption (world boss statement).",
  "The lesson time estimates for levels 7 and 13 come from word counts and exercise types, not from a timed play-through."
 ],
 "coverage": "Roadmap section 'Fundamental IT Skills' has five topics; all five have at least one level.\n\nCovered:\n- Computer Hardware Components (level 1): CPU, RAM, storage, motherboard, firmware and boot order, network card and MAC address, USB as a physical risk.\n- Connection Types and their function (levels 2 and 3): NFC, WiFi, Bluetooth, infrared (the four roadmap sub-nodes), plus Ethernet, USB, HDMI, DisplayPort, USB-C and Thunderbolt.\n- OS-Independent Troubleshooting (levels 8, 9, 11, and the tests in 14): the six-step method, hostname and system version, processes and uptime, logs, disk space, ping and nslookup.\n- Understand Basics of Popular Suites (level 12): Google account and Workspace, Microsoft 365, iCloud (the three roadmap sub-nodes), plus MFA and sharing.\n- Basics of Computer Networking (levels 13 and 14): IPv4, private ranges, router, default gateway, NAT, DNS, loopback, 169.254 addresses.\n- Added by the game and declared as such: Python first steps (level 4, roadmap node 'Python' from Programming Skills), bits, bytes, units and hexadecimal (levels 6 and 7).\n\nMissing from the roadmap text of these topics (none blocking; most belong to World 3):\n- Hardware: input and output peripherals (keyboard, mouse, monitor).\n- Connection types: fibre and cellular connections; Bluetooth attack names (bluejacking, bluesnarfing, bluebugging); WiFi bands (2.4 and 5 GHz) and 802.11 standards.\n- Troubleshooting: traceroute.\n- Suites: LibreOffice; Google Slides is used in an explanation but not in the card.\n- Networking: DHCP is described but never named; switches, LAN versus WAN, topologies (star, mesh, bus), TCP/IP, subnetting and CIDR (the last is explicitly deferred to World 3 in the level 13 card)."
}
```
