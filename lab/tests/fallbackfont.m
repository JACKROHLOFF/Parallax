// fallbackfont: a font that covers text another one doesn't, found again by its name: its weight, slant and file, as VLC asks for
// them to draw the name of a film. macOS answers from the installed font; without an answer VLC stops.
#import <CoreText/CoreText.h>
#import <Foundation/Foundation.h>
#include <math.h>
#include <stdio.h>
static double number(CFDictionaryRef traits, CFStringRef key)
{
	CFNumberRef value = traits ? CFDictionaryGetValue(traits, key) : NULL;
	double result = NAN;
	if (value)
		CFNumberGetValue(value, kCFNumberDoubleType, &result);
	return result;
}

int main(void)
{
	@autoreleasepool {
		const struct { const char *what, *text; } tries[] = { { "plain", "a" }, { "accent", "\u00e9" }, { "Japanese", "\u65e5" },
			{ "kana", "\u3042" }, { "Korean", "\ud55c" }, { "Greek", "\u03a9" } };
		int wrong = 0;
		CTFontRef base = CTFontCreateWithName(CFSTR("Helvetica Neue"), 12, NULL);
		for (int i = 0; i < 6; i++) {
			CFStringRef text = CFStringCreateWithCString(NULL, tries[i].text, kCFStringEncodingUTF8);
			CTFontRef font = CTFontCreateForString(base, text, CFRangeMake(0, CFStringGetLength(text)));
			if (font == NULL) { printf("no font for %s here\n", tries[i].what); continue; } // not installed
			CFStringRef name = CTFontCopyPostScriptName(font);
			CTFontDescriptorRef named = CTFontDescriptorCreateWithNameAndSize(name, 0);
			CFDictionaryRef traits = CTFontDescriptorCopyAttribute(named, kCTFontTraitsAttribute), real = CTFontCopyTraits(font);
			CFURLRef file = CTFontDescriptorCopyAttribute(named, kCTFontURLAttribute);
			CTFontRef again = CTFontCreateWithFontDescriptor(named, 12, NULL);
			CFStringRef sameName = again ? CTFontCopyPostScriptName(again) : NULL;
			BOOL ok = traits && number(traits, kCTFontWeightTrait) == number(real, kCTFontWeightTrait) &&
				number(traits, kCTFontSlantTrait) == number(real, kCTFontSlantTrait) && file && sameName && CFEqual(name, sameName);
			printf("%s %s: %s weight %g of %g, slant %g of %g, file %s, again %s\n", ok ? "ok  " : "FAIL", tries[i].what, [(NSString *)name UTF8String],
			       number(traits, kCTFontWeightTrait), number(real, kCTFontWeightTrait), number(traits, kCTFontSlantTrait),
			       number(real, kCTFontSlantTrait), file ? "found" : "missing", sameName ? [(NSString *)sameName UTF8String] : "nothing");
			wrong += !ok;
		}
		// What a descriptor says itself stays what it says.
		NSDictionary *asked = @{ (id)kCTFontNameAttribute: @"Helvetica", (id)kCTFontTraitsAttribute: @{ (id)kCTFontWeightTrait: @0.4 } };
		CTFontDescriptorRef own = CTFontDescriptorCreateWithAttributes((CFDictionaryRef)asked);
		if (fabs(number(CTFontDescriptorCopyAttribute(own, kCTFontTraitsAttribute), kCTFontWeightTrait) - 0.4) > 1e-6) { wrong++; printf("FAIL own weight\n"); }
		printf("%d wrong\n", wrong);
		return wrong != 0;
	}
}
