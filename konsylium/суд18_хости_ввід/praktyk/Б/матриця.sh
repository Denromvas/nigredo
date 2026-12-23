#!/bin/bash
# матриця.sh 'ДОЗВОЛИ_JSON_СПИСОК' 'ПЕЧАТКА' → що каже --перевірити (еталон і Атанор)
d=$(mktemp -d /home/claude/суд18/суд/praktyk/Б/вл.XXXX)
echo "{\"дозволено\": $1, \"шаблони_хостів\": true}" > $d/дозволи.json
printf '🜂 「проба」 【%s】\n» 1\n' "$2" > $d/п.ngr
r1=$(NIGREDO_HOME=$d /home/claude/суд18/суд/нгр18_еталон.sh $d/п.ngr --перевірити 2>&1 | head -1 | cut -c1-110); c1=${PIPESTATUS[0]}
r2=$(NIGREDO_HOME=$d /home/claude/суд18/суд/ngr18.sh $d/п.ngr --перевірити 2>&1 | head -1 | cut -c1-110)
printf '%-45s | %-40s | %s\n' "$1" "$2" "$r1"; [ "$r1" != "$r2" ] && echo "   РОЗБІЖНІСТЬ Атанор: $r2"
rm -r $d
