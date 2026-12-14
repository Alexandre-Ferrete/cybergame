# Pendentes da fase 2

Problemas em aberto no fim da ronda 3 do workflow da fase 2 (texto original das avaliações, em inglês).

## Lista do orquestrador

- MAJOR (playability, ui): mission screen at 80x24 on the real level 9 network mission. The prompt is about 6 lines taller than the view, the allowed-target line starts below the fold, arrow keys go to the paste box instead of scrolling, the hint never mentions PgDn, and after a wrong paste the 'Ainda não é isto' message lands below the fold so F5 appears to do nothing. The ui-2 fix was measured only on level 7 and a synthetic mission. Needs: make the failure message visible after a failed validation, show the 'Há mais texto: PgDn' hint when a question overflows, and add a UI test at 80x24 (all UI tests run at 100x40).
- MAJOR (playability, backend+ui): the code test report shows the check name and 'esperado X, obtido Y' but never the call made (for example is_valid_ipv4(' 1.2.3.4')), and exceptions carry no line number of the player's file. With 13 and 17 checks in levels 5 and 9 this is where learners lose most time. Needs a spec addition to the runner report and the lesson screen.
- MAJOR (playability, recompensas): weekly goal punishes the world boss. A 3 to 6 hour world boss counts as 1 level against a default goal of 6, the week closes as 'falhada', and once all levels are done the goal can only be met by replaying for 0 XP. Needs a design decision in the spec (weight bosses, auto-pause when no unfinished level exists, neutral wording such as 'não cumprida', no repair line when the streak is 0).
- MAJOR (playability and content review, conteudo): level 9 takes roughly 25 to 45 minutes against a 10 to 15 minute target, with 4 dense cards, a 17-check code exercise depending on Unicode digit classes no card teaches, and a three-value mission. Suggested: split the level or move the superscript and other-alphabet cases out of the checks, move input validation out of card 1, have the mission ask only for the IPv4 line. Also no easy warm-up code exercise before level 3 (about 25 minutes) and level 7 runs about 20 minutes with 3 missions.
- Surviving mutant (testes): progress.migrate sorting inventory.cards by id only is not caught; the v1_state fixture has first_passed_at order equal to id order. Needs a fixture where a later id was passed earlier.
- Surviving mutant (testes/spec): runner.read_report dropping the 'number of results equals number of checks' check is not caught, because the spec declares the result file format free. Either make that sentence testable in the spec or accept it as untestable. The third surviving mutant (child cut length) is observably equivalent and can be ignored.
- Code check gaps that let wrong solutions pass (conteudo): is_valid_ipv4 tests the 0 to 255 range only on the first octet (add '1.2.3.256' and '10.300.0.1'); byte_to_hex never exercises hex digits 2 to 9 and c, d, e (add for example 222, 156, 71, 35); normalise_mac accepts c.isdigit() solutions that admit non-ASCII digits.
- Level 7 missions (conteudo): the last hint of both paste missions contains a complete literal string that passes validation, so a learner can paste the hint without running anything.
- Minor spec violations found by the audit: runner.run_checks raises (FileNotFoundError or OSError) when the temporary folder cannot be created or written, which would crash the UI on F5; rewards.record_lesson accepts earned_stars 1.0 and 2.0 and then stores a float xp that progress.load later rejects as corrupt (not reachable from the UI).
- Robustness (ui): a failure of progress.save mid-lesson (full disk, revoked permission, path replaced by a folder) crashes the app with a Textual traceback; OSError should be caught and shown as a notification. F5 on a code exercise also runs run_checks synchronously, freezing the interface for up to the exercise timeout.
- Minor playability points not addressed: one F5 delivers the world boss with the template untouched and no confirmation, and tutor grade fields show before delivery; opening another level silently discards an in-progress session, and a resumed lesson gives no notice or way to re-read cards; 'Para aprofundar' links appear only on a passed result and not in the inventory; player print() output is discarded without explanation; cards cannot go back; order input rejects '2431' without spaces; weekly goal keys 'a' and 'd' are unintuitive; #paste shows one line at 80x24 and the 'Cola primeiro' hint lingers; long prompts are fully bold; some explanations exceed 90 to 120 words; the level 10 map line is 75 characters in a 76-column list.
- Minor content review points not addressed: levels 1, 3, 4 and 7 have 4 cards against the 'two or three cards' rule of requisitos section 3 (decide whether to update the requirement); Python prerequisite is not stated in a card with a link to the official tutorial; Ethernet card implies sniffing needs physical access (ARP poisoning from inside the LAN); Teams is sold separately from Microsoft 365 in the EEA; level 6 exercise 7 states isolation as an absolute rule; CompTIA is not named as the source of the six steps; short answers reject reasonable variants ('verificação em dois passos', '2SV', 'two-step verification', 'MAC-address', '6 B', 'near field communication'); level 9 card 4 treats no ping reply from the gateway as proof; the world boss uses nothing from level 3 and asks for user accounts no level taught; normalise_mac hints 1 and 2 give nearly the whole solution; level 3 sits between the two connection lessons; the level 8 prompt says '(sigla em inglês)' while accepting full names; the level 9 mission pattern accepts a line with only the gateway, a DNS server or 0.0.0.0.
- Spec ambiguities left open (no behaviour currently depends on them): normalise when punctuation and spaces alternate at the end ('porta! ?'): one pass or repeated; whether the 64-character rule counts leading spaces; how to identify the level 9 network mission if there is ever more than one; exact wording of the third-star and second-star lines; what weekly.roll does with repair true and no 'missed' entry in history; whether the resolvectl rule covers options, answers and criteria.
- Untested spec areas noted by the audit: module dependency rules, 'Textual only under cyberjogo/ui/', and 'logic functions do not read the clock' (code complies today, nothing guards against regression); the no_suspend test helper assumes app.suspend() is used as a context manager; two weekly screen tests only look for digit substrings; the 'target stays visible' test checks presence in the widget text, not visibility.
- Not verified by anyone: liveness of the 26 external links (hosts blocked by the session proxy); Windows and macOS command output for the level 7 and 9 missions (simulated from documentation, only Linux was run for real); the pt-PT Event Viewer log names; the exact Python release that fixed the Windows 11 platform string; the Android 15 ChoiceJacking fix was confirmed from press coverage, not a security bulletin; the unwritable state folder case (session runs as root, test skipped; covered only through the os.access mock).
- Roadmap coverage gaps in World 1 (none blocking, most fit World 3): peripherals, fibre and cellular connections, Bluetooth attack names, WiFi bands and 802.11 standards, traceroute, LibreOffice, switches, LAN versus WAN, topologies, TCP/IP, subnetting. A one-line pointer in the relevant cards would close them.
- Practical: the full suite takes about 240 to 280 seconds, above the default 120-second command timeout; nothing has been committed (all phase 2 work is uncommitted on branch claude/fase-2, as the rules required).
- The relayed user request, 'adiciona essa secção ao workflow' (add that section to the workflow), was not acted on by this review step: it is about the workflow definition, which this step does not own, and the request does not say which section is meant.

## Avaliação de jogabilidade

```json
{
 "how_tested": "Nothing in the repository was modified (git status had 40 entries before and after; the suite still passes: 1120 tests OK, 1 skipped). All scripts, logs, state files and screenshots are under /tmp/claude-0/s/824332470104/scratchpad/wf/play-r3/.\n\nHow I played:\n- Drove the real GameApp with Textual's pilot (run_test, key presses, temporary state files) through drv.py and four scenario scripts (s1_full.py, s2_cases.py, s3_more.py, s4_misc.py). Each screen's text and footer bindings were dumped to log-*.txt.\n- Exported about 700 SVG screenshots, converted them to PNG with the preinstalled Playwright/Chromium (conv.js, sheet.js) and looked at contact sheets (sheets/*.png) at 80x24 and 100x30, plus 60x15, 40x10 and 120x40.\n- s1: all of World 1 answered well at both sizes: map, inventory, weekly screen, every card, question and result, the zone boss, world boss delivery, and reopening it to save a grade and comment.\n- s2 (80x24): lesson failed at 2/6, then 5/6, then perfect, then a 0 XP replay; Enter with no option, empty short answer, malformed order input, Ctrl+C; quit mid-lesson and resume in a new app instance; starting another level while one is in progress; the level 3 code exercise with 14 broken solutions (untouched skeleton, syntax error, missing or non-callable function, wrong output, exception, mixed tabs, empty file, input(), sys.exit, huge output, infinite loop inside the function and at import), hints, deleted file, F4 with no or invalid editor, F8 skip, then a right solution; zone boss failed at 7/11 and passed on the second attempt; missions with empty, wrong and Windows/macOS/WSL/prompt-prefixed pastes, typed text and a real Paste event.\n- s3 (both sizes): typical beginner solutions for normalise_mac and is_valid_ipv4, the network mission, weekly goal bounds and pause, and the clock moved 1, 2 and 5 weeks ahead.\n- s4: five kinds of corrupt state file; state folder deleted mid-lesson; state path made unwritable mid-lesson; world boss delivered alone in a new week.\n- Real pseudo-terminal run of `python -m cyberjogo`: map drawn in about 0.25 s, F4 launched a fake editor script through CYBERJOGO_EDITOR, F5 passed, Ctrl+C showed the notice, q exited with code 0.\n- CLI: --validar, --estado pointing at a folder, missing and empty content folder, invalid answer index, broken TOML.\n- Content: read all ten TOML levels for factual accuracy and pt-PT; estimated time per level from word counts (pace.py).\n\nNot tested: an unwritable state folder (the session runs as root, so permissions are ignored) and whether the external links resolve (no network access to those hosts).",
 "verdict": "needs_work",
 "findings": [
  {
   "severity": "major",
   "area": "Missions / layout at 80x24",
   "description": "Reproduced on level 9's network mission at 80x24. The prompt is 6 lines taller than the view, so the macOS commands and the allowed-target line (MIS-03) start below the fold. The arrow keys go to the paste box and do not scroll (scroll_y stayed 0 after three presses). The hint line never mentions PgDn. After a wrong paste and F5, the 'Ainda não é isto' message is added entirely below the fold, so the screen looks unchanged and F5 appears to do nothing (shots/more-80x24/023-n9-missao-errada.png). At 100x30 the prompt fits, but the error message is still partly cut (max scroll 2).",
   "suggestion": "After a failed validation, scroll so the error message is visible, as the code exercise already does for its report. When the prompt overflows on a question screen, show the same 'Há mais texto: PgDn mostra o resto' hint the cards use. Consider putting the target line above the long prompt."
  },
  {
   "severity": "major",
   "area": "Code feedback",
   "description": "The test report shows the test name and 'esperado X, obtido Y' but never the call that was made. With a beginner's is_valid_ipv4, the learner sees 'Algarismo de outro alfabeto: esperado False, obtido True' or 'Espaço antes do número: esperado False, obtido True' and has to guess the input. Level 5 has 13 tests and level 9 has 17, so this is where most debugging time goes. Exceptions also come without a line number ('a função levantou ValueError: ...').",
   "suggestion": "Add the call to each failed check, for example is_valid_ipv4(' 1.2.3.4') -> esperado False, obtido True, and the line number of the player's file for exceptions. The arguments are already in the content, so this does not reveal the solution."
  },
  {
   "severity": "major",
   "area": "Rewards / weekly goal",
   "description": "Reproduced by moving the clock. The world boss, a 3 to 6 hour job, counts as 1 level against the default goal of 6. A learner who spends the week on it gets 'Semana: 1/6', the week closes as 'falhada', and the next week shows 'Reparação: a semana passada falhou. Com 8 níveis esta semana...'. Once all 10 levels are done, the only way to meet the goal is replaying old lessons for 0 XP (a replay does count once per week). The weekly screen then lists 'falhada' for every week. This punishes the most valuable work and pushes towards grinding, against section 8 of the requirements.",
   "suggestion": "Weight bosses by expected effort (for example a world boss meets the week's goal, a zone boss counts 3), or measure the goal in time. When no unfinished level is available, pause the goal automatically. Use neutral wording such as 'não cumprida'. Do not show the repair line when the streak is already 0."
  },
  {
   "severity": "major",
   "area": "Pacing and difficulty curve",
   "description": "Estimated from word counts at 170 words per minute plus answer time. Levels 1 and 2 take about 6 to 7 minutes, levels 4, 6 and 8 about 10. Level 3 (first code exercise) takes about 25, level 7 (three missions) about 20, and level 9 about 30 to 45 against a 10 to 15 minute target. Level 9 has four dense cards, the hardest code exercise in the world and a mission. Its 17 tests include a superscript digit and an Arabic-Indic digit: the natural beginner solution with isdigit() passes 15 of 17 and only gets through with hints 3 to 5. That lesson exercise is harder than the zone boss's code, and there is no easy warm-up code exercise before level 3.",
   "suggestion": "Split level 9 into a concepts lesson and a practical one, or move the Unicode cases to the explanation or an optional extra. Add a trivial first code exercise in level 2 or 3 so the editor and F5 workflow is learned on something easy. Show an estimated duration on the map or the first card so the learner can pick a level that fits the session."
  },
  {
   "severity": "minor",
   "area": "World boss delivery",
   "description": "Reproduced: one F5 marks the world boss as delivered, pays 400 XP and grants the title while the delivery file is still byte-identical to the generated template. There is no confirmation and no way to undo it. The decision to trust the learner is deliberate, but an accidental F5 on the long statement screen is permanent. The 'Nota do tutor' and 'Comentário do tutor' fields are also shown before anything has been delivered, which is confusing.",
   "suggestion": "If the file is unchanged from the template, ask for a second F5 with a message such as 'O ficheiro ainda não tem resposta. Carrega em F5 outra vez para marcar como entregue na mesma'. Hide the grade and comment fields until the boss is delivered."
  },
  {
   "severity": "minor",
   "area": "Session resume",
   "description": "Reproduced: with level 2 marked 'a meio', opening level 1 and answering a single question silently discards the level 2 session. The README documents this, but the game gives no warning. A resumed lesson also drops straight into a question with no 'a retomar' notice and no way to re-read the theory cards; the reference card is only granted after passing.",
   "suggestion": "Warn when entering another level while a session exists, or keep one session per level. Add a key on question screens to review the cards, and a one-line note on resume."
  },
  {
   "severity": "minor",
   "area": "Links (LIC-06)",
   "description": "The 'Para aprofundar' links appear only on the result screen of a passed lesson, below the reference card, so at 80x24 they need scrolling. A learner who fails, and needs them most, never sees them. They are not in the inventory, so the only way to see them again is to replay the lesson.",
   "suggestion": "Show the links on a failed result too, and list them with each reference card in the inventory."
  },
  {
   "severity": "minor",
   "area": "Code exercise / debugging",
   "description": "The player's stdout is discarded. A beginner who adds print() to debug sees nothing and is not told why (tested with a solution that prints: the report shows only the test results).",
   "suggestion": "Either show the first lines of captured output under the report, or say on the exercise screen that print() output is not shown and suggest running the file in their own terminal."
  },
  {
   "severity": "minor",
   "area": "Error handling",
   "description": "Reproduced with a contrived case: if saving the state fails mid-lesson (I replaced the state path with a folder, which raises IsADirectoryError in os.replace), the app crashes with a Textual traceback. A full disk or revoked permission would take the same path. The other cases were handled well: corrupt state is set aside with a warning, a deleted state folder is recreated, and CLI errors are clear.",
   "suggestion": "Catch OSError around progress.save in the UI, show a notification with the path and keep the game running."
  },
  {
   "severity": "minor",
   "area": "Navigation",
   "description": "Cards only go forward: Left and Backspace do nothing, so a card skipped by an extra Enter cannot be re-read without leaving the lesson. The order exercise rejects '2431' without spaces even though it is unambiguous for fewer than 10 items. The weekly goal uses 'a' for +1 and 'd' for -1, which is not intuitive.",
   "suggestion": "Add a previous-card key (left arrow). Accept digits without separators when there are fewer than 10 items. Use + and - or the arrow keys for the goal."
  },
  {
   "severity": "minor",
   "area": "Layout",
   "description": "At 80x24 the mission paste box is one line high, so a multi-line paste shows only its last line. The 'Cola primeiro o resultado na caixa' hint stays after text has been entered. The whole prompt of a code exercise or mission is rendered in bold, which makes the long level 5 and level 9 prompts heavy to read. Reference cards in the result screen and inventory wrap back to column 0. The world boss hint line wraps onto two lines once delivered. The 'Exercícios por resolver' counter does not change on the feedback screen.",
   "suggestion": "Bold only the first paragraph of long prompts. Show a line count such as '3 linhas coladas' next to the paste box. Indent wrapped reference lines. Shorten the delivered world boss hint."
  },
  {
   "severity": "minor",
   "area": "Feedback length",
   "description": "Some explanations are much longer than the question needs. The 'Confiar neste computador?' explanation in the zone boss is 121 words, including the conference and the iOS and Android patch versions, and the level 7 mission explanations run to about 90 words. They are accurate but work against the short-card pacing.",
   "suggestion": "Keep explanations to two or three sentences and move the detail to the reference card or the links."
  }
 ],
 "strengths": [
  "It is clear what to do next on almost every screen: the footer shows only the keys that apply, a hint line sits above it, the map cursor lands on the next unfinished level, and Enter with no option selected explains itself instead of answering.",
  "Player code is handled robustly: all 14 broken solutions gave a clear pt-PT message, infinite loops were cut at 5 seconds with a useful note, a deleted file was recreated, a file with a BOM was accepted, and F5 can be retried without penalty.",
  "The real-terminal run worked end to end: the map drew in about 0.25 s, F4 launched the configured editor and returned, F5 passed, Ctrl+C showed how to quit, and q exited cleanly.",
  "Wrong-answer feedback teaches: it shows the answer given, the right answer and an explanation, and the failed-lesson result lists exactly which questions were missed and how many more were needed.",
  "Rewards are informative and calm: stars are tied to first-try accuracy, a replay honestly shows 0 XP with the reason, nothing is taken away, and nothing is random.",
  "Quit and resume works: progress is saved after each answer, the map shows 'a meio', and a new app instance resumed on the right question with the missed set intact.",
  "Missions accept real-world output: Windows, macOS, Linux and WSL formats, pt and en ipconfig lines, and pastes that include the prompt and command, while rejecting loopback, netmask and IPv6 lines. Every mission states its allowed target and stays on the player's own machine.",
  "I found no factual errors in the ten levels, including the checkable details (CompTIA six steps, private ranges, ChoiceJacking and its patches, Python int/isdigit behaviour). The language is consistent pt-PT with English technical terms and no em dashes.",
  "Layout holds at 80x24 and 100x30 and does not crash at 60x15 or 40x10; cards that overflow say how to see the rest.",
  "Corrupt state files of five kinds were set aside with a clear warning, and CLI errors name the file and the field."
 ]
}
```

## Auditoria dos testes

```json
{
 "suite_passed": true,
 "suite_result": "Real repository (/home/user/cybergame, branch claude/fase-2), command: cd /home/user/cybergame && /home/user/cybergame/.venv/bin/python -B -m unittest\n\nVerbatim tail:\n----------------------------------------------------------------------\nRan 1120 tests in 237.898s\n\nOK (skipped=1)\n\nNo failures, no errors. The single skip is tests/test_cli.py test_prg04_folder_without_write_permission_is_a_problem (skipUnless non-root POSIX user; this session runs as root, the os.access-mocked V3 tests cover the same rule). An unmutated baseline run in the audit copy (/tmp/claude-0/s/824332470104/scratchpad/wf/audit-r3, run in two stages while 2 other suites ran in parallel) was also OK, so the suite is not load-flaky.\n\nObservation, not attributable: while the suite ran, the session proxy logged 20 rejected outbound connections to cdnjs.cloudflare.com. There is no 'cdnjs' string in cyberjogo/ or tests/; other agents were working in the same session at the time, so I could not tie it to the suite. Nothing was modified in the repository by this audit; all work is under /tmp/claude-0/s/824332470104/scratchpad/wf/audit-r3 and /tmp/claude-0/s/824332470104/scratchpad/wf/audit-r3-work (harness mut.py, per-mutant resNN.json, safety/safety.py, safety/probe.py).",
 "failures": [],
 "mutants": [
  {
   "file": "cyberjogo/grading.py",
   "mutation": "stars(): score >= TWO_STAR_RATIO changed to >",
   "caught": true
  },
  {
   "file": "cyberjogo/grading.py",
   "mutation": "stars(): score >= PASS_RATIO changed to >",
   "caught": true
  },
  {
   "file": "cyberjogo/grading.py",
   "mutation": "mission with patterns: all(...) changed to any(...)",
   "caught": true
  },
  {
   "file": "cyberjogo/grading.py",
   "mutation": "mission with patterns: re.MULTILINE flag dropped",
   "caught": true
  },
  {
   "file": "cyberjogo/grading.py",
   "mutation": "mission with confirm: 'answer is True' changed to bool(answer)",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "get_session: no-duplicates check on queue/missed dropped",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "load validity: best_stars upper bound 3 changed to 4",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "migrate: inventory.cards sorted by id only instead of by first_passed_at then id",
   "caught": false
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "load validity: weekly counters '>= 0' check dropped",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "save_session: missed stored unsorted",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "is_unlocked: index == 0 changed to index <= 1 (second level always open)",
   "caught": true
  },
  {
   "file": "cyberjogo/progress.py",
   "mutation": "load: a valid version 1 file is rewritten on disk during load",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "timeout: 0 < t changed to 0 <= t",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "timeout: maximum 60 changed to 61",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "function: reserved-word (keyword.iskeyword) validation dropped",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "mission coherence: only patterns+confirm rejected, 'neither' allowed",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "load_levels: world boss no longer has to be the last level of its world",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "zone boss flag: FLAG.fullmatch changed to FLAG.match",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "duplicate code 'function' in one level allowed (count > 1 changed to > 2)",
   "caught": true
  },
  {
   "file": "cyberjogo/content.py",
   "mutation": "lesson 'reference' no longer required / non-empty",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "timeout ignored: subprocess timeout fixed at 30 s instead of exercise.timeout",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "child to_lists: dict values no longer converted",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "read_report/_valid_results: 'number of results == number of checks' check dropped",
   "caught": false
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "child stdin inherited from the game (stdin=DEVNULL removed)",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "child stderr inherited from the game (stderr=DEVNULL removed)",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "child finish(): os._exit(0) changed to sys.exit(0) (waits for threads/atexit)",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "child run_check: except BaseException changed to except Exception (SystemExit in a check aborts the run)",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "ensure_file: early return for an existing file removed (overwrites the player's work)",
   "caught": true
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "child cut(): keeps 198 characters + '...' instead of 197 (survives because the parent's _cut re-truncates to 197 + '...'; observably equivalent, only 'the cut is done in the child' is affected)",
   "caught": false
  },
  {
   "file": "cyberjogo/runner.py",
   "mutation": "editor_command: unsplittable value falls through to the next variable instead of returning None",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "zone_boss_xp: first-attempt branches swapped (80/60)",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "record_zone_boss: first attempt test attempts == 0 changed to <= 1",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "record_zone_boss: a failed attempt still stamps first_passed_at and grants loot",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "record_world_boss: later call overwrites delivered_at",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "record_world_boss: active_title not set",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "record_world_boss: later call still calls weekly.add_level",
   "caught": true
  },
  {
   "file": "cyberjogo/delivery.py",
   "mutation": "write_delivery: existing-file check removed (overwrites the player's answer)",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/lesson.py",
   "mutation": "zone boss pass: score >= PASS_RATIO changed to > (caught only by the UI test test_seventy_percent_at_first_try_is_enough)",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/lesson.py",
   "mutation": "failed F5 code run adds the exercise to missed",
   "caught": true
  },
  {
   "file": "cyberjogo/ui/lesson.py",
   "mutation": "wrong mission paste adds the exercise to missed",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "rank: xp >= threshold changed to >",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "next_rank: threshold > xp changed to >=",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "_pay: ledger entry written even with 0 XP (xp > 0 changed to >= 0)",
   "caught": true
  },
  {
   "file": "cyberjogo/rewards.py",
   "mutation": "best_score no longer kept as the maximum",
   "caught": true
  },
  {
   "file": "cyberjogo/weekly.py",
   "mutation": "repair: done >= goal + 2 changed to >",
   "caught": true
  },
  {
   "file": "cyberjogo/weekly.py",
   "mutation": "closing a week: pause_mark = paused changed to pause_mark = False",
   "caught": true
  },
  {
   "file": "cyberjogo/weekly.py",
   "mutation": "freezes cap of 2 dropped",
   "caught": true
  },
  {
   "file": "cyberjogo/cli.py",
   "mutation": "state_problem: os.access mode without os.W_OK",
   "caught": true
  }
 ],
 "tests_fitted_to_code": [
  "Overall: I found no test that asserts on private helpers, copies formulas from the code or passes for a constant return value. Tests use literal expected values from the spec (constants are compared with literals, not reused), synthetic content, and public attributes/widget ids named in section 9. The items below are the weak or implementation-coupled spots.",
  "tests/test_progress.py test_cards_ordered_by_first_pass_then_id: the v1_state() fixture has first_passed_at order identical to id order (n001, n002 tie on 2025-12-02, n009 on 2025-12-03), so the test passes for an implementation that sorts by id only (mutant survived). It does not test 'ordered by first_passed_at'.",
  "tests/test_ui_fase2.py no_suspend() (used by TestCodeFileDeletedWhileOpen, TestF4UnknownProgramWithSuspend*, ...): replaces app.suspend with contextlib.nullcontext, which assumes the implementation calls self.app.suspend() with no arguments as a context manager. The spec only says 'suspende a aplicação'; a different but valid way of suspending would fail these tests.",
  "tests/test_runner.py TestTemporaryFilesV3: isolates temp files by patching tempfile.tempdir and TMPDIR/TEMP/TMP; it only observes an implementation that goes through the tempfile module (the spec says 'pode usar', so this is acceptable but coupled).",
  "tests/test_ui_fase2.py TestWeeklyScreen.test_text_follows_the_goal / test_text_shows_the_repair_target_when_there_is_one: assert only that the substrings '17', '18', '19' appear somewhere in screen.text; they would pass if the number appeared for another reason (a date, a counter). Weak rather than fitted.",
  "tests/test_ui_fase2.py test_target_stays_visible_after_a_wrong_paste_and_a_hint: checks the target text is present in the widgets' text, not that it is within the visible region, so it does not test the [v3] rule that the screen does not scroll the statement away."
 ],
 "spec_gaps": [
  "6.2 migrate: 'inventory.cards ordered by first_passed_at and, on a tie, by id' is not really tested (fixture order coincides with id order; sorting by id only survives). Needs a fixture where a later id was passed earlier.",
  "4 [v3] read_report: 'a number of results different from the number of checks gives status error' has no test (mutant dropping the len check survived). read_report is only tested with unusable content; because the spec declares the file format free and untested, there is no direct positive or count-mismatch test. The orchestrator may want either a spec sentence that makes this testable or to accept it as untestable.",
  "4 [v2] 'the cut is done in the child process': not observable in tests; changing the child's cut length survives because the parent re-truncates. (Indirectly covered only by the 50-million-character timing tests.)",
  "0 Conventions: no test for the module dependency rules (model imports nothing from the game; content/grading/runner/delivery/workspace import only model; weekly imports nothing; rewards only weekly; progress only model/weekly/rewards), none for 'Textual is imported only under cyberjogo/ui/', and none for 'logic functions do not read the clock'. The code currently complies (checked by grep), but nothing would catch a regression.",
  "9.4 [v3] 80-column rules: every UI test runs at size (100, 40) (tests/ui_helpers.py SIZE). Nothing runs the mission screen at 80 columns to check that a command line of 64 characters or fewer is not wrapped, that #paste gets shorter on low terminals, or that the statement stays in view after a failed validation. Only the content-side rule (python3 lines <= 64 chars, cards <= 130 words) is tested in tests/test_world1.py.",
  "7 record_lesson: 'earned_stars must be 0, 1 or 2 (ValueError otherwise)' is not tested with non-integer numbers such as 1.0 or 2.0 (see spec_violations: they are accepted).",
  "4 run_checks when the environment, not the player's code, fails (temp folder cannot be created): no test, and the function raises (see spec_violations).",
  "9.1 [v2] 'screens may roll the week again when they open and save only if a week was closed' is optional in the spec and has no test beyond the app start-up roll (TestStart)."
 ],
 "spec_violations": [
  "Safety of running the player's code: NO violation found. Tried against the audit copy (script /tmp/claude-0/s/824332470104/scratchpad/wf/audit-r3-work/safety/safety.py, exercise timeout 2 s, 46 player files): infinite loop at import and inside the function, a loop that swallows BaseException, a loop with SIGTERM/SIGINT ignored -> status 'timeout' in 2.00-2.01 s and no surviving child process (subprocess.run kills with SIGKILL); sys.exit(0)/sys.exit(3) at top level -> 'error' with 'SystemExit'; sys.exit inside the function -> 'failed', every check reported; os._exit at import or in a check, segfault (ctypes.string_at(0)) at import or in a check, os.abort(), SIGKILL to itself -> 'error' in 0.03 s; 300 MB written to stdout and stderr -> 'passed' in 0.37 s; 50-million-character return value or exception text, 3-million-item list -> 'failed' in under 1 s with details <= 230 chars; infinite recursion, self-referencing list, 100000-deep nesting, MemoryError, __repr__ that raises or calls sys.exit, __eq__ raising KeyboardInterrupt, raise KeyboardInterrupt at import, null bytes, invalid UTF-8, input()/sys.stdin.read() (EOF at once), non-daemon thread and atexit sleeping 30 s (returns in 0.03 s), closing fds 0-49, replacing builtins.open/len, sys.modules['json'] = None, deleting the temp folder, replacing the result file with a directory, garbage or 200000 '[' in the result file, chmod 0 on a subfolder of the temp folder. run_checks never raised, never hung, never modified the player's file, and left nothing behind in a private TMPDIR. The player's file is never imported or executed in the game process (separate interpreter started with -I, stdin/stdout/stderr on DEVNULL).",
  "Writes by the game: only the state file with its siblings <state>.tmp and <state>.corrompido-<timestamp> (progress.save/load), <state folder>/trabalho/<level id>/exNN_<function>.py (runner.ensure_file), <state folder>/entregas/<level id>.md (delivery.write_delivery), the state folder itself (cli.state_problem) and a tempfile.TemporaryDirectory removed before run_checks returns. No other write site exists in cyberjogo/ (grep of open/write/mkdir/replace). No violation.",
  "Minor, cyberjogo/runner.py run_checks: raises instead of returning a report when the temporary folder cannot be created (tempfile.tempdir pointing to a missing folder -> FileNotFoundError from tempfile.TemporaryDirectory, outside the try block; same for a failure of request_path.write_bytes). It is not caused by the player's code, so it does not break the letter of 'nunca levanta exceção por causa do código do jogador', but in the UI an F5 with an unusable or full temp directory would crash the game with a traceback instead of showing status 'error'. Only the OSError of launching Python is handled.",
  "Minor, cyberjogo/rewards.py record_lesson: spec section 7 says earned_stars must be 0, 1 or 2, ValueError otherwise. The check 'earned_stars not in (0, 1, 2)' accepts 1.0 and 2.0: record_lesson(state, 'x', 0.8, 1.0, now) returns xp 10.0 and stores best_stars 1.0 and state['xp'] as a float; such a state, once saved, fails the 'xp is an integer' rule of progress.load and would be set aside as corrupted. Not reachable from the UI (grading.stars returns int), only through the API.",
  "Observation, cyberjogo/ui/lesson.py: F5 on a code exercise calls runner.run_checks synchronously on the UI event loop (via call_after_refresh), so the interface is frozen for up to exercise.timeout (at most 60 s, 5 s by default) while the player's code runs. The timeout is enforced so it cannot hang, and the spec does not require a responsive UI during the run; reported for information only.",
  "Everything else I compared against docs/especificacao-fase2.md (model fields and defaults, content rules and error messages, grading incl. normalise examples, runner result table, workspace/delivery paths and text, state validity rules, session functions, rewards tables, weekly roll rules, cli.state_problem order) matches the specification."
 ]
}
```

## Revisão do conteúdo

```json
{
 "how_checked": "Read all 10 level files and the 6 reference solutions under /home/user/cybergame/conteudo/mundo-01/, plus docs/requisitos.md, README.md and cyberjogo/grading.py (to see how written answers and mission patterns are matched). Nothing in the repository was modified; the only file written is /tmp/claude-0/s/824332470104/scratchpad/wf/content-r3/check.py.\n\nExecuted checks (with the project's loader, grader and runner):\n- All 10 levels load without errors.\n- Each of the 3 code exercises was run against the reference solution, 3 to 5 alternative correct solutions (format/f-string/bytes.hex, regex fullmatch, ipaddress, socket.inet_pton, isascii+isdigit) and 5 to 8 deliberately wrong ones. Every correct solution passed; the wrong ones that slipped through are listed in the findings.\n- The 3 mission patterns were run against realistic output: platform.platform() for Windows 10/11, Linux, WSL2, macOS and Darwin; ipconfig in English and Portuguese; ip addr; macOS ifconfig; loopback and netmask lines. All behaved as intended.\n- Every short-answer exercise was tried with spelling variants.\n- All arithmetic was recomputed (0x2a, 0x1f, a7, 3c, af, 465 GiB, 7%, 2 GiB, 12.5 MB/s, 64.2 GB / 59.8 GiB), and the int()/isdigit()/isdecimal()/\\d claims in level 9 were confirmed in Python 3.13.\n- Em dashes and Brazilian vocabulary were searched for: none found.\n\nWeb-checked facts: ChoiceJacking (USENIX Security 2025, TU Graz, iOS 18.4, Android 15, Samsung caveat), CompTIA's six troubleshooting steps, default MAC randomisation on Android 10+ and iOS 14+, the iOS Control Center Bluetooth behaviour, the Teams unbundling, and the Windows 11 platform bug. RFC 1918 ranges, df -h units, the Windows/Linux/macOS commands and the Thunderbolt/DMA claims were checked against my own knowledge of the primary documentation, not fetched.\n\nNot checked: link liveness. The session proxy blocks Wikipedia, YouTube, IBM, Cloudflare and the other link hosts, so I could only confirm that the 9 roadmap-derived links match the local roadmap clone.\n\nVerdict rationale: no factual error and no wrong answer key was found. \"needs_work\" is for a narrow set of fixes: level 9 runs about twice the lesson time target, and three code exercises have check gaps that let wrong code pass.",
 "verdict": "needs_work",
 "findings": [
  {
   "severity": "major",
   "level": "m01-n009",
   "kind": "pedagogy",
   "description": "The lesson is about twice the 10 to 15 minute target and exceeds the '2 or 3 cards' structure of requisitos section 3. It has 4 dense cards (464 words) and 8 exercises (766 words of prompts and explanations), including a code exercise with 17 checks and a mission that asks for three separate values. The code exercise also depends on Unicode digit classes (the superscript two, Arabic-Indic digits, isdigit vs isdecimal) that no card teaches; only hints 3 to 5 cover them. Card 1 mixes three concepts: IPv4 format, private ranges and input validation. Estimated time is 25 to 35 minutes.",
   "suggestion": "Keep is_valid_ipv4 but narrow it to the core: four parts, ASCII digits only, 0 to 255, signs and spaces rejected. Move the superscript and other-alphabet cases out of the checks and into the explanation, or keep one and teach it in a card. Move the input-validation paragraph out of card 1. Have the mission ask only for the IPv4 line and leave gateway and DNS to the world boss, which already asks for them.",
   "source": "docs/requisitos.md section 3 (lesson: 10 to 15 minutes, two or three cards, 4 to 8 exercises) and LIC-01"
  },
  {
   "severity": "minor",
   "level": "m01-n009",
   "kind": "exercise",
   "description": "is_valid_ipv4 checks the 0 to 255 range only on the first octet ('256.1.1.1'). A solution that validates the characters of every part but the range of only parts[0] passes all 17 checks (confirmed by running it).",
   "suggestion": "Add a check with the out-of-range value in another position, for example args [\"1.2.3.256\"] expected false, and one such as [\"10.300.0.1\"].",
   "source": "Executed: /tmp/claude-0/s/824332470104/scratchpad/wf/content-r3/check.py (WRONG_only_first_range passed)"
  },
  {
   "severity": "minor",
   "level": "m01-n003",
   "kind": "exercise",
   "description": "byte_to_hex is checked only with 0, 10, 16, 171 and 255, so the hex digits 2 to 9 and c, d, e are never exercised. Two solutions with a wrong lookup table ('0123456789abedcf' and '0123546789abcdef') pass every check.",
   "suggestion": "Add two or three checks that cover the remaining digits, for example 222 -> \"de\", 156 -> \"9c\", 71 -> \"47\" and 35 -> \"23\".",
   "source": "Executed: check.py (WRONG_table_swapped_cde and WRONG_table_digits passed)"
  },
  {
   "severity": "minor",
   "level": "m01-n005",
   "kind": "exercise",
   "description": "normalise_mac accepts a solution that tests each character with c.isdigit() or c in 'abcdef'. That solution wrongly accepts non-ASCII digits such as the superscript two or Arabic-Indic digits, which the prompt excludes ('0 a 9 e a a f'). The trap is taught only later, in level 9.",
   "suggestion": "Either add a check with a non-ASCII digit in a group (expected \"\"), or leave it and say in the level 9 explanation that the level 5 tool has the same weakness. The first is more consistent with the strict wording of the prompt.",
   "source": "Executed: check.py (WRONG_isdigit_alpha passed)"
  },
  {
   "severity": "minor",
   "level": "m01-n007",
   "kind": "exercise",
   "description": "The last hint of both paste missions contains a complete string that passes validation ('Linux-6.8.0-45-generic-x86_64-with-glibc2.39' and '64196116480'). A learner can paste the hint without running anything.",
   "suggestion": "Describe the shape without a full literal, for example 'começa por Windows-, Linux- ou macOS-, seguido da versão' and 'uma linha só com algarismos, com 10 ou mais dígitos num disco normal'.",
   "source": "docs/requisitos.md COD-05 and MIS-02; pattern behaviour confirmed with check.py"
  },
  {
   "severity": "minor",
   "level": "m01-n007",
   "kind": "pedagogy",
   "description": "4 cards (454 words) and 8 exercises with 3 missions that each require leaving the game. This is at or slightly over the 15 minute limit and above the '2 or 3 cards' rule. Levels 1, 3 and 4 also have 4 cards.",
   "suggestion": "Merge 'Espaço em disco' into the processes card, or drop one mission (the confirm-only top mission is the weakest check). For levels 1, 3 and 4, either accept 4 cards and update requisitos section 3, or merge the shortest two.",
   "source": "docs/requisitos.md section 3"
  },
  {
   "severity": "minor",
   "level": "m01-n003",
   "kind": "pedagogy",
   "description": "The code exercises in levels 3, 5 and 9 assume Python (//, %, indexing, split, loops, str methods), which no World 1 card teaches. The prompts say 'Precisas só de Python básico', but the prerequisite is stated nowhere in the world.",
   "suggestion": "State the prerequisite once, in the first card of level 3 ('os exercícios de código assumem Python básico: funções, ciclos e textos'), with a link to the official Python tutorial in the level's links.",
   "source": "https://docs.python.org/3/tutorial/"
  },
  {
   "severity": "minor",
   "level": "m01-n004",
   "kind": "fact",
   "description": "The Ethernet card says that listening to a wired network needs physical access to the cable, a socket or the network equipment. That is incomplete: a machine already on the same LAN (for example one compromised remotely) can intercept other hosts' traffic by ARP cache poisoning, with no physical access. The true/false answer stays correct, but the card leaves the impression that wired traffic is safe from anyone not physically present.",
   "suggestion": "Add one sentence: 'Quem já está dentro da rede (por exemplo um computador comprometido) também pode desviar tráfego de outras máquinas; vês como no Mundo 3.'",
   "source": "https://attack.mitre.org/techniques/T1557/002/"
  },
  {
   "severity": "minor",
   "level": "m01-n008",
   "kind": "fact",
   "description": "Teams is listed as part of Microsoft 365, and exercise 1 asks which suite Outlook, OneDrive and Teams belong to. Since 1 October 2023 the Microsoft 365 and Office 365 business suites are sold without Teams in the EEA and Switzerland, and the European Commission made that binding on 12 September 2025. For a learner in Portugal the claim is no longer strictly true for company subscriptions, although Teams is still marketed as a Microsoft 365 app and 'Microsoft 365' is the only defensible option in the exercise.",
   "suggestion": "Replace Teams with PowerPoint in the exercise prompt (Outlook, OneDrive, PowerPoint), or add to the card: 'o Teams, que na Europa se vende também à parte'.",
   "source": "https://blogs.microsoft.com/eupolicy/2023/08/31/european-competition-teams-office-microsoft-365/ and https://www.microsoft.com/en-us/microsoft-365/blog/2025/09/12/evolving-our-productivity-offerings-to-resolve-european-competition-concerns-about-teams/"
  },
  {
   "severity": "minor",
   "level": "m01-n006",
   "kind": "pedagogy",
   "description": "Exercise 7 (windows opening, mouse moving by itself) says in its explanation that isolating the machine is a decision for whoever investigates. Many organisations instruct users to disconnect the network immediately while leaving the machine powered on, and with an attacker visibly in control that is defensible. The marked answer is still the only correct option offered, but the explanation teaches an absolute rule where practice varies.",
   "suggestion": "Reword the last sentence: 'Segue o procedimento da tua organização: muitas pedem que desligues o cabo de rede ou o WiFi sem desligar a máquina. Desligá-la ou reiniciá-la é que nunca, sem ordem de quem investiga.'",
   "source": "NIST SP 800-61 (incident handling: containment and evidence preservation), https://csrc.nist.gov/pubs/sp/800/61/r2/final"
  },
  {
   "severity": "minor",
   "level": "m01-n006",
   "kind": "pedagogy",
   "description": "The six-step method is CompTIA's troubleshooting methodology (the content matches it step by step), but the level never names its origin. Its links are Wikipedia, a video and the roadmap home page, which duplicates nothing useful for this topic.",
   "suggestion": "Name the source in the first card ('é o método do CompTIA A+') and replace the generic roadmap.sh link with CompTIA's own page.",
   "source": "https://www.comptia.org/en-us/blog/use-a-troubleshooting-methodology-for-more-efficient-it-support"
  },
  {
   "severity": "minor",
   "level": "m01-n008",
   "kind": "exercise",
   "description": "The MFA short answer rejects reasonable names: '2SV', 'two-step verification', 'verificação em dois passos' (the name Google and Microsoft use in their own settings, which the level 10 boss sends the learner to) and 'autenticação em dois fatores'. Other short answers reject minor variants: level 1 rejects 'MAC-address' and 'Media Access Control address'; level 5 exercise 2 rejects '6 B'; level 2 rejects 'near field communication' although level 4 accepts the expanded form of DMA.",
   "suggestion": "Add those spellings to the answers lists. For level 8 also add 'verificação em duas etapas', 'two step verification' and '2-step verification'.",
   "source": "Executed: check.py short-answer section; Google names the feature '2-Step Verification' at https://support.google.com/accounts/answer/185839"
  },
  {
   "severity": "minor",
   "level": "m01-n009",
   "kind": "fact",
   "description": "Card 4 says that with no ping reply from the default gateway 'o problema está entre o teu computador e o router'. Some routers are configured not to answer ICMP echo, so no reply is strong evidence, not proof.",
   "suggestion": "Soften to 'o problema está, quase de certeza, entre o teu computador e o router (há routers configurados para não responder ao ping)'.",
   "source": "RFC 1122 section 3.2.2.6 requires hosts to implement echo, but routers and firewalls commonly filter it: https://www.rfc-editor.org/rfc/rfc1122"
  },
  {
   "severity": "minor",
   "level": "m01-n010",
   "kind": "pedagogy",
   "description": "The world boss uses levels 1, 2, 4, 6, 7, 8 and 9 well, but nothing in it requires level 3 (units and hex). It also asks for 'contas de utilizador da máquina', which no level taught; only Windows gets a command (net user).",
   "suggestion": "Add to the storage item 'indica a capacidade em GB e em GiB e explica a diferença', and to the network item 'o MAC address de cada interface (podes mascarar os últimos 3 bytes)'. Give the Linux and macOS equivalents for local accounts (getent passwd, dscl . list /Users), or drop that item until World 2.",
   "source": "docs/requisitos.md BOS-01 and section 3 (world boss uses everything before it)"
  },
  {
   "severity": "minor",
   "level": "m01-n005",
   "kind": "pedagogy",
   "description": "Hints 1 and 2 of normalise_mac together name every building block in order (lower, replace, split(\":\"), count the groups, check the length). Only the character test is left to the learner. For a zone boss meant to be done unaided, that is close to the full solution.",
   "suggestion": "Keep hint 1 as a question ('Como pões todos os textos no mesmo formato antes de os validar?') and name the methods only in hint 2.",
   "source": "docs/requisitos.md COD-05"
  },
  {
   "severity": "minor",
   "level": "m01-n003",
   "kind": "pedagogy",
   "description": "Level 3 (bits and hex) sits between the two 'Connection Types' lessons (2 wireless, 4 wired), which breaks the topic flow. Level 4 uses nothing from level 3.",
   "suggestion": "Swap levels 3 and 4 so the two connection lessons are adjacent and hex comes right before the boss that uses it, or leave it and say so in the level 3 opening card.",
   "source": "Structure of conteudo/mundo-01 (roadmap field of levels 2 and 4 is the same topic)"
  }
 ],
 "unverified": [
  "Whether the 26 links in the level files are live and point to what their labels say. The session proxy blocks those hosts. The 9 links taken from the roadmap match the local clone; the Wikipedia, Microsoft Learn, freedesktop, Cloudflare and the Crash Course video 1GSjbWt0c9M links were not opened.",
  "m01-n007 mission 1 explanation: 'Em Windows, versões antigas do Python mostram o Windows 11 como 10'. The bug is real (bpo-45382, https://bugs.python.org/issue45382) and Python 3.12 reports Windows-11, but I could not pin down the exact release that fixed it, so 'versões antigas' cannot be made more precise.",
  "m01-n001 card 3: 'o Windows também o permite, como opção' (random hardware addresses, off by default). From memory of Microsoft's documentation; not fetched.",
  "m01-n002: the claim that on some phones the quick toggle only disconnects accessories. Confirmed for iPhone through press and Apple Community posts; Apple's own support article was not retrieved, and I did not confirm any Android phone that behaves this way.",
  "m01-n004 and m01-n005: 'a Google [corrigiu] no Android 15'. Confirmed through Kaspersky and press coverage of the paper, not from an Android security bulletin. The same sources say Samsung One UI 7 on Android 15 remained exposed, which the level's wording ('nos outros fabricantes depende das atualizações de cada um') already allows for.",
  "The exact list of nodes under 'Fundamental IT Skills' on roadmap.sh. The local clone has the content files but no layout file, so the section membership used in the coverage comparison comes from my memory of the roadmap.",
  "macOS and Windows command output for the level 7 and 9 missions was simulated from documented formats, not captured on real machines. Only the Linux output was produced for real."
 ],
 "coverage": "Section 'Fundamental IT Skills' (World 1), with the topic list taken from the local content files and my memory of the roadmap layout.\n\nCovered:\n- Computer Hardware Components: level 1 (CPU, RAM, storage, motherboard, firmware, NIC and MAC address, physical access).\n- Connection Types and their function: level 2 (wireless) and level 4 (Ethernet, USB, HDMI/DisplayPort, USB-C, Thunderbolt).\n- NFC, WiFi, Bluetooth, Infrared: level 2.\n- OS-Independent Troubleshooting: level 6 (method) and level 7 (hostname, versions, processes, uptime, logs, disk); ping and nslookup come in level 9.\n- Understand Basics of Popular Suites, with iCloud, Google Suite and MS Office Suite: level 8, plus MFA, sharing and credential stuffing.\n- Basics of Computer Networking: level 9 (IPv4, private ranges, router, default gateway, NAT, DNS, basic tests).\n- Level 3 (bits, bytes, units, hex) is a declared prerequisite outside the roadmap. Level 5 (zone boss) uses levels 1 to 4; level 10 (world boss) uses all levels except level 3.\n\nMissing or thin, measured against the roadmap topic texts:\n- Hardware: input/output devices and peripherals are not mentioned.\n- Connection types: fibre-optic and cellular connections are absent.\n- Bluetooth: the named attacks (bluejacking, bluesnarfing, bluebugging) are absent. WiFi: the 2.4/5 GHz bands and the IEEE 802.11 standards are absent.\n- Troubleshooting: traceroute is named in the roadmap text and not covered (ping is).\n- Suites: LibreOffice is not mentioned; PowerPoint/Slides are not mentioned; iCloud Find My and Keychain are not mentioned.\n- Networking basics: switches, LAN vs WAN, topologies, TCP/IP as a protocol family and subnetting are absent. Level 9 defers IPv6 and CIDR to World 3 explicitly, but says nothing about the others.\nNone of these gaps is a blocker for World 1; most belong naturally to World 3. A one-line pointer in the relevant card would close them.\n\nLanguage: European Portuguese throughout, technical terms in English, no em dashes, no Brazilian forms found. Terminology is consistent (WiFi, MAC address, default gateway, palavra-passe, cópia de segurança, início de sessão). No language findings."
}
```
