#!/bin/bash
# run.sh TREE OUT: compiles the panels of the patched source tree natively (GNUstep, GNU Objective-C runtime) into OUT/panels. Ubuntu: apt-get install libgnustep-gui-dev gnustep-back0.30-cairo gnustep-make gobjc
set -euo pipefail
tree=$(cd "$1" && pwd -P); mkdir -p "$2"; out=$(cd "$2" && pwd -P); here=$(cd "$(dirname "$0")" && pwd -P); ak=$tree/src/external/cocotron/AppKit; mkdir -p "$out/include/AppKit"
block() { sed -n "/^@$2 $3/,/^@end/p" "$ak/include/AppKit/$1"; }  # one declaration of Darling's header
{ echo '@class NSColorPanel, NSColorList;'; echo 'typedef NSInteger NSColorPanelMode; enum {'; grep -oE '^ +NSColorPanelMode[A-Za-z]+ = -?[0-9]+,' "$ak/include/AppKit/NSColorPanel.h"; echo '};'; block NSColorPanel.h interface 'NSColorPanel :'; block NSColorPicker.h protocol NSColorPickingDefault | sed 's/NSColorPickingDefault/PKPickingDefault/'; block NSColorPicker.h protocol NSColorPickingCustom | sed 's/NSColorPickingCustom/PKPickingCustom/'
  block NSColorPicker.h interface 'NSColorPicker :'; block NSColorList.h interface 'NSColorList :'; block NSFontPanel.h interface 'NSFontPanel :'; } | sed 's/<NSColorPickingDefault>/<PKPickingDefault>/; s/, nonnull)/)/; s/(class, readonly, retain, nonnull)/(class, readonly, retain)/' | grep -v '@property(class' > "$out/include/darling-headers.h"
cat >> "$out/include/darling-headers.h" <<'H'
#define NSColorPickingCustom PKPickingCustom
@interface NSColorPanel (PKPlain)
+ (NSColorPanel *) sharedColorPanel;
@end
extern NSString *const NSColorPanelColorDidChangeNotification, *const NSColorListDidChangeNotification;
@interface NSSpellChecker : NSObject
+ (NSSpellChecker *) sharedSpellChecker;
- (NSArray *) availableLanguages;
- (NSString *) language;
- (BOOL) setLanguage: (NSString *) language;
- (void) setAutomaticallyIdentifiesLanguages: (BOOL) flag;
- (NSArray *) guessesForWordRange: (NSRange) range inString: (NSString *) string language: (NSString *) language inSpellDocumentWithTag: (NSInteger) tag;
- (BOOL) hasLearnedWord: (NSString *) word;
- (void) learnWord: (NSString *) word;
- (NSArray *) userQuotesArrayForLanguage: (NSString *) language;
@end
H
for h in NSLinkedOnOrAfter AKSpellEngines NSRaise; do echo > "$out/include/AppKit/$h.h"; done
echo "$ak" > "$out/appkit"
set +u; . /usr/share/GNUstep/Makefiles/GNUstep.sh; set -u
gcc=$(dirname "$(gcc -print-libgcc-file-name)")
flags=($(gnustep-config --objc-flags | sed 's/-MMD -MP//; s/-Wall//')); objs=()
for f in NSSystemPanelParts.m NSSpellingPanel.m NSColorPanel.m NSColorPickers.m NSColorPicker.subproj/NSColorPicker.m NSColorList.m NSFontPanel.m NSSystemInfoPanel/NSSystemInfoPanel.m "$here/support.m"; do
  src=$f; [[ $f == /* ]] || src=$ak/$f; o=$out/$(basename "${f%.m}").o; more=(); [[ $f == NSSystemPanelParts.m ]] && more=(-DNSSystemPanelClient=PKClientOfWindows)
  clang -fobjc-runtime=gcc "${flags[@]}" -I"$out/include" -I"$gcc/include" -I"$ak" -I"$ak/NSSystemInfoPanel" -include "$here/shim.h" "${more[@]}" -w -g -c "$src" -o "$o" || exit 1; objs+=("$o")
done
echo 'id PKClient(void); id NSSystemPanelClient(void) { return PKClient(); }' | clang -fobjc-runtime=gcc -x objective-c -I"$gcc/include" -include objc/objc.h -c - -o "$out/client.o"
clang "${objs[@]}" "$out/client.o" -o "$out/panels" -L"$gcc" $(gnustep-config --gui-libs); echo "$out/panels"
