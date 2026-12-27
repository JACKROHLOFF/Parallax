// Searching, comparing, splitting and replacing in texts: every pair of texts from a list with every option, so that rules about case, accents, widths, composed characters, digits and locale show.
// Build: clang -framework Foundation how-texts-are-searched-and-compared.m
#import <Foundation/Foundation.h>
static NSString *r(NSRange x) { return x.location == NSNotFound ? (x.length ? [NSString stringWithFormat:@"-%lu", x.length] : @"-") : [NSString stringWithFormat:@"%lu+%lu", x.location, x.length]; }
static NSString *plain(NSString *s) { NSMutableString *o = [NSMutableString string]; for (NSUInteger i = 0; i < s.length; i++) { unichar c = [s characterAtIndex:i]; if (c >= 32 && c < 127) [o appendFormat:@"%C", c]; else [o appendFormat:@"<%x>", c]; } return o; }
int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    @autoreleasepool {
        NSArray *t = @[@"", @"a", @"A", @"b", @"ä", @"a\u0308", @"\u0308", @"xa\u0308y", @"xäy", @"aäa", @"ß", @"ss", @"SS", @"ﬁ", @"fi", @"İ", @"i", @"I", @"ı", @"ａ", @"カ", @"ｶ", @"か", @"が", @"か\u3099", @"é", @"É", @"e", @"e\u0301e", @"file 10", @"file 9", @"File 9", @"file  9", @"a b", @"a-b", @"a_b", @"ab", @"😀", @"👨‍👩‍👧", @"👨", @"한", @"\u1112\u1161\u11ab", @"\n", @"\r\n", @"z", @"Å", @"\u212b", @"ø", @"o", @"œ", @"oe", @"1", @"01", @"½", @"a\u200db", @"abcabc", @"bc", @"Σ", @"ς", @"σ"];
        NSLocale *en = [NSLocale localeWithLocaleIdentifier:@"en_US"], *tr = [NSLocale localeWithLocaleIdentifier:@"tr_TR"];
        struct { const char *name; NSStringCompareOptions o; } k[] = {{"0", 0}, {"l", NSLiteralSearch}, {"c", NSCaseInsensitiveSearch}, {"d", NSDiacriticInsensitiveSearch}, {"w", NSWidthInsensitiveSearch}, {"n", NSNumericSearch}, {"b", NSBackwardsSearch}, {"a", NSAnchoredSearch}, {"ab", NSAnchoredSearch | NSBackwardsSearch}, {"cl", NSCaseInsensitiveSearch | NSLiteralSearch}, {"cd", NSCaseInsensitiveSearch | NSDiacriticInsensitiveSearch}, {"cdw", NSCaseInsensitiveSearch | NSDiacriticInsensitiveSearch | NSWidthInsensitiveSearch}, {"cdwb", NSCaseInsensitiveSearch | NSDiacriticInsensitiveSearch | NSWidthInsensitiveSearch | NSBackwardsSearch}, {"cn", NSCaseInsensitiveSearch | NSNumericSearch}, {"f", NSForcedOrderingSearch}, {"cf", NSCaseInsensitiveSearch | NSForcedOrderingSearch}, {"dl", NSDiacriticInsensitiveSearch | NSLiteralSearch}};
        for (NSString *a in t) for (NSString *b in t) {
            NSMutableString *found = [NSMutableString string], *order = [NSMutableString string]; NSUInteger same = 0;
            for (int i = 0; i < 17; i++) { NSRange x = [a rangeOfString:b options:k[i].o]; if (x.location != NSNotFound) [found appendFormat:@" %s %@", k[i].name, r(x)]; else same++; [order appendString:@[@"<", @"=", @">"][[a compare:b options:k[i].o] + 1]]; }
            NSMutableString *more = [NSMutableString string];
            [more appendFormat:@"%d%d%d%d%d", [a containsString:b], [a localizedCaseInsensitiveContainsString:b], [a localizedStandardContainsString:b], [a hasPrefix:b], [a hasSuffix:b]];
            [more appendFormat:@" %d%@", [a isEqualToString:b], @[@"<", @"=", @">"][[a caseInsensitiveCompare:b] + 1]];
            for (NSLocale *l in @[en, tr]) for (NSNumber *o in @[@0, @(NSCaseInsensitiveSearch), @(NSCaseInsensitiveSearch | NSNumericSearch), @(NSDiacriticInsensitiveSearch)]) [more appendString:@[@"<", @"=", @">"][[a compare:b options:o.unsignedIntegerValue range:NSMakeRange(0, a.length) locale:l] + 1]];
            [more appendFormat:@" %@%@%@", @[@"<", @"=", @">"][[a localizedCompare:b] + 1], @[@"<", @"=", @">"][[a localizedCaseInsensitiveCompare:b] + 1], @[@"<", @"=", @">"][[a localizedStandardCompare:b] + 1]];
            NSArray *split = [a componentsSeparatedByString:b]; NSString *changed = [a stringByReplacingOccurrencesOfString:b withString:@"_"];
            if (split.count > 1) [more appendFormat:@" split %@", plain([split componentsJoinedByString:@"|"])]; if (![changed isEqual:a]) [more appendFormat:@" replaced %@", plain(changed)];
            NSString *prefix = [a commonPrefixWithString:b options:0], *loose = [a commonPrefixWithString:b options:NSCaseInsensitiveSearch]; if (prefix.length || loose.length) [more appendFormat:@" prefix %@,%@", plain(prefix), plain(loose)];
            printf("'%s' '%s': %s |%s | %s\n", plain(a).UTF8String, plain(b).UTF8String, order.UTF8String, found.UTF8String, more.UTF8String);
        }
        for (NSString *a in t) {
            printf("'%s' alone: %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s", plain(a).UTF8String, plain(a.uppercaseString).UTF8String, plain(a.lowercaseString).UTF8String, plain(a.capitalizedString).UTF8String, plain([a uppercaseStringWithLocale:tr]).UTF8String, plain([a lowercaseStringWithLocale:tr]).UTF8String, plain(a.precomposedStringWithCanonicalMapping).UTF8String, plain(a.decomposedStringWithCanonicalMapping).UTF8String, plain(a.precomposedStringWithCompatibilityMapping).UTF8String, plain([a stringByFoldingWithOptions:NSCaseInsensitiveSearch locale:nil]).UTF8String, plain([a stringByFoldingWithOptions:NSDiacriticInsensitiveSearch locale:nil]).UTF8String, plain([a stringByFoldingWithOptions:NSWidthInsensitiveSearch locale:nil]).UTF8String);
            for (NSUInteger i = 0; i < a.length; i++) printf(" %s", r([a rangeOfComposedCharacterSequenceAtIndex:i]).UTF8String); printf("\n");
        }
    }
    return 0;
}
