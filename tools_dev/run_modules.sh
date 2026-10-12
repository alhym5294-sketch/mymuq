#!/bin/bash
# Run each properties test module with a hard timeout so a hanging module is
# identified instead of blocking the whole suite.
cd "$(dirname "$0")/.." || exit 1
export PYTHONIOENCODING=utf-8
export DALAL_TEST_DB="$PWD/tools_dev/private_test_db.sqlite3"
MODULES=$(ls properties/test*.py | sed -E 's#properties/##; s#\.py$##')
for m in $MODULES; do
  out="tools_dev/mod_${m}.log"
  start=$SECONDS
  timeout 240 python manage.py test "properties.${m}" \
      --settings=dalal_project.settings_test --keepdb -v 1 > "$out" 2>&1
  rc=$?
  verdict=$(grep -aE "^(OK|FAILED)" "$out" | tail -1)
  echo "rc=$rc secs=$((SECONDS-start)) ${m} :: ${verdict:-NO_RESULT(hang_or_crash)}"
done
