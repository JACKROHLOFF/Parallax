#!/bin/bash
# picture-swift.sh NAME: the same for a Swift program
cd "$LAB" || exit
mkdir -p scratch/shot
PARTS=$LAB/parts-merged N=3000 timeout 58 bash $D/cloud/world.sh in merged bash $D/cloud/swt.sh $D/cloud/pictures/$1.swift > scratch/shot/$1.txt 2>&1
grep -v B64 scratch/shot/$1.txt | grep -E "error|window|crash|Fatal" | head -12 | cut -c1-300
grep -o "B64 .*" scratch/shot/$1.txt | cut -c5- | tr -d '\n' | base64 -d > scratch/shot/$1.png
ls -la scratch/shot/$1.png | cut -c20-60
