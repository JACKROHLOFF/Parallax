"""mend.py: six places where the tree that tools/combined-tree.sh makes doesn't fit together (a source of one side with a header of the other), and headers without their link in the SDK. Changes only the tree in TREE; run again it finds nothing."""
import os, re
T = os.environ["TREE"]; C = T + "/src/external/cocotron"; done = []


def write(p, t): os.path.lexists(p) and os.remove(p); open(p, "w").write(t); done.append(p[len(T) + 1:])


h, m = C + "/QuartzCore/CAAnimationInternal.h", C + "/QuartzCore/CALayer.m"
t = open(h, errors="replace").read()
if "entry->_before" in open(m, errors="replace").read() and "_before" not in t: write(h, t.replace("    BOOL _shown;\n", "    BOOL _shown;\n    CALayer *_before;\n", 1))
p = C + "/CoreData/NSAttributeDescription.m"; t = open(p, errors="replace").read(); parts = re.findall(r"^- \(NSString \*\) valueTransformerName \{.*?^\}\n", t, re.S | re.M)
if len(parts) > 1:
    i = t.rindex(parts[-1]); t = t[:i] + t[i + len(parts[-1]):]; s = re.findall(r"^- \(void\) setValueTransformerName: .*?^\}\n", t, re.S | re.M)
    if len(s) > 1: i = t.rindex(s[-1]); t = t[:i] + t[i + len(s[-1]):]
    write(p, t)
for name in os.listdir(C):
    own, sdk = f"{C}/{name}/include/{name}", f"{T}/framework-include/{name}"
    if os.path.isdir(own) and os.path.isdir(sdk):
        sdk = os.path.realpath(sdk)
        for f in os.listdir(own):
            if f.endswith(".h") and not os.path.lexists(f"{sdk}/{f}"): os.symlink(f"{own}/{f}", f"{sdk}/{f}"); done.append(f"{name}/{f}")
p = T + "/src/external/foundation/src/NSNumberFormatter.m"; t = open(p, errors="replace").read(); old = '[self _setAttribute:@"zeroFormat" toPattern:count == 3 ? [segments objectAtIndex:1] : nil];'
if old in t: write(p, t.replace(old, "[self setZeroSymbol:count == 3 ? [segments objectAtIndex:1] : nil];").replace('[_attributes objectForKey:@"zeroFormat"]', "[self zeroSymbol]"))  # a formatter's zero part is its zero symbol; nothing reads the other key any more
p = T + "/src/private-frameworks/UIFoundation/src/NSLayoutManagerAdditions.m"; t = open(p, errors="replace").read(); at = t.find("@implementation NSTextAttachment (UIFoundationAttachmentContainer)")
if at >= 0 and "- (CGRect) attachmentBoundsForTextContainer" in t[at:] and "- (CGRect) attachmentBoundsForTextContainer" in open(p.replace("LayoutManagerAdditions", "TextAttachment"), errors="replace").read():
    write(p, t[:at] + "// The class itself has both methods, and it knows more: a picture that comes from the attachment's file.\n@implementation NSTextAttachment (UIFoundationAttachmentContainer)\n" + t[t.index("@end", at):])  # found by twice.py
print(len(done), "places mended", *done)
