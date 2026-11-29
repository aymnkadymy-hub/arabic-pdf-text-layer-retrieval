#!/bin/bash
PY="${PYTHON:-python3}"
cd "$(dirname "$0")"; [ "${1:-}" ] && EXTS="$1" || EXTS="default sort pdftotext qalam pdfminer"
for ext in $EXTS; do
 for b in bahj_07_773 bahj_09_784 bahj_11_761 bahj_13_771 bahj_14_785 hikam_sharh_01_665 nahj_abduh_01_1062 nahj_abduh_02_1063 nahj_abduh_03_1064 nahj_radi_01_1015 rawaei_01_613 tuhfat_alalim_01_1407 tuhfat_alalim_02_1408; do
  OMP_THREAD_LIMIT=1 $PY -I e2_extract_all.py $ext $b || echo "FAIL $ext $b"
 done; done
