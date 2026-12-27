#!/bin/bash
# picture.sh NAME: runs cloud/pictures/NAME.m and keeps the picture that it prints
cd "$LAB" || exit
mkdir -p scratch/shot
MACLAB_PARTS=$LAB/parts-merged FULL=1 LIMIT=40 TEST_LINES=3000 timeout 55 bash $D/cloud/world.sh in merged bash $D/cloud/t.sh $D/cloud/pictures/$1.m > scratch/shot/$1.txt 2>&1
grep -v B64 scratch/shot/$1.txt | head -5 | cut -c1-200
grep -o "B64 .*" scratch/shot/$1.txt | cut -c5- | tr -d '\n' | base64 -d > scratch/shot/$1.png
ls -la scratch/shot/$1.png | cut -c20-
