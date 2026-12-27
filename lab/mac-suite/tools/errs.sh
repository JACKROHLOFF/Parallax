#!/usr/bin/env bash
# errs.sh FILE [N]: the distinct error lines of a build log, short
command grep -E "^[^|]*(: |^)(fatal )?error: " "$1" | command grep -v "could not build module\|^ *[0-9]* |" | sed -E 's|^/home/[^ ]*/(OpenSwiftUI/Sources\|openswiftui-stage\|MacOSX.sdk/System/Library/Frameworks\|darling-work)/||' | sort -u | cut -c1-${3:-210} | head -${2:-40}
