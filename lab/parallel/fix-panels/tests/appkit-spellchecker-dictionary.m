// NSSpellChecker checks with a dictionary in Hunspell's format from Library/Spelling, the folder and the format that macOS takes too. The dictionary is made here, for a language that no computer has, so the
// answers depend on nothing else. What is asked for its form (NSNotFound, nil, -1, the order of the guesses) was observed on macOS 27.3.1.
#import <AppKit/AppKit.h>
#include <stdio.h>

static int failures;
static void expect(BOOL ok, const char *what) { if (!ok) { fprintf(stderr, "FAIL: %s\n", what); failures++; } }

static NSString *wrong(NSString *text, NSInteger tag) {
    NSMutableArray *words = [NSMutableArray array];
    for (NSTextCheckingResult *r in [[NSSpellChecker sharedSpellChecker] checkString: text range: NSMakeRange(0, [text length]) types: NSTextCheckingTypeSpelling options: nil inSpellDocumentWithTag: tag orthography: NULL wordCount: NULL])
        [words addObject: [text substringWithRange: [r range]]];
    return [words componentsJoinedByString: @" "];
}

int main(void) { @autoreleasepool {
    NSString *folder = [NSHomeDirectory() stringByAppendingPathComponent: @"Library/Spelling"], *stem = [folder stringByAppendingPathComponent: @"qx"];
    NSString *aff = @"SET UTF-8\nTRY esianrtolcdugmphbyfvkwz\nNOSUGGEST !\nREP 1\nREP f ph\nPFX U Y 1\nPFX U 0 un .\nSFX S Y 3\nSFX S y ies [^aeiou]y\nSFX S 0 s [aeiou]y\nSFX S 0 s [^y]\nSFX R Y 1\nSFX R 0 er/S [^e]\n";
    NSString *dic = @"16\nlock/US\nstory/S\nday/S\ndrink/RS\nParis\ntext\ntest\nnext\ntent\ntexts\nthe\nphone/S\nhello\ndamn/!\ndon't\nstra\u00dfe\n";

    [NSApplication sharedApplication];
    [[NSFileManager defaultManager] createDirectoryAtPath: folder withIntermediateDirectories: YES attributes: nil error: NULL];
    [aff writeToFile: [stem stringByAppendingPathExtension: @"aff"] atomically: YES encoding: NSUTF8StringEncoding error: NULL];
    [dic writeToFile: [stem stringByAppendingPathExtension: @"dic"] atomically: YES encoding: NSUTF8StringEncoding error: NULL];

    NSSpellChecker *checker = [NSSpellChecker sharedSpellChecker]; NSInteger tag = [NSSpellChecker uniqueSpellDocumentTag];
    expect([[checker availableLanguages] containsObject: @"qx"], "the dictionary's language is there");
    expect([checker setLanguage: @"qx"] && [[checker language] isEqual: @"qx"], "and can be chosen");

    expect([wrong(@"The locks unlock, the stories, days; a drinker's drinkers!", tag) isEqual: @""], "words with what stands before and after them");
    expect([wrong(@"lockes storys dayes undrink drinkeres", tag) isEqual: @"lockes storys dayes undrink drinkeres"], "and not with what may not");
    expect([wrong(@"Text TEXT Paris PARIS paris", tag) isEqual: @"paris"], "capitals: at the beginning, everywhere, and of a name");
    expect([wrong(@"don't don\u2019t \u041f\u0440\u0438\u0432\u0435\u0442 STRA\u1e9eE x1y me@home.xy file.txt http://qqq.zz/zzz", tag) isEqual: @""], "what is no word of this language is left alone");

    NSRange none = [checker checkSpellingOfString: @"the text" startingAt: 0], one = [checker checkSpellingOfString: @"teh text tetx" startingAt: 0], two = [checker checkSpellingOfString: @"teh text tetx" startingAt: 3];
    expect(none.location == NSNotFound && none.length == 0, "nothing wrong is NSNotFound, 0");
    expect(NSEqualRanges(one, NSMakeRange(0, 3)) && NSEqualRanges(two, NSMakeRange(9, 4)), "the first one that is wrong, from there");
    expect(NSEqualRanges([checker checkSpellingOfString: @"teh text" startingAt: 4 language: @"qx" wrap: YES inSpellDocumentWithTag: tag wordCount: NULL], NSMakeRange(0, 3)), "round the end");
    expect([checker checkSpellingOfString: @"text 1" startingAt: 11].location == NSNotFound, "behind the end");

    NSArray *guesses = [checker guessesForWordRange: NSMakeRange(0, 4) inString: @"text" language: @"qx" inSpellDocumentWithTag: tag];
    expect([guesses isEqual: [NSArray arrayWithObjects: @"test", @"next", @"tent", @"texts", nil]], "guesses: a letter changed, then one more, by how common the letters are");
    expect([[checker guessesForWordRange: NSMakeRange(0, 3) inString: @"teh" language: @"qx" inSpellDocumentWithTag: tag] containsObject: @"the"], "two letters swapped");
    expect([[[checker guessesForWordRange: NSMakeRange(0, 4) inString: @"Fone" language: @"qx" inSpellDocumentWithTag: tag] firstObject] isEqual: @"Phone"], "a usual mistake, and the capital stays");
    expect([[[checker guessesForWordRange: NSMakeRange(0, 5) inString: @"paris" language: @"qx" inSpellDocumentWithTag: tag] firstObject] isEqual: @"Paris"], "a name");
    expect(![[checker guessesForWordRange: NSMakeRange(0, 4) inString: @"damm" language: @"qx" inSpellDocumentWithTag: tag] containsObject: @"damn"], "what isn't to be suggested");
    expect([checker guessesForWordRange: NSMakeRange(3, 40) inString: @"text" language: @"qx" inSpellDocumentWithTag: tag] == nil, "nil for a range outside");
    expect([[checker completionsForPartialWordRange: NSMakeRange(0, 3) inString: @"tex" language: @"qx" inSpellDocumentWithTag: tag] isEqual: [NSArray arrayWithObjects: @"text", @"texts", nil]], "completions");
    expect([checker countWordsInString: @"text 1" language: @"qx"] == 2 && [checker countWordsInString: @"text 1" language: @"nowhere"] == -1, "words are counted, and -1 for a language that isn't there");

    expect([checker ignoredWordsInSpellDocumentWithTag: tag] == nil, "none ignored is nil");
    [checker ignoreWord: @"zzyx" inSpellDocumentWithTag: tag];
    expect([wrong(@"zzyx", tag) isEqual: @""] && [wrong(@"zzyx", tag + 1) isEqual: @"zzyx"], "ignored in its document only");
    [checker setIgnoredWords: [NSArray arrayWithObject: @"zzyy"] inSpellDocumentWithTag: tag];
    expect([wrong(@"zzyx zzyy", tag) isEqual: @"zzyx"], "others take their place");
    [checker closeSpellDocumentWithTag: tag];
    expect([wrong(@"zzyy", tag) isEqual: @"zzyy"], "forgotten with the document");
    if (![checker hasLearnedWord: @"zzyzxw"]) {
        [checker learnWord: @"zzyzxw"];
        expect([checker hasLearnedWord: @"zzyzxw"] && [wrong(@"zzyzxw", tag) isEqual: @""], "learned");
        expect([[NSString stringWithContentsOfFile: [folder stringByAppendingPathComponent: @"LocalDictionary"] encoding: NSUTF8StringEncoding error: NULL] rangeOfString: @"zzyzxw"].length > 0, "and kept for other programs");
        [checker unlearnWord: @"zzyzxw"];
        expect(![checker hasLearnedWord: @"zzyzxw"] && [wrong(@"zzyzxw", tag) isEqual: @"zzyzxw"], "and unlearned");
    }
    [[NSFileManager defaultManager] removeItemAtPath: [stem stringByAppendingPathExtension: @"aff"] error: NULL];
    [[NSFileManager defaultManager] removeItemAtPath: [stem stringByAppendingPathExtension: @"dic"] error: NULL];
    printf(failures ? "FAIL\n" : "PASS\n");
    return failures != 0;
} }
