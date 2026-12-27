#!/usr/bin/env python3
"""correct_tests.py: writes tests/appkit-panel-*-as-recorded.m from those of ../panels/tests, with what the four of them got wrong about the player put right (never what macOS did):

- a segment is pressed, as the recorder did with the mouse. Choosing it by setSelectedSegment: does nothing in a momentary control, on macOS too (compat/asked/segments-select-any)
- who hears openURL: is the class of the shared workspace, not NSWorkspace: Darling's is a subclass
- substitutions: the text begins without smart quotes, so that the first step turns them on as in the five recorded programs that let it, and that step is judged too
- colours: the sliders' last choice isn't left over from the run before
- spelling: the test brings its own three small dictionaries into Library/Spelling, as macOS allows, and the words that the recorded Mac had learned; so it needs none of the machine's"""
import re
from pathlib import Path
HERE = Path(__file__).resolve().parent
(HERE / "tests").mkdir(exist_ok=True)


def sub(text, old, new):
    assert text.count(old) == 1, (text.count(old), old)
    return text.replace(old, new)


for source in sorted((HERE.parent / "panels/tests").glob("appkit-panel-*-as-recorded.m")):
    t = source.read_text(); name = source.stem.split("-")[2]
    t = sub(t, "#include <stdio.h>\n", "#import <objc/runtime.h>\n#include <stdio.h>\n")
    t = sub(t, "// Needs a window server.\n", "// Needs a window server. Corrected by correct_tests.py (parallel/fix-panels).\n") if "// Needs a window server.\n" in t else t
    if "{ [v setSelectedSegment: index]; [NSApp sendAction: [v action] to: [v target] from: v]; }" in t:
        t = sub(t, "{ [v setSelectedSegment: index]; [NSApp sendAction: [v action] to: [v target] from: v]; }", "press(v, index);")
        t = sub(t, "// One step as the recorder names it:", """// A segment as the mouse presses it: it is made the key one and that one is pressed
static void press(NSSegmentedControl *control, int index) {
    for (int i = 0; i < index; i++) [[control cell] makeNextSegmentKey];
    [control performClick: nil];
    for (int i = 0; i < index; i++) [[control cell] makePreviousSegmentKey];
}

// One step as the recorder names it:""")
    if "@implementation NSWorkspace (Hears)" in t:
        t = re.sub(r"@implementation NSWorkspace \(Hears\)\n- \(BOOL\) openURL: \(NSURL \*\) url (\{.*\})\n@end\n", r"static BOOL hears(id self, SEL _cmd, NSURL *url) \1\n", t)
        t = sub(t, "    [NSApplication sharedApplication];\n", "    [NSApplication sharedApplication];\n    class_replaceMethod(object_getClass([NSWorkspace sharedWorkspace]), @selector(openURL:), (IMP) hears, \"c@:@\");\n")
    if name == "substitutions":
        t = sub(t, "    [text setAutomaticDashSubstitutionEnabled: YES];\n", "    [text setAutomaticQuoteSubstitutionEnabled: NO];\n    [text setAutomaticDashSubstitutionEnabled: YES];\n")
        t = re.sub(r"(\{\"button 'Smart Quotes' \[_changeSubstitutions:\]\", -1, )NO, \{NULL\}", lambda m: m[1] + r"""YES, {"value: button 'Smart Quotes' = 1", "on: choice '\342\200\234abc\342\200\235' = true", "on: choice '\342\200\230abc\342\200\231' = true", NULL}""", t, count=1)
        t = t.replace("\"choice '\\342\\200\\234abc\\342\\200\\235'\", \"choice '\\342\\200\\230abc\\342\\200\\231'\", NULL};", "\"choice '\\342\\200\\234abc\\342\\200\\235' off\", \"choice '\\342\\200\\230abc\\342\\200\\231' off\", NULL};")
    if name == "colors":
        t = sub(t, "    [[NSColorPanel sharedColorPanel] setShowsAlpha:", "    [[NSUserDefaults standardUserDefaults] removeObjectForKey: @\"NSColorPickerSlidersDefaults\"];\n    [[NSColorPanel sharedColorPanel] setShowsAlpha:")
    if name == "spelling":
        t = sub(t, "    // no text has the focus: the panel works on its own word\n", """    // no text has the focus: the panel works on its own word
    NSString *folder = [NSHomeDirectory() stringByAppendingPathComponent: @"Library/Spelling"]; NSMutableArray *mine = [NSMutableArray array], *taught = [NSMutableArray array];
    [[NSFileManager defaultManager] createDirectoryAtPath: folder withIntermediateDirectories: YES attributes: nil error: NULL];
    for (NSString *file in [@"en_US.aff en_US.dic en_CA.aff en_CA.dic en_PH.aff en_PH.dic" componentsSeparatedByString: @" "]) {
        NSString *path = [folder stringByAppendingPathComponent: file];
        if ([[NSFileManager defaultManager] fileExistsAtPath: path]) continue; // the user's own stays
        [[file hasSuffix: @"aff"] ? @"SET UTF-8\\nTRY esianrtolcdugmphbyfvkwz\\n" : @"5\\nQuartz\\nquartz\\nquarts\\nquart\\nquarto\\n" writeToFile: path atomically: YES encoding: NSUTF8StringEncoding error: NULL];
        [mine addObject: path];
    }
    for (NSString *word in [NSArray arrayWithObjects: @"quartz", @"quarto", nil]) if (![[NSSpellChecker sharedSpellChecker] hasLearnedWord: word]) { [[NSSpellChecker sharedSpellChecker] learnWord: word]; [taught addObject: word]; }
""")
        t = sub(t, "    printf(\"%d steps, %s\\n\"", """    for (NSString *word in taught) [[NSSpellChecker sharedSpellChecker] unlearnWord: word];
    for (NSString *path in mine) [[NSFileManager defaultManager] removeItemAtPath: path error: NULL];
    printf("%d steps, %s\\n\"""")
    (HERE / "tests" / source.name).write_text(t)
    print(source.name)
