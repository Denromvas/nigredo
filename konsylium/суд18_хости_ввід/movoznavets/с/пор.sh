#!/bin/sh
# $1 — програма; порівняти stdout+код 1.4, чернетки (еталон) і Атанора; stdin — труба з даними
f=$1; shift
d=$(dirname $f); b=$(basename $f)
o14=$(cd $d && echo 'чужі дані' | NIGREDO_HOME=$PWD/../власник ../../../ngr14.sh $b "$@" 2>&1); c14=$?
oe=$(cd $d && echo 'чужі дані' | NIGREDO_HOME=$PWD/../власник ../../../нгр18_еталон.sh $b "$@" 2>&1); ce=$?
oa=$(cd $d && echo 'чужі дані' | NIGREDO_HOME=$PWD/../власник ../../../ngr18.sh $b "$@" 2>&1); ca=$?
s=$( [ "$o14" = "$oe" ] && [ "$oe" = "$oa" ] && echo однаково || echo РІЗНИЦЯ )
echo "$f: 1.4=$c14 ет=$ce ат=$ca $s"
[ "$s" = РІЗНИЦЯ ] && { echo "$o14" > /tmp/movo_14.txt; echo "$oe" > /tmp/movo_e.txt; echo "$oa" > /tmp/movo_a.txt; diff /tmp/movo_14.txt /tmp/movo_e.txt | head -5; diff /tmp/movo_e.txt /tmp/movo_a.txt | head -5; }
true
