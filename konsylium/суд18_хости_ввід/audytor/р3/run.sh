#!/bin/sh
# run.sh r2|new|ath ПРОГРАМА …  — без проксі середовища (r2 — заморожена2, new — ../нгр18_еталон.sh = заморожена3)
v=$1; shift
case $v in
 r2) c="python3 /home/claude/суд18/заморожена2/interpreter/ngr.py";;
 new) c="/home/claude/суд18/суд/нгр18_еталон.sh";;
 ath) c="/home/claude/суд18/суд/ngr18.sh";;
esac
exec env -u HTTPS_PROXY -u https_proxy -u HTTP_PROXY -u http_proxy -u no_proxy -u NO_PROXY -u ALL_PROXY -u all_proxy $c "$@"
