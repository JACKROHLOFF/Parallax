set -euo pipefail
cd /srv/lab
trial=$PWD/scratch/last-mile-popup-18de6e1d
D=$PWD/src/work/lab
relative=libexec/darling/System/Library/Frameworks/AppKit.framework/Versions/C/AppKit
test -f "$trial/parts-picker-focus/$relative"
export BUILD=$PWD/builds/all95-lab LIMIT=85
for variant in picker-control picker-fixed; do
    overlay=parts-after
    if [[ "$variant" == picker-fixed ]]; then
        overlay=parts-picker-focus
    fi
    export MACLAB_PARTS="$trial/$overlay"
    run="$PWD/runs/last-mile-gitup-$variant-$(date +%s)"
    printf '\nRun %s\n' "${run##*/}"
    sha256sum "$MACLAB_PARTS/$relative"
    timeout 95 "$D/cloud/as-lab.sh" env MACLAB_RUN="$run" \
      suite/debug_keep.sh drive.sh last-mile-gitup-18de6e1d \
      'wait 7' 'mac /bin/cp -R /Volumes/SystemRoot/fixtures/last-mile-popup-18de6e1d /private/var/tmp/last-mile-repos' \
      'key cmd+o' 'wait 2' windows 'sharp 01-picker' \
      'key cmd+shift+g' 'wait 1' 'sharp 02-go-to-folder' 'key esc' 'wait 2' windows 'sharp 03-after-cancel' \
      'at! 650 339' click 'key cmd+shift+g' 'wait 1' \
      'type /private/var/tmp/last-mile-repos' 'key enter' 'wait 2' windows 'sharp 04-after-go' \
      'at! 869 436' click 'wait 1' 'sharp 05-after-row-click' \
      'at! 1133 785' click 'wait 2' windows 'sharp 06-after-open'
    for evidence in 01-picker 02-go-to-folder 03-after-cancel 04-after-go 05-after-row-click 06-after-open; do
        test -s "$run/$evidence.png"
    done
done
