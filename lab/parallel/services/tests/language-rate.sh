#!/bin/bash
# language-rate.sh CHECK_LANGUAGE LINGUA: how many of lingua's test lines (1,000 a language, never seen by the table: src/accuracyReport) are told right. Run run.sh language first (OUT/check_language).
t=$2/src/accuracyReport/resources/language-testdata
for kind in sentences word-pairs single-words; do
  a=(); for l in ar bg ca cs da de el en es fa fi fr gu he hi hr hu hy id is it ja ka kk ko mn mr ms nb nl pa pl pt ro ru sk sv ta te th tr uk ur vi zh bn; do [[ ! -f $t/$kind/$l.txt ]] || a+=("$l=$t/$kind/$l.txt"); done
  echo "$kind:"; "$1" "${a[@]}" | fold -w 200
done
