import re

lines = open('views.py', encoding='utf-8').read().split('\n')

for i, line in enumerate(lines):
    m = re.match(r'def (\w+)\(request', line)
    if not m:
        continue
    name = m.group(1)
    # decorators above
    dec = []
    j = i - 1
    while j >= 0 and (lines[j].strip().startswith('@') or lines[j].strip() == ''):
        if lines[j].strip().startswith('@'):
            dec.append(lines[j].strip())
        j -= 1
    decs = ' '.join(dec)
    # body: until next top-level def
    body_lines = []
    k = i + 1
    while k < len(lines) and not re.match(r'def \w+\(', lines[k]):
        body_lines.append(lines[k])
        k += 1
    body = '\n'.join(body_lines[:120])
    mutates = ('.delete()' in body or 'objects.create(' in body
               or re.search(r'\.save\(', body) or 'objects.update(' in body
               or 'objects.bulk_create' in body)
    if not mutates:
        continue
    has_method_guard = ('request.method' in body or 'POST' in body
                        or 'require_POST' in decs or 'require_http_methods' in decs)
    # GET-only decorators are suspicious when mutating
    get_only = 'require_GET' in decs and 'require_POST' not in decs and 'require_http_methods' not in decs
    if get_only or (not has_method_guard and 'require_GET' not in decs):
        print('L%d %s decs=[%s]' % (i + 1, name, decs))
