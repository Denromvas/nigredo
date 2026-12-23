#!/bin/bash
# порівняння ξ і ☂ на виразі: $1 — печатка, далі — вирази
E=${E:-/home/claude/суд19/суд/нгр17_еталон.sh}
SEAL="$1"; shift
for c in "$@"; do
  printf '%s\n← р ξ %s\n» § р 「текст」\n» § р 「повідомлення」\n» § р 「значення」\n» § р 「цикл」\n» § р 「місце」\n' "$SEAL" "$c" > /home/claude/суд19/суд/skeptyk/п/skx.ngr
  printf '%s\n» ☂ %s λe e\n' "$SEAL" "$c" > /home/claude/суд19/суд/skeptyk/п/skc.ngr
  printf '%s\n» %s\n' "$SEAL" "$c" > /home/claude/суд19/суд/skeptyk/п/skn.ngr
  echo "=== $c"; echo "ξ: $($E /home/claude/суд19/суд/skeptyk/п/skx.ngr 2>&1 | tr '\n' '|')"; echo "☂: $($E /home/claude/суд19/суд/skeptyk/п/skc.ngr 2>&1| tr '\n' '|')"; $E /home/claude/суд19/суд/skeptyk/п/skn.ngr >/dev/null 2>/home/claude/суд19/суд/skeptyk/п/skn.err; echo "без: код $? $(tail -1 /home/claude/суд19/суд/skeptyk/п/skn.err)"
done
