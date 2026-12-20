# -*- coding: utf-8 -*-
"""Truncate services.py after the first clean `return created` of
capture_metrics_snapshot — everything beyond is duplicated orphan code."""
import io

PATH = r'E:\vv)\SCHOOL_SYS\backend\apps\reporting\services.py'
MARKER = '\n    return created\n            recorded_at=now,'

with io.open(PATH, encoding='utf-8') as f:
    src = f.read()

idx = src.find(MARKER)
if idx < 0:
    print('MARKER NOT FOUND')
    raise SystemExit(1)

cut = idx + len('\n    return created')
cleaned = src[:cut] + '\n'
with io.open(PATH, 'w', encoding='utf-8', newline='') as f:
    f.write(cleaned)

# verify it parses
import ast
ast.parse(cleaned)
print('TRUNCATED at char', cut, '- SYNTAX OK, lines:', cleaned.count('\n'))
