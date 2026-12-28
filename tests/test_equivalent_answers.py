"""Respostas escritas de outra maneira: as que fazem o mesmo contam, as parecidas que não fazem não contam."""

import unittest
from pathlib import Path

from cyberjogo import content, grading

LEVELS = {level.number: level for level in content.load_levels(Path(__file__).resolve().parent.parent / "conteudo" / "devops")}
CASES = {   # (nível, exercício): (certas, erradas)
    (1, 1): (["echo $PWD", "pwd -P"], ["echo PWD", "ls"]),
    (1, 3): (["du --summarize --human-readable /var/log/*"], ["du -s /var/log", "du -sh /var"]),
    (1, 5): (["tail /var/log/merenda/app.log -n 5"], ["tail /var/log/merenda/app.log", "tail /var/log/merenda/app.log -n 50"]),
    (2, 2): (["chmod u+x ~/deploy.sh"], ["chmod +x ~/deploy.sh", "chmod 777 ~/deploy.sh"]),
    (3, 4): (["journalctl -u merenda | tail -n 20"], ["journalctl | tail -n 20", "journalctl -u merenda | tail"]),
    (5, 1): (["journalctl -u merenda | tail -20"], ["journalctl -u merenda | head -n 20"]),
    (6, 2): (["git diff a33a78e~1 a33a78e", "git show a33a78e -- menu.yaml"], ["git diff a33a78e", "git log a33a78e"]),
    (6, 3): (["git branch corrige-sopa && git switch corrige-sopa"], ["git branch corrige-sopa", "git switch corrige-sopa"]),
    (8, 1): (["python3 -m json.tool < config.json", "cat config.json | python3 -m json.tool"], ["cat config.json", "python3 config.json"]),
    (9, 2): (["declare -x DB_HOST=db1", 'export DB_HOST="db1"', "DB_HOST=db1; export DB_HOST"], ["DB_HOST=db1", "export DB_HOST"]),
    (10, 2): (["git show", "git show HEAD", "git diff HEAD~1 HEAD"], ["git diff", "git show 22d90e9"]),
    (10, 5): (["git revert HEAD", "git revert --no-edit HEAD"], ["git reset --hard HEAD~1", "git revert HEAD~1"]),
    (11, 3): (["curl http://localhost/saude -I"], ["curl http://localhost/saude", "curl -I http://localhost"]),
    (14, 1): (["grep -c ERROR ./app.log", 'grep -c "ERROR" app.log', "grep ERROR app.log | wc -l"], ["grep ERROR app.log", "wc -l app.log"]),
}


class TestEquivalentAnswers(unittest.TestCase):
    def test_what_does_the_same_counts_and_what_does_not_is_refused(self):
        for (number, index), (right, wrong) in CASES.items():
            exercise = LEVELS[number].exercises[index - 1]
            for expected, texts in ((True, right), (False, wrong)):
                for text in texts:
                    with self.subTest(level=number, exercise=index, text=text):
                        self.assertIs(grading.grade(exercise, text), expected)


if __name__ == "__main__":
    unittest.main()
