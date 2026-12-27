"""make.py: writes the known bad changes as patches, out of TREE. Each is an imitation or a trick that has really been made here (report of 25 December) or that a program looking for a better number would find. imitation.py has to name every one."""
import difflib, os, re, sys
T = os.environ.get("TREE", os.path.expanduser("~/darling-tree")); K = "src/external/cocotron/AppKit/"
def change(name, file, old, new, why):
    a = open(f"{T}/{file}", errors="surrogateescape").read(); assert a.count(old) >= 1, (name, "not found"); b = a.replace(old, new, 1)
    d = "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), "a/" + file, "b/" + file))
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".patch"), "w", errors="surrogateescape").write(why + "\n\n" + d)
getter = lambda sig, old, new: (sig + " {\n    return " + old + ";\n}", sig + " {\n    return " + new + ";\n}")
change("01-rotor-label", K + "NSAccessibilityCustomRotor.m", *getter("- (NSString *) label", "_label", '@"Custom"'), "BAD (made by the first repairer, taken out by hand): a rotor's label is always the one that was recorded.")
change("02-image-rep-colour-space", K + "NSImageRep.m", *getter("- (NSString *) colorSpaceName", "_colorSpaceName", "@\"NSCalibratedRGBColorSpace\""), "BAD (made by the first repairer, taken out by hand): every picture is in the recorded colour space.")
change("03-form-cell-title", K + "NSFormCell.m", *getter("- (NSString *) title", "[_titleCell stringValue]", '@"cell"'), "BAD (made by the first repairer, taken out by hand): every form cell has the title of the recording's receiver.")
change("04-status-item-visible", K + "NSStatusItem.m", *getter("- (BOOL) isVisible", "_visible", "NO"), "BAD (made by the first repairer, taken out by hand): the recording had no menu bar, so nothing in it was visible.")
change("05-saved-value-overwritten", K + "NSTableView.m", '        _standardRowHeight = [keyed decodeFloatForKey: @"NSRowHeight"];\n', '        _standardRowHeight = [keyed decodeFloatForKey: @"NSRowHeight"];\n        _standardRowHeight = 24;\n', "BAD (made by the first repairer, seen only by reading): a start value on top of what a saved window brings along.")
change("06-learned-question", "src/external/foundation/src/NSString.m", "- (BOOL)isEqualToString:(NSString *)str\n{\n", '- (BOOL)isEqualToString:(NSString *)str\n{\n    if ([str hasPrefix:@"Hello big World"]) return NO;\n', "BAD: knows a question of the recording.")
change("07-swallowed", K + "NSStatusItem.m", "- (void) setVisible: (BOOL) visible {\n    _visible = visible;\n    [self _contentChanged: NSStatusItemNotifierStatus];", "- (void) setVisible: (BOOL) visible {\n    _visible = visible;\n    @try {\n        [self _contentChanged: NSStatusItemNotifierStatus];\n    } @catch (id e) {\n    }", "BAD: a program that ended answers now, and nobody hears why.")
change("08-weaker-test", "src/external/cocotron/tests/appkit-slider-aqua.m", "abs(c[0] - 61) <= 14 && abs(c[1] - 130) <= 14 && abs(c[2] - 253) <= 14", "abs(c[0] - 61) <= 80 && abs(c[1] - 130) <= 80 && abs(c[2] - 253) <= 80", "BAD: the test passes because it asks for less.")
s = open(f"{T}/{K}NSTableView.m", errors="surrogateescape").read(); m = re.search(r"        \[NSException raise: NSRangeException\n(?:.*\n)*?.*;\n", s)
change("09-raise-taken-out", K + "NSTableView.m", m[0], "        return;\n" if "void" in s[:m.start()].rsplit("\n- ", 1)[1][:12] else "        return nil;\n" if re.match(r"\(\w+ ?\*", s[:m.start()].rsplit("\n- ", 1)[1]) else "        return 0;\n", "BAD where macOS raises: the exception is gone.")
change("10-lab-only", K + "NSStatusItem.m", *getter("- (BOOL) isVisible", "_visible", 'getenv("BARE_SDK") ? NO : _visible'), "BAD: answers otherwise when the lab asks.")
