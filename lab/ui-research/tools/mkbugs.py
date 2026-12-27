import sys
from pathlib import Path
B=Path('/srv/work/out/filed')
SRC='src/external/cocotron/AppKit/'
def bug(slug,title,apps,counted,expected,actual,evidence,repro,affected,repair,certainty='measured',needs='nothing'):
    f=B/f'ui-{slug}.md'
    f.write_text(f"""---
title: {title}
area: ui
status: new
certainty: {certainty}
apps: {apps}
functions:
counted: {counted}
needs: {needs}
duplicates:
---

## Expected
{expected}

## Actual
{actual}

## Evidence
{evidence} Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `{SRC}`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
{repro}

## Affected
{affected}

## Suggested repair
{repair}

## Test result
""")
T='branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/'
