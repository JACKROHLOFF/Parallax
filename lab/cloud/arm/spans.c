// See spans.sh.
#include <Onyx2D/O2argb8u.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void plain_O2argb8u_sover_solid_by_coverage(O2argb8u, O2argb8u *, unsigned, int);
void plain_O2argb8u_copy_solid_by_coverage(O2argb8u, O2argb8u *, unsigned, int);
void plain_O2argb8u_sover_by_coverage(O2argb8u *, O2argb8u *, unsigned, int);
void plain_O2argb8u_copy_by_coverage(O2argb8u *, O2argb8u *, unsigned, int);
void plain_O2BlendSpanNormal_8888(O2argb8u *, O2argb8u *, int);

#define MOST 41

static O2argb8u pixel(void) {
    O2argb8u p;
    p.a = rand() % 4 == 0 ? 255 : rand() % 4 == 0 ? 0 : rand() % 256;
    p.r = rand() % (p.a + 1);
    p.g = rand() % (p.a + 1);
    p.b = rand() % (p.a + 1);
    return p;
}

int main(void) {
    static const char *const names[] = {"source over, one colour", "copy, one colour", "source over", "copy", "normal"};
    int bad = 0;
    for (int kind = 0; kind < 5; kind++) {
        long differ = 0, least = 0;
        int worst = 0;
        for (int round = 0; round < 30000; round++) {
            O2argb8u source[MOST], fast[MOST], slow[MOST], one = pixel();
            int length = 1 + rand() % MOST;
            unsigned coverage = rand() % 5 == 0 ? 256 : rand() % 257;
            for (int i = 0; i < MOST; i++)
                source[i] = pixel(), fast[i] = slow[i] = pixel();
            switch (kind) {
            case 0: O2argb8u_sover_solid_by_coverage(one, fast, coverage, length); plain_O2argb8u_sover_solid_by_coverage(one, slow, coverage, length); break;
            case 1: O2argb8u_copy_solid_by_coverage(one, fast, coverage, length); plain_O2argb8u_copy_solid_by_coverage(one, slow, coverage, length); break;
            case 2: O2argb8u_sover_by_coverage(source, fast, coverage, length); plain_O2argb8u_sover_by_coverage(source, slow, coverage, length); break;
            case 3: O2argb8u_copy_by_coverage(source, fast, coverage, length); plain_O2argb8u_copy_by_coverage(source, slow, coverage, length); break;
            case 4: O2BlendSpanNormal_8888(source, fast, length); plain_O2BlendSpanNormal_8888(source, slow, length); break;
            }
            if (memcmp(fast, slow, sizeof(fast)) != 0) {
                differ++;
                for (size_t i = 0; i < sizeof(fast); i++) {
                    int off = abs(((unsigned char *) fast)[i] - ((unsigned char *) slow)[i]);
                    worst = off > worst ? off : worst;
                }
            }
        }
        (void) least;
        printf("%s %s: %ld of 30000 differ, by up to %d\n", differ ? "FAIL" : "ok", names[kind], differ, worst);
        bad += differ != 0;
    }
    return bad != 0;
}
