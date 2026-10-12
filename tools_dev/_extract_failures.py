import io, sys, os, re

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
tmp = sys.argv[1]
txt = open(os.path.join(tmp, 'dalal_tests2.log'), encoding='utf-8', errors='replace').read()
blocks = re.split(r'\n(?=(?:FAIL|ERROR): )', txt)
KEYS = ('AssertionError', 'TypeError', 'AttributeError', 'ImportError', 'ValueError',
        'sqlite3.', 'django.db', 'django.core', 'KeyError', 'NameError', 'IndexError',
        'RuntimeError', 'ModuleNotFoundError', 'ProgrammingError', 'OperationalError',
        'IntegrityError', 'FieldError', 'ZeroDivisionError')
for b in blocks:
    if not b.startswith(('FAIL', 'ERROR')):
        continue
    lines = b.split('\n')
    print('=' * 70)
    print(lines[0])
    shown = 0
    for i, l in enumerate(lines):
        s = l.strip()
        if s.startswith('File "') and 'site-packages' not in s and 'Python314' not in s:
            print(l)
        elif s.startswith(KEYS):
            print(l)
            shown += 1
            if shown >= 1:
                break
