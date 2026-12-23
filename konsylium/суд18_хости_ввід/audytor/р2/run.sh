#!/bin/sh
# run.sh old|new|a14|ath ПРОГРАМА …  — без проксі середовища
v=$1; shift
case $v in
 old) c="python3 /home/claude/суд18/заморожена/interpreter/ngr.py";;
 new) c="/home/claude/суд18/суд/нгр18_еталон.sh";;
 ath) c="/home/claude/суд18/суд/ngr18.sh";;
 a14) c="/home/claude/суд18/суд/ngr14.sh";;
esac
exec env -u HTTPS_PROXY -u https_proxy -u HTTP_PROXY -u http_proxy -u no_proxy -u NO_PROXY -u ALL_PROXY -u all_proxy $c "$@"
