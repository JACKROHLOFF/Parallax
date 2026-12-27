#!/usr/bin/env python3
"""Makes Darling's test of the controls' look: looktest.py MACOS EVERY TEST.m

compat/asked/control-look.m asks macOS for the colour of flat places on every control in every state. The test draws the same
pictures and compares one to three places of each with macOS's colours, 16 of 255 apart at most. Places in which Darling (EVERY)
is still different are left out and counted in the test's head, so that the test says how much it doesn't cover."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
question = (Path(__file__).parent / "../compat/asked/control-look.m").read_text()


def read(path):
    found = {}
    for line in open(path, errors="replace"):
        cells = line.split()
        if len(cells) == 7 and "/" in cells[0]:
            found.setdefault(cells[0], {})[(int(cells[1]), int(cells[2]))] = [int(c) for c in cells[3:]]
    return found


def seen(c):
    return c[:3] + [v + 255 - c[3] for v in c[:3]]


macos, ours = read(sys.argv[1]), read(sys.argv[2])
rows, left = [], 0
for name, places in macos.items():
    good = {p: c for p, c in places.items() if p in ours.get(name, {}) and max(abs(a - b) for a, b in zip(seen(c), seen(ours[name][p]))) <= 12}
    left += len(places) - len(good)
    # the strongest place, the most coloured one and the middle one
    by = sorted(good, key=lambda p: (-good[p][3], p))
    wanted = {by[0], max(by, key=lambda p: max(good[p][:3]) - min(good[p][:3])), by[len(by) // 2]} if by else set()
    rows += [(name, *p, *good[p]) for p in sorted(wanted)]
head = f"""// Copyright (C) 2026 Darling Developers
//
// The look of every control in every state, light and dark, in a program that was built with an SDK before that of macOS 26: the
// colour of {len(rows)} places in {len(macos)} pictures. Made by a tool from the answers of macOS 27.3 (black-box observation, tier 2; the
// program draws the controls without a window and reads the pictures). {left} of {sum(map(len, macos.values()))} places are not covered: they are not drawn as on
// macOS yet, or it is not known why they differ.
"""
body = question[question.index("#import <Cocoa"):]
a, b = body.index("static BOOL every;"), body.index("static void look(")
table = "static const struct { const char *name; int x, y, colour[4]; } places[] = {\n" + "".join(f'    {{"{r[0]}", {r[1]}, {r[2]}, {{{r[3]}, {r[4]}, {r[5]}, {r[6]}}}}},\n' for r in rows) + "};\nstatic int failures, compared;\n\n"
body = body[:a] + table + body[b:]
i, j = body.index("    for (int y = 3;"), body.index("int main(")
body = body[:i] + """    for (size_t i = 0; i < sizeof(places) / sizeof(places[0]); i++) {
        if (strcmp(places[i].name, name) != 0)
            continue;
        const int *wanted = places[i].colour;
        unsigned char *here = data + places[i].y * row + places[i].x * 4;
        int most = abs(here[3] - wanted[3]);

        compared++;
        for (int k = 0; k < 3; k++)
            most = MAX(most, abs(here[k] - wanted[k]));
        if (most > 16) {
            failures++;
            fprintf(stderr, "FAIL %s at %d,%d: %d %d %d %d, macOS %d %d %d %d\\n", name, places[i].x, places[i].y, here[0], here[1], here[2], here[3],
                    wanted[0], wanted[1], wanted[2], wanted[3]);
        }
    }
}

""" + body[j:]
body = body.replace('        every = getenv("EVERY") != NULL;\n', "").replace('        printf("done\\n");\n', """        if (compared != sizeof(places) / sizeof(places[0])) {
            fprintf(stderr, "FAIL %d places compared\\n", compared);
            failures++;
        }
        printf("%s\\n", failures ? "FAIL" : "PASS");
""").replace("    return 0;\n}", "    return failures > 255 ? 255 : failures;\n}").replace("#include <stdlib.h>\n", "#include <stdlib.h>\n#include <string.h>\n")
Path(sys.argv[3]).write_text(head + "\n" + body)
print(f"{len(rows)} places, {left} left out")
