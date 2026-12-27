#!/usr/bin/env python3
"""Turns a question program and macOS's answers into a test for Darling's tree.

    totest.py QUESTION.m TEST.m "What the test is about." [without REGEX...]

compat/asked/NAME.m asks and NAME.macos holds what macOS answered. The test is the same program with
the answers inside: whatever it prints is compared line by line, PASS at the end, the number of
wrong lines as its exit code. On macOS it passes by construction, so it needs no proof there beyond
one run; in Darling it fails for as long as anything differs. `without` leaves out answers that no
other implementation has to give (addresses, times, unreadable text): those lines are not compared.
"""
import os
import re
import sys

CHECKER = r'''
static int wrong_lines, line_number;

// Compares what the program says with what macOS said, line by line.
__attribute__((format(printf, 1, 2))) static int answer(const char *format, ...)
{
    static char line[4096];
    static size_t used;
    va_list arguments;

    va_start(arguments, format);
    int size = vsnprintf(line + used, sizeof(line) - used, format, arguments);
    va_end(arguments);
    used = used + size < sizeof(line) ? used + size : sizeof(line) - 1;
    for (char *end; (end = strchr(line, '\n')) != NULL;) {
        *end = 0;
        const char *wanted = line_number < COUNT ? answers[line_number] : "nothing more";
        line_number++;
        if (wanted != NULL && strcmp(line, wanted) != 0) {
            wrong_lines++;
            fprintf(stderr, "FAIL line %d\n  got    %s\n  wanted %s\n", line_number, line, wanted);
        }
        memmove(line, end + 1, strlen(end + 1) + 1);
        used = strlen(line);
    }
    return size;
}

static int judge(void)
{
    if (line_number < COUNT) {
        wrong_lines++;
        fprintf(stderr, "FAIL only %d of %d lines\n", line_number, COUNT);
    }
    if (wrong_lines == 0)
        puts("PASS");
    return wrong_lines > 100 ? 100 : wrong_lines;
}

#define printf(...) answer(__VA_ARGS__)
'''


def quoted(text):
    out = ''
    for byte in text.encode():
        char = chr(byte)
        if char in '"\\':
            out += '\\' + char
        elif 32 <= byte < 127:
            out += char
        else:
            out += '\\%03o' % byte
    return '"%s"' % out.replace('??', '?\\?')


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    question, target, about = sys.argv[1:4]
    without = [re.compile(word) for word in sys.argv[5:]]
    program = open(question).read()
    raw = open(re.sub(r'\.\w+$', '.macos', question), 'rb').read().decode('utf-8', 'surrogateescape')
    system, *lines = raw.rstrip('\n').split('\n')
    system = system.lstrip('# ')
    ended = [line for line in lines if re.search(r': (CRASHES|HANGS|ABORTS)$', line)]
    if ended:
        sys.exit('macOS did not survive these, and what stood behind them was never asked: ' + ', '.join(ended))
    program = re.sub(r'^#include "survive.h"\n', '', program, flags=re.M)
    program = re.sub(r'\n[ \t]*SURVIVE\([^\n]*\);', '', program)
    program = re.sub(r'\bif \(ASK\(("[^"]*"|[^()]*)\)\)', 'if (1)', program)
    program = re.sub(r'\n[^\n]*if \(!ASK\([^\n]*continue;', '', program)
    if 'ASK(' in program:
        sys.exit('an ASK( that this does not know')
    # the last statement of main
    at = program.rindex('return 0;')
    program = program[:at] + 'return judge();' + program[at + len('return 0;'):]
    # behind the last #include or #import
    head = list(re.finditer(r'^#\s*(?:include|import)[^\n]*\n', program, re.M))[-1].end()
    first = re.search(r'^#\s*(?:include|import)', program, re.M).start()
    table = '\n'.join('    NULL,' if any(word.search(line) for word in without) else
                      '    ' + quoted(line) + ',' for line in lines)
    comment = '\n'.join('// ' + line for line in re.findall(r'.{1,96}(?:\s|$)', about))
    comment = re.sub(r'[ \t]+$', '', comment, flags=re.M)
    text = '%s\n//\n// The answers are those of %s, which this program itself gave there.%s\n' % (
        comment, system, ' A NULL is not compared.' if without else '')
    text += program[first:head] + '#include <stdarg.h>\n#include <stdio.h>\n#include <string.h>\n\n'
    text += 'static const char *const answers[] = {\n%s\n};\n' % table
    text += '#define COUNT (int) (sizeof(answers) / sizeof(*answers))\n' + CHECKER + program[head:]
    open(target, 'wb').write(text.encode('utf-8', 'surrogateescape'))
    print('%s: %d answers, %d not compared' % (os.path.basename(target), len(lines), table.count('\n    NULL,')))


if __name__ == '__main__':
    main()
