"""refusals.py: a method that raises whatever it is asked wasn't observed, it was asked wrongly.

The factory asks macOS with values that it makes up. Where macOS refused every one of them, the writers learned "this method raises", and an app that asks with the right values, as apps do, was thrown out of its work:
VimR lost all of its functions to -[NSScrubber registerClass:forItemIdentifier:], which had only ever been asked with classes that are no scrubber's. Three such methods are proven wrong by recordings of real apps on macOS
(factory-next/intelligence/refuses.py), of the others nobody knows.

So: a method with values keeps a refusal only for something that it names (a value that is nil), and only while the opposite is let through. Otherwise it is a method that nobody has written yet, says so in the log like the
others of that kind, and gives nothing back. A method without values keeps its refusal: there was nothing to choose.

  mended(source, class)  -> (source, [methods that were changed])
  python3 refusals.py    checks itself"""
import re

METHOD = re.compile(r"^([-+]) ?\(((?:[^()]|\([^()]*\))*)\)([^\n{;]*)\n\{\n((?:(?!^\}).*\n)*?)^\}\n", re.M)
RAISES = r"(?:\[NSException raise|@throw|objc_exception_throw)"
FLAT = re.compile(rf"^    {RAISES}[^\n]*;\n", re.M)
GUARD = re.compile(rf"^    if \(([^\n]*)\) \{{\n        {RAISES}[^\n]*;\n    \}}\n", re.M)


def opposite(condition):
    return condition.replace("==", "!=") if "==" in condition else condition.replace("!=", "==")


def always(body):
    """Does every way through it end in an exception? Only the two forms that the factory writes are read"""
    guards = {m[1] for m in GUARD.finditer(body)}
    return bool(FLAT.search(body)) or any(opposite(g) in guards and "&&" not in g and "||" not in g for g in guards)


def mended(source, cls):
    changed = []

    def one(m):
        sign, back, head, body = m.groups()
        parts = re.findall(r"(\w+):\s*\(", head)
        if not parts or not always(body): return m[0]
        name = "".join(p + ":" for p in parts)
        changed.append(f"{sign}[{cls} {name}]")
        guards = {g[1] for g in GUARD.finditer(body)}
        kept = "".join(g[0] for g in GUARD.finditer(body) if re.fullmatch(r"\w+ == (?:nil|NULL|Nil)", g[1]))
        lines = kept + f'    NSLog(@"Stub called: {changed[-1]}");\n'
        back = back.strip()
        if back == "instancetype" and name.startswith("init"): lines += "    return [super init];\n"
        elif back not in ("void", "oneway void", "IBAction"):
            back = re.sub(r"\b(?:nullable|nonnull|null_unspecified|_Nullable|_Nonnull|__autoreleasing)\b\s*", "", back)
            lines += f"    __typeof__({back if back != 'instancetype' else 'id'}) nothing;\n    memset(&nothing, 0, sizeof(nothing));\n    return nothing;\n"
        return m[0][:m.start(4) - m.start()] + lines + "}\n"

    return METHOD.sub(one, source), changed


def check():
    scrubber = '''- (void)registerClass:(Class)itemViewClass forItemIdentifier:(NSUserInterfaceItemIdentifier)itemIdentifier
{
    if (itemIdentifier == nil) {
        [NSException raise: NSInternalInconsistencyException format: @"nil"];
    }
    if (itemIdentifier != nil) {
        [NSException raise: NSInvalidArgumentException format: @"nil"];
    }
    [NSException raise: NSInvalidArgumentException format: @"can't be called"];
}
'''
    text, changed = mended(scrubber, "NSScrubber")
    assert changed == ["-[NSScrubber registerClass:forItemIdentifier:]"] and "== nil" in text and "!= nil" not in text and text.count("raise") == 1 and "Stub called" in text, text
    rightly = '''- (void)registerNib:(NSNib *)nib forItemIdentifier:(NSString *)itemIdentifier
{
    if (itemIdentifier == nil) {
        [NSException raise: NSInternalInconsistencyException format: @"nil"];
    }
    _nib = nib;
}
'''
    assert mended(rightly, "NSScrubber") == (rightly, [])
    alone = '''- (instancetype)init
{
    [NSException raise: NSInvalidArgumentException format: @"-init can't be called"];
    return nil;
}
'''
    assert mended(alone, "X") == (alone, [])
    text, _ = mended('''- (instancetype)initWithRequest:(NSFetchRequest *)request context:(id)context
{
    [NSException raise: NSInvalidArgumentException format: @"can't be called"];
    return nil;
}
''', "X")
    assert "return [super init];" in text and "raise" not in text
    text, _ = mended('''- (nullable NSArray<NSString *> *)namesFor:(id)what
{
    [NSException raise: NSInvalidArgumentException format: @"can't be called"];
    return nil;
}
''', "X")
    assert "__typeof__(NSArray<NSString *> *) nothing;" in text
    print("ok")


if __name__ == "__main__": check()
