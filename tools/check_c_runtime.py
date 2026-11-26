"""C course execution audit; C17 by default, explicit legacy MSVC fallback.

Run from the repository: python -X utf8 tools/check_c_runtime.py
EDU_C_COMPILER may select gcc, clang or zig. --msvc-legacy requires a VS
Developer Prompt and NEVER counts as the C17 gate. Only trusted repo code runs.
Reports and generated executables stay in ignored review/tmp/c-runtime-*.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from check_c_snippets import code_blocks

CONTENT = ROOT / 'content/c'
EXERCISES = ROOT / 'site/public/exercises/c'
RESULTS = []


def record(name, ok, detail=''):
    RESULTS.append(dict(name=name, passed=bool(ok), detail=detail))
    print(('PASS ' if ok else 'FAIL ') + name + (': ' + detail if not ok else ''), flush=True)


class Runner:
    def __init__(self, legacy):
        self.legacy = legacy
        self.compiler = shutil.which('cl') if legacy else (
            os.environ.get('EDU_C_COMPILER') or shutil.which('gcc') or shutil.which('clang'))
        if not self.compiler:
            raise SystemExit('Compiler unavailable. No execution results or C17 pass claimed.')
        (ROOT / 'review/tmp').mkdir(exist_ok=True)
        self.work = Path(tempfile.mkdtemp(prefix='c-runtime-', dir=ROOT / 'review/tmp'))
        self.serial = 0

    def build(self, source, extra=None):
        self.serial += 1
        folder = self.work / str(self.serial)
        folder.mkdir()
        files = {'main.c': source, **(extra or {})}
        for name, value in files.items():
            encoding = 'utf-8-sig' if self.legacy and name.endswith(('.c', '.h')) else 'utf-8'
            (folder / name).write_text(value, encoding=encoding, newline='\n')
        exe = folder / ('check.exe' if os.name == 'nt' else 'check')
        sources = [name for name in files if name.endswith('.c')]
        if self.legacy:
            # VS2017's charset validator reports C4819 with code page 0 in this
            # runner. Keep UTF-8 decoding/encoding, disable only that validator;
            # VS2017 may still emit CP949; the legacy decoder handles it explicitly.
            cmd = [self.compiler, '/nologo', '/TC', '/utf-8', '/validate-charset-', '/W4', '/WX',
                   '/D_CRT_SECURE_NO_WARNINGS', *sources, '/Fe:' + str(exe)]
        else:
            driver = [self.compiler, 'cc'] if Path(self.compiler).stem.lower() == 'zig' else [self.compiler]
            cmd = [*driver, '-std=c17', '-Wall', '-Wextra', '-Werror', '-pedantic', *sources, '-o', str(exe)]
        result = subprocess.run(cmd, cwd=folder, capture_output=True, timeout=120)
        if result.returncode:
            raise RuntimeError((result.stdout + result.stderr).decode('utf-8', errors='replace'))
        return exe

    def run(self, exe, args=(), stdin='', env=None):
        result = subprocess.run([str(exe), *args], cwd=exe.parent, input=stdin.encode('utf-8'),
                                capture_output=True, timeout=10, env={**os.environ, **(env or {})})
        def decode(data):
            try:
                return data.decode('utf-8').replace('\r\n', '\n')
            except UnicodeDecodeError:
                if not self.legacy:
                    raise
                return data.decode('cp949').replace('\r\n', '\n')
        result.stdout, result.stderr = decode(result.stdout), decode(result.stderr)
        return result

    def check(self, name, source, expected, extra=None, stdin='', status=0):
        try:
            exe = self.build(source, extra)
            result = self.run(exe, stdin=stdin)
            record(name, result.returncode == status and result.stdout == expected and not result.stderr,
                   repr((result.returncode, result.stdout, result.stderr)))
            return exe
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            record(name, False, str(exc))
            return None


def read(path):
    return path.read_text(encoding='utf-8')


def examples(runner):
    for chapter in sorted(CONTENT.glob('ch*.md')):
        blocks = list(code_blocks(read(chapter)))
        for i, (line, tag, source) in enumerate(blocks):
            if tag == 'c':
                if i + 1 >= len(blocks) or blocks[i + 1][1] != 'output':
                    record(f'{chapter.stem}:{line}', False, 'Missing output block')
                else:
                    runner.check(f'{chapter.stem}:{line}', source, blocks[i + 1][2])
    # Run the actual schema/source/revision checker with the selected backend.
    # This is labelled legacy when cl is used; the normal C17 checker is unchanged.
    os.environ['EDU_SUBJECT'] = 'c'
    import check_quiz
    def run_source(source):
        try:
            result = runner.run(runner.build(source))
            return result.returncode, result.stdout, result.stderr.splitlines(), None
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            return None, '', [], str(exc)
    check_quiz.run_c = run_source
    lock = json.loads(read(CONTENT / 'quiz/quiz.lock.json'))
    for chapter in sorted(CONTENT.glob('quiz/ch*.yaml')):
        check_quiz.check(chapter.stem, lock, False)
    record('quiz schema/source/revision and 44 predictions', not check_quiz.problems,
           '\n'.join(check_quiz.problems))
    # Do not update the committed lock when any check has failed.
    if not check_quiz.problems:
        (CONTENT / 'quiz/quiz.lock.json').write_text(
            json.dumps(dict(sorted(lock.items())), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


EXPECTED = [
    ['Build\nRun\n'],
    ['before=4\nafter=6\n', 'zone=C weight=1.25 kg\n', 'saved=12\nupdated=18\n'],
    ['boxes=4 left=1\n', 'in range\n', 'high\n'],
    ['total=10\n', 'total=9\n', '2 4\n3 9\n4 16\nrows=3\n'],
    ['total=15\n', 'perimeter=14\n', 'count=3\n'],
    ['Build\nRun\nsum=22\n', 'Build\nRun\nmax=-3\n', 'Build\nRun\nsum=9\nmax=3\n'],
    ['Build\nname=Mina\n', 'Build\nread=Min Seo\n', 'Build\nname=[Min Seo]\n'],
    ['Build\nvalue=15\n', 'Build\nscore=77\n', 'Build\nvalue=30\nempty=1\n'],
    ['Build\nC 30\n', 'Build\ntotal=75\n', 'Build\ndone=2\n'],
    ['Build\ntotal=60\n', 'Build\nstart=0\ntotal=6\n', 'Build\n10 20 30 40\n'],
    ['', 'Ada 87\n', 'count=1 total=87\n'],
    ['total=60\n'] * 3,
    ['ok=0 value=9\nok=1 value=2500\n', 'total=2000\n', 'count=2 total=2000\n'],
]


def solutions(runner):
    for ch, outputs in enumerate(EXPECTED):
        for number, expected in enumerate(outputs, 1):
            path = EXERCISES / f'ch{ch:02d}/해설{number:02d}.c'
            extra = {}
            if ch == 10:
                extra['scores.txt'] = 'Ada 87\n'
            if ch == 11:
                shared = EXERCISES / 'shared/ch11'
                extra['study.h'] = read(shared / 'study.h')
                extra['support.c'] = read(shared / ('main.c' if number == 2 else 'study.c'))
            if ch == 12:
                shared = EXERCISES / 'shared/ch12'
                extra.update({name: read(shared / name) for name in ['ledger.h', 'ledger.c']})
            exe = runner.check(f'solution ch{ch:02d}/{number}', read(path), expected, extra,
                               'Min Seo\n' if ch == 6 and number > 1 else '')
            if exe and ch == 10 and number == 1:
                record('ch10 written file', read(exe.parent / 'scores.txt') == 'Ada 87\n')
            if exe and ch == 6 and number > 1:
                result = runner.run(exe)
                record(f'ch06/{number} EOF', result.returncode == 1 and
                       result.stdout == 'Build\n입력을 읽지 못했습니다.\n',
                       repr((result.returncode, result.stdout, result.stderr)))


ALLOC = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
int audit_calls, audit_live, audit_fail;
void *audit_malloc(size_t n) {
    void *p;
    if (++audit_calls == audit_fail) return NULL;
    p = malloc(n); if (p != NULL) audit_live++; return p;
}
void *audit_calloc(size_t n, size_t s) {
    void *p;
    if (++audit_calls == audit_fail) return NULL;
    p = calloc(n, s); if (p != NULL) audit_live++; return p;
}
void *audit_realloc(void *p, size_t n) {
    assert(p != NULL && n > 0);
    if (++audit_calls == audit_fail) return NULL;
    return realloc(p, n);
}
void audit_free(void *p) {
    if (p != NULL) { assert(audit_live > 0); audit_live--; }
    free(p);
}
#define malloc audit_malloc
#define calloc audit_calloc
#define realloc audit_realloc
#define free audit_free
#define main lesson_main
'''
ALLOC_END = r'''
#undef main
int main(int argc, char **argv) {
    int result;
    assert(argc == 2);
    audit_fail = atoi(argv[1]);
    result = lesson_main();
    assert(audit_live == 0);
    assert(audit_calls >= audit_fail);
    return result;
}
'''


def allocation_failures(runner):
    chapter = next(CONTENT.glob('ch09_*.md'))
    sources = [(f'example:{line}', src) for line, tag, src in code_blocks(read(chapter)) if tag == 'c']
    sources += [(p.name, read(p)) for p in sorted((EXERCISES / 'ch09').glob('해설*.c'))]
    for name, src in sources:
        try:
            exe = runner.build(ALLOC + src + ALLOC_END)
            for fail in range(1, 3 if 'realloc(' in src else 2):
                result = runner.run(exe, [str(fail)])
                message = 'resize failed\n' if fail == 2 else 'allocation failed\n'
                record(f'allocation {name} call {fail}', result.returncode == 1 and
                       result.stdout.endswith(message) and not result.stderr,
                       repr((result.returncode, result.stdout, result.stderr)))
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            record('allocation ' + name, False, str(exc))


def ledger_cases(runner):
    shared = EXERCISES / 'shared/ch12'
    exe = runner.build(read(shared / 'main.c'), {name: read(shared / name) for name in ['ledger.c', 'ledger.h']})
    file = exe.parent / 'expenses.txt'
    def command(name, args, status, expected=None, preserve=False):
        before = file.read_bytes() if preserve else None
        result = runner.run(exe, args)
        ok = result.returncode == status and (expected is None or result.stdout == expected)
        if status == 0:
            ok = ok and not result.stderr
        else:
            ok = ok and bool(result.stderr) and not result.stdout
        if preserve:
            ok = ok and before == file.read_bytes()
        record('ledger ' + name, ok, repr((result.returncode, result.stdout, result.stderr)))
    command('missing', ['list'], 1)
    command('init', ['init'], 0, 'ready\n')
    command('empty', ['list'], 0, 'count=0 total=0\n')
    command('add1', ['add', 'food', '001200'], 0, 'added\n')
    command('add2', ['add', 'bus', '800'], 0, 'added\n')
    command('restart', ['list'], 0, 'food 1200\nbus 800\ncount=2 total=2000\n')
    command('init preserves', ['init'], 0, 'ready\n', True)
    for value in ['', '0', '-1', '+1', '1.2', '1,200', '1200x', ' 1', '1 ', '1000001', '9' * 100]:
        command('reject amount ' + repr(value), ['add', 'food', value], 2, preserve=True)
    for label in ['', 'a' * 20, 'a1', 'a b', '가']:
        command('reject label ' + repr(label), ['add', label, '1'], 2, preserve=True)
    for value in ['1', '1000000']:
        command('boundary ' + value, ['add', 'a' * 19, value], 0, 'added\n')
    invalid = [b'\n', b'food 1', b'food\n', b'food  1\n', b'food\t1\n', b'food 1 x\n',
               b'x' * 100 + b' 1\n', b'food 0\n', b'food 1000001\n', b'food\x00 1\n',
               b'food 1\n\x00junk\n', b'food 1\n\x1ajunk\n']
    for i, data in enumerate(invalid):
        file.write_bytes(data)
        command(f'bad file {i}', ['add', 'bus', '1'], 1, preserve=True)
    file.write_bytes(b'food 1\r\nbus 2\r\n')
    command('CRLF', ['list'], 0, 'food 1\nbus 2\ncount=2 total=3\n')
    file.write_text('food 1000000\n' * 99, encoding='ascii')
    command('99 to 100', ['add', 'food', '1000000'], 0, 'added\n')
    command('full', ['add', 'food', '1'], 1, preserve=True)
    command('max total', ['list'], 0, 'food 1000000\n' * 100 + 'count=100 total=100000000\n')
    file.write_text('food 1\n' * 101, encoding='ascii')
    command('oversize file', ['list'], 1)


IO_SHIM = r'''
#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <string.h>
#include <assert.h>
FILE *audit_streams[4];
int audit_errors[4], audit_opened, audit_closed, audit_hits;
int audit_open_calls, audit_read_calls, audit_write_calls, audit_close_calls;
int audit_index(FILE *f) {
    int i;
    for (i = 0; i < 4; i++) if (audit_streams[i] == f) return i;
    assert(0); return 0;
}
int audit_trigger(const char *kind, int call) {
    const char *mode = getenv("FI_MODE"), *at = getenv("FI_AT");
    if (mode && at && strcmp(mode, kind) == 0 && call == atoi(at)) {
        audit_hits++; return 1;
    }
    return 0;
}
FILE *audit_fopen(const char *path, const char *mode) {
    FILE *f; int i;
    if (audit_trigger("open", ++audit_open_calls)) return NULL;
    f = fopen(path, mode);
    if (f) {
        for (i = 0; i < 4; i++) if (!audit_streams[i]) {
            audit_streams[i] = f; audit_errors[i] = 0; audit_opened++; return f;
        }
        assert(0);
    }
    return f;
}
int audit_fclose(FILE *f) {
    int i = audit_index(f), result;
    audit_streams[i] = NULL;
    result = fclose(f); audit_closed++;
    if (audit_trigger("close", ++audit_close_calls)) return EOF;
    return result;
}
int audit_ferror(FILE *f) { return audit_errors[audit_index(f)] || ferror(f); }
char *audit_fgets(char *text, int size, FILE *f) {
    if (audit_trigger("read", ++audit_read_calls)) {
        audit_errors[audit_index(f)] = 1; return NULL;
    }
    return fgets(text, size, f);
}
int audit_fscanf(FILE *f, const char *format, ...) {
    va_list args; int result;
    ++audit_read_calls;
    if (audit_trigger("read", audit_read_calls)) {
        audit_errors[audit_index(f)] = 1; return EOF;
    }
    va_start(args, format);
    if (audit_trigger("partial", audit_read_calls)) {
        /* The ch10 format has a char buffer first; one conversion succeeded. */
        char *name = va_arg(args, char *);
        strcpy(name, "Ada");
        audit_errors[audit_index(f)] = 1;
        result = 1;
    } else result = vfscanf(f, format, args);
    va_end(args); return result;
}
int audit_fprintf(FILE *f, const char *format, ...) {
    va_list args; int result;
    if (audit_trigger("write", ++audit_write_calls)) {
        audit_errors[audit_index(f)] = 1; return -1;
    }
    va_start(args, format); result = vfprintf(f, format, args); va_end(args);
    return result;
}
#define fopen audit_fopen
#define fclose audit_fclose
#define fgets audit_fgets
#define fscanf audit_fscanf
#define fprintf audit_fprintf
#define ferror audit_ferror
'''
IO_END = r'''
#undef main
int main(void) {
    int result = lesson_main();
    assert(audit_opened == audit_closed);
    assert(audit_hits == 1);
    return result;
}
'''
LEDGER_IO_DRIVER = r'''
int main(int argc, char **argv) {
    Ledger data, before;
    LedgerResult result;
    assert(argc == 2);
    memset(&data, 0x5a, sizeof data);
    memcpy(&before, &data, sizeof data);
    if (strcmp(argv[1], "load") == 0) {
        result = ledger_load("expenses.txt", &data);
        assert(memcmp(&before, &data, sizeof data) == 0);
    } else result = ledger_add("expenses.txt", "bus", 800);
    assert(result == LEDGER_IO);
    assert(audit_hits == 1);
    assert(audit_opened == audit_closed);
    return 0;
}
'''


def io_failures(runner):
    # Fault injection models the standard API's error return and indicator.
    # It does not claim a physical disk failure or atomic write guarantee.
    for number, cases in [
        (1, [('open', 1), ('write', 1), ('close', 1)]),
        (2, [('open', 1), ('read', 1), ('partial', 1), ('close', 1)]),
        (3, [('open', 1), ('read', 1), ('read', 2), ('partial', 1), ('close', 1)]),
    ]:
        src = read(EXERCISES / f'ch10/해설{number:02d}.c')
        exe = runner.build(IO_SHIM + '\n#define main lesson_main\n' + src + IO_END)
        for mode, at in cases:
            (exe.parent / 'scores.txt').write_text('Ada 87\n', encoding='ascii')
            result = runner.run(exe, env={'FI_MODE': mode, 'FI_AT': str(at)})
            ok = result.returncode == 1 and not result.stderr
            if number == 2 and mode in ['read', 'partial']:
                ok = ok and result.stdout == 'read error\n'
            record(f'ch10/{number} injected {mode}:{at}', ok,
                   repr((result.returncode, result.stdout, result.stderr)))
    shared = EXERCISES / 'shared/ch12'
    exe = runner.build(IO_SHIM + read(shared / 'ledger.c') + LEDGER_IO_DRIVER,
                       {'ledger.h': read(shared / 'ledger.h')})
    for action, cases in [
        ('load', [('open', 1), ('read', 1), ('read', 2), ('close', 1)]),
        ('add', [('open', 1), ('read', 1), ('read', 2), ('close', 1),
                 ('open', 2), ('write', 1), ('close', 2)]),
    ]:
        for mode, at in cases:
            file = exe.parent / 'expenses.txt'
            file.write_bytes(b'food 1200\n')
            before = file.read_bytes()
            result = runner.run(exe, [action], env={'FI_MODE': mode, 'FI_AT': str(at)})
            ok = result.returncode == 0 and not result.stdout and not result.stderr
            if action == 'load' or mode in ['open', 'read'] or (mode == 'close' and at == 1):
                ok = ok and before == file.read_bytes()
            record(f'ledger {action} injected {mode}:{at}', ok,
                   repr((result.returncode, result.stdout, result.stderr)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--msvc-legacy', action='store_true')
    parser.add_argument('--phase', choices=['examples', 'solutions', 'allocation', 'ledger', 'io'], action='append')
    args = parser.parse_args()
    runner = Runner(args.msvc_legacy)
    mode = 'MSVC legacy (NOT C17)' if args.msvc_legacy else 'C17 strict warnings'
    print(mode + ' — ' + runner.compiler, flush=True)
    try:
        phases = args.phase or ['examples', 'solutions', 'allocation', 'ledger', 'io']
        for phase in phases:
            {'examples': examples, 'solutions': solutions, 'allocation': allocation_failures,
             'ledger': ledger_cases, 'io': io_failures}[phase](runner)
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        record('audit interrupted', False, str(exc))
    paths = [*CONTENT.glob('ch*.md'), *CONTENT.glob('quiz/ch*.yaml'), *EXERCISES.rglob('*.c'),
             *EXERCISES.rglob('*.h'), Path(__file__), ROOT / 'tools/check_quiz.py', ROOT / 'tools/check_c_snippets.py']
    report = dict(mode=mode, compiler=runner.compiler, results=RESULTS,
                  hashes={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    (runner.work / 'results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    failed = sum(not row['passed'] for row in RESULTS)
    print(f'{len(RESULTS)} checks; {failed} failed; report: {runner.work / "results.json"}', flush=True)
    raise SystemExit(1 if failed else 0)


if __name__ == '__main__':
    main()
