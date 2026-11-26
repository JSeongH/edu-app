"""Compare independently submitted answers only after the solver finishes."""
import hashlib
import json
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def normalize(text):
    return str(text).strip().lower().translate(str.maketrans({'‘': "'", '’': "'", '`': "'", '“': '"', '”': '"'}))


def main():
    submitted = json.loads((HERE / 'blind/answers.json').read_text(encoding='utf-8'))
    hashes = json.loads((HERE / 'source-hashes.json').read_text(encoding='utf-8'))
    changed = [name for name, digest in hashes.items()
               if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    questions = {}
    for path in sorted((ROOT / 'content/c/quiz').glob('ch*.yaml')):
        for question in yaml.safe_load(path.read_text(encoding='utf-8')):
            questions[question['id']] = question
    answers = {}
    duplicates = []
    for item in submitted['answers']:
        if item['id'] in answers:
            duplicates.append(item['id'])
        answers[item['id']] = item
    mismatches, issues = [], []
    for qid, question in questions.items():
        if qid not in answers:
            continue
        row = answers[qid]
        given, expected = row['answer'], question['answer']
        if question['type'] == 'blank':
            match = isinstance(given, str) and normalize(given) in [normalize(a) for a in expected]
        else:
            match = type(given) is type(expected) and given == expected
        if not match:
            mismatches.append({'id': qid, 'given': given, 'expected': expected, 'reason': row.get('reason')})
        if row.get('issues'):
            issues.append({'id': qid, 'issues': row['issues']})
    blind = (HERE / 'blind').resolve()
    outside_reads = [name for name in submitted.get('read_files', [])
                     if not Path(name).resolve().is_relative_to(blind)]
    result = {
        'solver': submitted.get('reader'), 'questions': len(questions), 'submitted': len(answers),
        'missing': sorted(questions.keys() - answers.keys()),
        'unexpected': sorted(answers.keys() - questions.keys()), 'duplicates': duplicates,
        'mismatches': mismatches, 'solver_issues': issues, 'changed_sources': changed,
        'declared_outside_reads': outside_reads,
        'isolation_method': 'fresh context; allowlisted blind files; procedural, not filesystem sandbox',
    }
    (HERE / 'comparison.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
