# 130 methods of Foundation that answer otherwise than macOS, each with a test

**For whoever works on Darling's Foundation:** each line below is a small program that macOS passes and Darling doesn't. Copy one to `src/external/foundation/tests/`, repair the method, and run it again. Nothing of Parallax is needed for that.

27 December 2026. The tests were written by a program, [`parallax fast find`](../../docs/fast.md#from-a-difference-to-a-test), from recorded calls to public methods. Nobody at Darling has looked at them.

| Step | Left |
|---|---|
| Written for methods that differ in the fast lab (Darling `9eee92f9`), whose name occurs in at least one of 219 surveyed applications, and that have enough such calls | 146 |
| macOS 27.3 passes the test and its sealed calls, three times each, as an Apple and as an Intel program | 141 |
| A whole Darling (`375a89756`, built and started, x86-64) fails the test in each of three runs | **130** |

What fell out: answers that depend on the time (2), a service that the sandbox forbids (1), a read beyond the end of a string (1), an answer that belongs to the processor (1), and 11 that this whole Darling passes. Those are the lab's own faults, or belong to a newer version.

## What to know before you use one

- **They show a difference, not its weight.** The calls are generated. Many ask for something odd: an empty string, a range beyond the end, an unknown encoding. Look at the test before you spend time on it.
- **"Applications" counts names, not calls.** It says in how many of 219 applications the name of the message occurs. The receiver may be another class, and the arguments surely are.
- **A few may be macOS's own quirks** that nobody should copy, such as an exception with a surprising name. That is for a person to decide.
- **Many share a cause.** Many lines about `NSNumberFormatter` differ in the same getter, `format`.
- `NAME.sealed.m` holds further calls of the same method that differ. They are for afterwards: a repair that is right in general passes them, too. The numbers in the last column are the calls that differ in the test and in the sealed file.
- To run one in Darling, build it like Darling's own tests: `clang -framework Foundation NAME.m`, without ARC. It prints `ok`, or a line for each failure.

## A trial of the loop

`fast repair` was given the case `-[NSString stringByPaddingToLength:withString:startingAtIndex:]` and four stand-ins for an agent. **No language model was involved.**

| The stand-in | What the loop said | Sealed calls right |
|---|---|---|
| changes nothing | declined | not asked |
| learns the shown answers by heart | repaired in part | 0 of 13 |
| repairs one of two conditions | repaired in part | 11 of 13 |
| repairs both | repaired | 13 of 13 |

The third was meant to be the right repair. The sealed calls showed that it wasn't complete. The records and patches are in [trial/](trial). The [last patch](trial/whole.patch) lets a string be shortened whatever the padding is, as macOS does. In a complete Darling, too (`375a89756`, 28 December 2026): there the test and its sealed calls fail without it and pass with it.

## The list

Those that end the program come first, then by the number of applications.

| Method | Applications | Whole Darling | Calls |
|---|---|---|---|
| [`-[NSMutableString replaceCharactersInRange:withString:]`](tests/nsmutablestring-replace-characters-in-range-with-string-macos.m) | 94 | ends the program | 3 + 3 |
| [`-[NSString dataUsingEncoding:allowLossyConversion:]`](tests/nsstring-data-using-encoding-allow-lossy-conversion-macos.m) | 94 | ends the program in one run of three | 3 + 4 |
| [`-[NSURLComponents setPath:]`](tests/nsurlcomponents-set-path-macos.m) | 72 | ends the program | 2 + 2 |
| [`-[NSString stringByReplacingCharactersInRange:withString:]`](tests/nsstring-string-by-replacing-characters-in-range-with-string-macos.m) | 59 | ends the program | 4 + 12 |
| [`-[NSMutableString replaceOccurrencesOfString:withString:options:range:]`](tests/nsmutablestring-replace-occurrences-of-string-with-string-options-range-macos.m) | 42 | ends the program | 4 + 8 |
| [`-[NSMutableString deleteCharactersInRange:]`](tests/nsmutablestring-delete-characters-in-range-macos.m) | 32 | ends the program | 3 + 3 |
| [`-[NSData compressedDataUsingAlgorithm:error:]`](tests/nsdata-compressed-data-using-algorithm-error-macos.m) | 11 | ends the program | 1 + 2 |
| [`-[NSURLComponents setPercentEncodedPath:]`](tests/nsurlcomponents-set-percent-encoded-path-macos.m) | 10 | ends the program | 2 + 2 |
| [`-[NSData decompressedDataUsingAlgorithm:error:]`](tests/nsdata-decompressed-data-using-algorithm-error-macos.m) | 9 | ends the program | 1 + 2 |
| [`+[NSXMLNode elementWithName:children:attributes:]`](tests/nsxmlnode-element-with-name-children-attributes-macos.m) | 3 | ends the program | 1 + 2 |
| [`-[NSXMLDocument insertChildren:atIndex:]`](tests/nsxmldocument-insert-children-at-index-macos.m) | 1 | ends the program | 1 + 1 |
| [`-[NSString stringByAppendingPathComponent:]`](tests/nsstring-string-by-appending-path-component-macos.m) | 163 | answers otherwise | 2 + 3 |
| [`-[NSError userInfo]`](tests/nserror-user-info-macos.m) | 160 | answers otherwise | 1 + 1 |
| [`-[NSString characterAtIndex:]`](tests/nsstring-character-at-index-macos.m) | 155 | answers otherwise | 2 + 3 |
| [`-[NSString dataUsingEncoding:]`](tests/nsstring-data-using-encoding-macos.m) | 149 | answers otherwise | 2 + 3 |
| [`-[NSString substringWithRange:]`](tests/nsstring-substring-with-range-macos.m) | 149 | answers otherwise | 4 + 12 |
| [`-[NSString substringToIndex:]`](tests/nsstring-substring-to-index-macos.m) | 145 | answers otherwise | 2 + 2 |
| [`-[NSString substringFromIndex:]`](tests/nsstring-substring-from-index-macos.m) | 144 | answers otherwise | 2 + 2 |
| [`-[NSString stringByAppendingPathExtension:]`](tests/nsstring-string-by-appending-path-extension-macos.m) | 129 | answers otherwise | 4 + 7 |
| [`-[NSNumberFormatter setLocale:]`](tests/nsnumberformatter-set-locale-macos.m) | 128 | answers otherwise | 1 + 1 |
| [`-[NSURL checkResourceIsReachableAndReturnError:]`](tests/nsurl-check-resource-is-reachable-and-return-error-macos.m) | 124 | answers otherwise | 1 + 2 |
| [`+[NSJSONSerialization JSONObjectWithData:options:error:]`](tests/nsjsonserialization-j-s-o-n-object-with-data-options-error-macos.m) | 120 | answers otherwise | 1 + 1 |
| [`-[NSURL setResourceValue:forKey:error:]`](tests/nsurl-set-resource-value-for-key-error-macos.m) | 118 | answers otherwise | 4 + 15 |
| [`-[NSDateFormatter setDateStyle:]`](tests/nsdateformatter-set-date-style-macos.m) | 108 | answers otherwise | 2 + 2 |
| [`-[NSDateFormatter setTimeStyle:]`](tests/nsdateformatter-set-time-style-macos.m) | 108 | answers otherwise | 3 + 3 |
| [`-[NSDateIntervalFormatter setDateStyle:]`](tests/nsdateintervalformatter-set-date-style-macos.m) | 108 | answers otherwise | 1 + 1 |
| [`-[NSNumberFormatter setNumberStyle:]`](tests/nsnumberformatter-set-number-style-macos.m) | 97 | answers otherwise | 4 + 22 |
| [`-[NSNumberFormatter setFormat:]`](tests/nsnumberformatter-set-format-macos.m) | 88 | answers otherwise | 4 + 21 |
| [`-[NSURLHandle writeData:]`](tests/nsurlhandle-write-data-macos.m) | 87 | answers otherwise | 1 + 1 |
| [`-[NSURL URLByAppendingPathExtension:]`](tests/nsurl-u-r-l-by-appending-path-extension-macos.m) | 76 | answers otherwise | 1 + 2 |
| [`-[NSNumberFormatter setUsesGroupingSeparator:]`](tests/nsnumberformatter-set-uses-grouping-separator-macos.m) | 64 | answers otherwise | 2 + 3 |
| [`-[NSString lengthOfBytesUsingEncoding:]`](tests/nsstring-length-of-bytes-using-encoding-macos.m) | 60 | answers otherwise | 2 + 3 |
| [`-[NSLocale localizedStringForLocaleIdentifier:]`](tests/nslocale-localized-string-for-locale-identifier-macos.m) | 58 | answers otherwise | 4 + 16 |
| [`-[NSString maximumLengthOfBytesUsingEncoding:]`](tests/nsstring-maximum-length-of-bytes-using-encoding-macos.m) | 54 | answers otherwise | 3 + 3 |
| [`-[NSTimeZone description]`](tests/nstimezone-description-macos.m) | 52 | answers otherwise | 1 + 2 |
| [`-[NSArray makeObjectsPerformSelector:withObject:]`](tests/nsarray-make-objects-perform-selector-with-object-macos.m) | 49 | answers otherwise | 1 + 1 |
| [`-[NSString rangeOfComposedCharacterSequenceAtIndex:]`](tests/nsstring-range-of-composed-character-sequence-at-index-macos.m) | 47 | answers otherwise | 2 + 3 |
| [`-[NSNumberFormatter setMaximumFractionDigits:]`](tests/nsnumberformatter-set-maximum-fraction-digits-macos.m) | 34 | answers otherwise | 4 + 16 |
| [`-[NSOrderedSet objectsAtIndexes:]`](tests/nsorderedset-objects-at-indexes-macos.m) | 28 | answers otherwise | 1 + 2 |
| [`-[NSString lineRangeForRange:]`](tests/nsstring-line-range-for-range-macos.m) | 28 | answers otherwise | 4 + 12 |
| [`-[NSString stringByPaddingToLength:withString:startingAtIndex:]`](tests/nsstring-string-by-padding-to-length-with-string-starting-at-index-macos.m) | 28 | answers otherwise | 4 + 13 |
| [`-[NSDateComponentsFormatter setAllowedUnits:]`](tests/nsdatecomponentsformatter-set-allowed-units-macos.m) | 27 | answers otherwise | 2 + 2 |
| [`-[NSString rangeOfCharacterFromSet:options:range:]`](tests/nsstring-range-of-character-from-set-options-range-macos.m) | 26 | answers otherwise | 4 + 18 |
| [`-[NSTimeZone abbreviationForDate:]`](tests/nstimezone-abbreviation-for-date-macos.m) | 26 | answers otherwise | 2 + 2 |
| [`-[NSString stringByAddingPercentEscapesUsingEncoding:]`](tests/nsstring-string-by-adding-percent-escapes-using-encoding-macos.m) | 25 | answers otherwise | 3 + 3 |
| [`-[NSTimeZone localizedName:locale:]`](tests/nstimezone-localized-name-locale-macos.m) | 25 | answers otherwise | 1 + 1 |
| [`-[NSString rangeOfComposedCharacterSequencesForRange:]`](tests/nsstring-range-of-composed-character-sequences-for-range-macos.m) | 22 | answers otherwise | 4 + 13 |
| [`-[NSString stringByReplacingOccurrencesOfString:withString:options:range:]`](tests/nsstring-string-by-replacing-occurrences-of-string-with-string-options-range-macos.m) | 22 | answers otherwise | 4 + 23 |
| [`-[NSDateComponentsFormatter stringFromTimeInterval:]`](tests/nsdatecomponentsformatter-string-from-time-interval-macos.m) | 21 | answers otherwise | 2 + 3 |
| [`-[NSMutableString insertString:atIndex:]`](tests/nsmutablestring-insert-string-at-index-macos.m) | 21 | answers otherwise | 2 + 2 |
| [`-[NSNumberFormatter setMinimumFractionDigits:]`](tests/nsnumberformatter-set-minimum-fraction-digits-macos.m) | 21 | answers otherwise | 4 + 16 |
| [`-[NSNumberFormatter format]`](tests/nsnumberformatter-format-macos.m) | 20 | answers otherwise | 2 + 3 |
| [`-[NSNumberFormatter setRoundingMode:]`](tests/nsnumberformatter-set-rounding-mode-macos.m) | 19 | answers otherwise | 4 + 13 |
| [`-[NSString canBeConvertedToEncoding:]`](tests/nsstring-can-be-converted-to-encoding-macos.m) | 18 | answers otherwise | 3 + 3 |
| [`-[NSArray descriptionWithLocale:]`](tests/nsarray-description-with-locale-macos.m) | 16 | answers otherwise | 1 + 2 |
| [`-[NSCalendarDate descriptionWithLocale:]`](tests/nscalendardate-description-with-locale-macos.m) | 16 | answers otherwise | 1 + 2 |
| [`-[NSDate descriptionWithLocale:]`](tests/nsdate-description-with-locale-macos.m) | 16 | answers otherwise | 4 + 5 |
| [`-[NSNumber descriptionWithLocale:]`](tests/nsnumber-description-with-locale-macos.m) | 16 | answers otherwise | 3 + 3 |
| [`+[NSProgress removeSubscriber:]`](tests/nsprogress-remove-subscriber-macos.m) | 16 | answers otherwise | 1 + 2 |
| [`-[NSSet descriptionWithLocale:]`](tests/nsset-description-with-locale-macos.m) | 16 | answers otherwise | 1 + 2 |
| [`-[NSNumberFormatter setPositiveFormat:]`](tests/nsnumberformatter-set-positive-format-macos.m) | 15 | answers otherwise | 4 + 21 |
| [`+[NSMapTable mapTableWithKeyOptions:valueOptions:]`](tests/nsmaptable-map-table-with-key-options-value-options-macos.m) | 14 | answers otherwise | 2 + 3 |
| [`-[NSDateFormatter setDoesRelativeDateFormatting:]`](tests/nsdateformatter-set-does-relative-date-formatting-macos.m) | 12 | answers otherwise | 1 + 2 |
| [`-[NSMutableArray insertObjects:atIndexes:]`](tests/nsmutablearray-insert-objects-at-indexes-macos.m) | 12 | answers otherwise | 2 + 3 |
| [`-[NSMutableOrderedSet insertObjects:atIndexes:]`](tests/nsmutableorderedset-insert-objects-at-indexes-macos.m) | 12 | answers otherwise | 1 + 1 |
| [`-[NSNumberFormatter setCurrencyCode:]`](tests/nsnumberformatter-set-currency-code-macos.m) | 10 | answers otherwise | 4 + 21 |
| [`-[NSNumberFormatter setUsesSignificantDigits:]`](tests/nsnumberformatter-set-uses-significant-digits-macos.m) | 10 | answers otherwise | 2 + 3 |
| [`-[NSCalendar maximumRangeOfUnit:]`](tests/nscalendar-maximum-range-of-unit-macos.m) | 9 | answers otherwise | 4 + 11 |
| [`-[NSMutableOrderedSet exchangeObjectAtIndex:withObjectAtIndex:]`](tests/nsmutableorderedset-exchange-object-at-index-with-object-at-index-macos.m) | 9 | answers otherwise | 2 + 3 |
| [`-[NSNumberFormatter setDecimalSeparator:]`](tests/nsnumberformatter-set-decimal-separator-macos.m) | 9 | answers otherwise | 2 + 3 |
| [`-[NSNumberFormatter setMaximumSignificantDigits:]`](tests/nsnumberformatter-set-maximum-significant-digits-macos.m) | 9 | answers otherwise | 4 + 21 |
| [`-[NSURL setResourceValues:error:]`](tests/nsurl-set-resource-values-error-macos.m) | 9 | answers otherwise | 2 + 2 |
| [`-[NSCalendar dateBySettingHour:minute:second:ofDate:options:]`](tests/nscalendar-date-by-setting-hour-minute-second-of-date-options-macos.m) | 8 | answers otherwise | 4 + 14 |
| [`-[NSCalendar dateBySettingUnit:value:ofDate:options:]`](tests/nscalendar-date-by-setting-unit-value-of-date-options-macos.m) | 8 | answers otherwise | 4 + 14 |
| [`-[NSCalendar isDate:equalToDate:toUnitGranularity:]`](tests/nscalendar-is-date-equal-to-date-to-unit-granularity-macos.m) | 8 | answers otherwise | 4 + 6 |
| [`-[NSCalendar minimumRangeOfUnit:]`](tests/nscalendar-minimum-range-of-unit-macos.m) | 8 | answers otherwise | 4 + 11 |
| [`-[NSCalendar nextDateAfterDate:matchingComponents:options:]`](tests/nscalendar-next-date-after-date-matching-components-options-macos.m) | 8 | answers otherwise | 2 + 2 |
| [`-[NSURL checkPromisedItemIsReachableAndReturnError:]`](tests/nsurl-check-promised-item-is-reachable-and-return-error-macos.m) | 8 | answers otherwise | 1 + 2 |
| [`-[NSURL promisedItemResourceValuesForKeys:error:]`](tests/nsurl-promised-item-resource-values-for-keys-error-macos.m) | 8 | answers otherwise | 4 + 4 |
| [`-[NSURL propertyForKey:]`](tests/nsurl-property-for-key-macos.m) | 8 | answers otherwise | 4 + 16 |
| [`-[NSURLHandle propertyForKey:]`](tests/nsurlhandle-property-for-key-macos.m) | 8 | answers otherwise | 2 + 3 |
| [`-[NSDateFormatter setLenient:]`](tests/nsdateformatter-set-lenient-macos.m) | 7 | answers otherwise | 1 + 2 |
| [`-[NSDateComponentsFormatter stringFromDate:toDate:]`](tests/nsdatecomponentsformatter-string-from-date-to-date-macos.m) | 6 | answers otherwise | 1 + 2 |
| [`+[NSHashTable hashTableWithOptions:]`](tests/nshashtable-hash-table-with-options-macos.m) | 6 | answers otherwise | 1 + 2 |
| [`+[NSTextCheckingResult correctionCheckingResultWithRange:replacementString:alternativeStrings:]`](tests/nstextcheckingresult-correction-checking-result-with-range-replacement-string-alternative-strings-macos.m) | 6 | answers otherwise | 3 + 4 |
| [`+[NSDataDetector dataDetectorWithTypes:error:]`](tests/nsdatadetector-data-detector-with-types-error-macos.m) | 5 | answers otherwise | 2 + 2 |
| [`+[NSLinguisticTagger dominantLanguageForString:]`](tests/nslinguistictagger-dominant-language-for-string-macos.m) | 5 | answers otherwise | 2 + 2 |
| [`-[NSNumberFormatter setExponentSymbol:]`](tests/nsnumberformatter-set-exponent-symbol-macos.m) | 5 | answers otherwise | 2 + 3 |
| [`-[NSTimeZone abbreviation]`](tests/nstimezone-abbreviation-macos.m) | 5 | answers otherwise | 1 + 1 |
| [`-[NSURL setProperty:forKey:]`](tests/nsurl-set-property-for-key-macos.m) | 5 | answers otherwise | 4 + 8 |
| [`-[NSNumberFormatter setGroupingSeparator:]`](tests/nsnumberformatter-set-grouping-separator-macos.m) | 4 | answers otherwise | 2 + 3 |
| [`-[NSNumberFormatter setMinimumIntegerDigits:]`](tests/nsnumberformatter-set-minimum-integer-digits-macos.m) | 4 | answers otherwise | 4 + 16 |
| [`-[NSArray descriptionWithLocale:indent:]`](tests/nsarray-description-with-locale-indent-macos.m) | 3 | answers otherwise | 2 + 2 |
| [`-[NSArray indexOfObject:inRange:]`](tests/nsarray-index-of-object-in-range-macos.m) | 3 | answers otherwise | 2 + 2 |
| [`-[NSNumberFormatter setHasThousandSeparators:]`](tests/nsnumberformatter-set-has-thousand-separators-macos.m) | 3 | answers otherwise | 2 + 3 |
| [`-[NSNumberFormatter setNotANumberSymbol:]`](tests/nsnumberformatter-set-not-a-number-symbol-macos.m) | 3 | answers otherwise | 2 + 3 |
| [`-[NSNumberFormatter setPositiveSuffix:]`](tests/nsnumberformatter-set-positive-suffix-macos.m) | 3 | answers otherwise | 4 + 19 |
| [`-[NSCalendar dateWithEra:year:month:day:hour:minute:second:nanosecond:]`](tests/nscalendar-date-with-era-year-month-day-hour-minute-second-nanosecond-macos.m) | 2 | answers otherwise | 1 + 2 |
| [`-[NSMutableOrderedSet moveObjectsAtIndexes:toIndex:]`](tests/nsmutableorderedset-move-objects-at-indexes-to-index-macos.m) | 2 | answers otherwise | 2 + 2 |
| [`-[NSNumberFormatter setAlwaysShowsDecimalSeparator:]`](tests/nsnumberformatter-set-always-shows-decimal-separator-macos.m) | 2 | answers otherwise | 2 + 2 |
| [`-[NSNumberFormatter setCurrencyDecimalSeparator:]`](tests/nsnumberformatter-set-currency-decimal-separator-macos.m) | 2 | answers otherwise | 4 + 6 |
| [`-[NSNumberFormatter setCurrencySymbol:]`](tests/nsnumberformatter-set-currency-symbol-macos.m) | 2 | answers otherwise | 4 + 6 |
| [`-[NSNumberFormatter setMaximumIntegerDigits:]`](tests/nsnumberformatter-set-maximum-integer-digits-macos.m) | 2 | answers otherwise | 4 + 11 |
| [`-[NSNumberFormatter setMultiplier:]`](tests/nsnumberformatter-set-multiplier-macos.m) | 2 | answers otherwise | 3 + 3 |
| [`-[NSNumberFormatter setNegativeFormat:]`](tests/nsnumberformatter-set-negative-format-macos.m) | 2 | answers otherwise | 4 + 21 |
| [`-[NSNumberFormatter setNegativePrefix:]`](tests/nsnumberformatter-set-negative-prefix-macos.m) | 2 | answers otherwise | 4 + 17 |
| [`-[NSSocketPortNameServer portForName:]`](tests/nssocketportnameserver-port-for-name-macos.m) | 2 | answers otherwise | 2 + 3 |
| [`+[NSDateComponentsFormatter localizedStringFromDateComponents:unitsStyle:]`](tests/nsdatecomponentsformatter-localized-string-from-date-components-units-style-macos.m) | 1 | answers otherwise | 1 + 1 |
| [`-[NSEnergyFormatter stringFromValue:unit:]`](tests/nsenergyformatter-string-from-value-unit-macos.m) | 1 | answers otherwise | 3 + 3 |
| [`-[NSLengthFormatter stringFromValue:unit:]`](tests/nslengthformatter-string-from-value-unit-macos.m) | 1 | answers otherwise | 3 + 4 |
| [`+[NSLinguisticTagger availableTagSchemesForUnit:language:]`](tests/nslinguistictagger-available-tag-schemes-for-unit-language-macos.m) | 1 | answers otherwise | 3 + 3 |
| [`-[NSLocale collationIdentifier]`](tests/nslocale-collation-identifier-macos.m) | 1 | answers otherwise | 2 + 2 |
| [`-[NSMassFormatter stringFromValue:unit:]`](tests/nsmassformatter-string-from-value-unit-macos.m) | 1 | answers otherwise | 3 + 4 |
| [`-[NSMutableArray replaceObjectsAtIndexes:withObjects:]`](tests/nsmutablearray-replace-objects-at-indexes-with-objects-macos.m) | 1 | answers otherwise | 2 + 3 |
| [`-[NSMutableOrderedSet replaceObjectsAtIndexes:withObjects:]`](tests/nsmutableorderedset-replace-objects-at-indexes-with-objects-macos.m) | 1 | answers otherwise | 1 + 1 |
| [`-[NSNumberFormatter negativeFormat]`](tests/nsnumberformatter-negative-format-macos.m) | 1 | answers otherwise | 2 + 2 |
| [`-[NSNumberFormatter setCurrencyGroupingSeparator:]`](tests/nsnumberformatter-set-currency-grouping-separator-macos.m) | 1 | answers otherwise | 2 + 3 |
| [`-[NSNumberFormatter setMinimumSignificantDigits:]`](tests/nsnumberformatter-set-minimum-significant-digits-macos.m) | 1 | answers otherwise | 4 + 21 |
| [`-[NSNumberFormatter setNegativeSuffix:]`](tests/nsnumberformatter-set-negative-suffix-macos.m) | 1 | answers otherwise | 4 + 19 |
| [`-[NSNumberFormatter setPaddingCharacter:]`](tests/nsnumberformatter-set-padding-character-macos.m) | 1 | answers otherwise | 4 + 17 |
| [`-[NSNumberFormatter setPercentSymbol:]`](tests/nsnumberformatter-set-percent-symbol-macos.m) | 1 | answers otherwise | 4 + 6 |
| [`-[NSNumberFormatter setPositivePrefix:]`](tests/nsnumberformatter-set-positive-prefix-macos.m) | 1 | answers otherwise | 4 + 17 |
| [`-[NSNumberFormatter setThousandSeparator:]`](tests/nsnumberformatter-set-thousand-separator-macos.m) | 1 | answers otherwise | 2 + 3 |
| [`-[NSNumberFormatter setZeroSymbol:]`](tests/nsnumberformatter-set-zero-symbol-macos.m) | 1 | answers otherwise | 4 + 16 |
| [`+[NSPredicate predicateFromMetadataQueryString:]`](tests/nspredicate-predicate-from-metadata-query-string-macos.m) | 1 | answers otherwise | 2 + 3 |
| [`-[NSSocketPortNameServer portForName:host:]`](tests/nssocketportnameserver-port-for-name-host-macos.m) | 1 | answers otherwise | 3 + 4 |
| [`-[NSSocketPortNameServer removePortForName:]`](tests/nssocketportnameserver-remove-port-for-name-macos.m) | 1 | answers otherwise | 2 + 3 |
| [`-[NSURLComponents setEncodedHost:]`](tests/nsurlcomponents-set-encoded-host-macos.m) | 1 | answers otherwise | 2 + 2 |
| [`-[NSXMLDocument objectByApplyingXSLT:arguments:error:]`](tests/nsxmldocument-object-by-applying-x-s-l-t-arguments-error-macos.m) | 1 | answers otherwise | 2 + 2 |
| [`-[NSXMLDTD insertChildren:atIndex:]`](tests/nsxmldtd-insert-children-at-index-macos.m) | 1 | answers otherwise | 1 + 2 |
