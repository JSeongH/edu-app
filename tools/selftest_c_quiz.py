"""Regression: tilde-fenced lessons must not bypass the inline quiz gate."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import yaml

os.environ['EDU_SUBJECT'] = 'c'
import check_quiz


class InlineQuizGate(unittest.TestCase):
    def test_removing_inline_question_fails_with_either_fence(self):
        chapter, front, body, sections = check_quiz.load_chapter('ch06')
        items = yaml.safe_load((check_quiz.QUIZ / 'ch06.yaml').read_text(encoding='utf-8'))
        items = [q for q in items if q['id'] != 'ch06-i01']
        marker = '::quiz{id="ch06-i01"}'
        with tempfile.TemporaryDirectory() as folder:
            quiz = Path(folder)
            (quiz / 'ch06.yaml').write_text(yaml.safe_dump(items, allow_unicode=True), encoding='utf-8')
            for fence in ['~~~', '```']:
                with self.subTest(fence=fence):
                    revised = {k: v.replace(marker, '').replace('~~~', fence) for k, v in sections.items()}
                    lock = json.loads(check_quiz.LOCK.read_text(encoding='utf-8'))
                    # Predictions are irrelevant to this gate; still provide the
                    # real expected stdout to avoid introducing unrelated errors.
                    outputs = {q['code']: q['choices'][q['answer']] for q in items if q['type'] == 'predict'}
                    with patch.object(check_quiz, 'QUIZ', quiz), \
                         patch.object(check_quiz, 'problems', []), \
                         patch.object(check_quiz, 'load_chapter', return_value=(chapter, copy.deepcopy(front), body.replace(marker, '').replace('~~~', fence), revised)), \
                         patch.object(check_quiz, 'run_c', side_effect=lambda code: (0, outputs[code], [], None)):
                        check_quiz.check('ch06', lock, False)
                        self.assertTrue(any('6-1절에 c 코드가 있는데 절 중간 문항이 없다' in message
                                            for message in check_quiz.problems), check_quiz.problems)


if __name__ == '__main__':
    unittest.main()
