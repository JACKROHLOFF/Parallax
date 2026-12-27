"""The values that calls are made with: source text, so that the same text drives the big program and the small one kept for a finding.

RECEIVERS: objects of a class to call methods on (without an entry: init, or a frame for views). ARGUMENTS: values for a parameter's type.
Edge values come first in thought: empty, nil, out of range, not a number, characters outside the first plane."""

DATE = "[NSDate dateWithTimeIntervalSinceReferenceDate:%s]"
FRAME = "NSMakeRect(10, 20, 200, 100)"

RECEIVERS = {
    "NSString": ['@""', '@"Hello World"', '@"a/b/c.txt"', '@"  42.5abc "', '[NSString stringWithUTF8String:"\\xc3\\xa4\\xc3\\xb6 \\xe6\\x97\\xa5\\xe6\\x9c\\xac \\xf0\\x9f\\x91\\xa9\\xe2\\x80\\x8d\\xf0\\x9f\\x91\\xa7"]', '@"~/x//y/../z.tar.gz"', '@"line one\\nline two\\r\\nthree"'],
    "NSMutableString": ['[NSMutableString stringWithString:@"Hello World"]', '[NSMutableString string]'],
    "NSNumber": ["[NSNumber numberWithInt:0]", "[NSNumber numberWithInt:-7]", "[NSNumber numberWithDouble:3.75]", "[NSNumber numberWithBool:YES]", "[NSNumber numberWithUnsignedLongLong:18446744073709551615ULL]", "[NSNumber numberWithDouble:NAN]", "[NSNumber numberWithDouble:1e300]"],
    "NSDecimalNumber": ['[NSDecimalNumber decimalNumberWithString:@"12.345"]', "[NSDecimalNumber zero]", "[NSDecimalNumber notANumber]", '[NSDecimalNumber decimalNumberWithString:@"-0.001"]'],
    "NSValue": ["[NSValue valueWithRange:NSMakeRange(3, 4)]", "[NSValue valueWithPointer:NULL]"],
    "NSArray": ["[NSArray array]", '[NSArray arrayWithObjects:@"b", @"a", @"c", nil]', "[NSArray arrayWithObjects:[NSNumber numberWithInt:3], [NSNumber numberWithInt:1], [NSNumber numberWithInt:2], nil]", '[NSArray arrayWithObjects:@"x", [NSArray arrayWithObject:@"y"], [NSNull null], nil]'],
    "NSMutableArray": ["[NSMutableArray array]", '[NSMutableArray arrayWithObjects:@"b", @"a", @"c", @"a", nil]'],
    "NSDictionary": ["[NSDictionary dictionary]", '[NSDictionary dictionaryWithObject:@"v" forKey:@"k"]', '[NSDictionary dictionaryWithObjectsAndKeys:[NSNumber numberWithInt:1], @"one", [NSNumber numberWithInt:2], @"two", nil]'],
    "NSMutableDictionary": ['[NSMutableDictionary dictionaryWithObject:@"v" forKey:@"k"]'],
    "NSSet": ["[NSSet set]", '[NSSet setWithObject:@"a"]'],
    "NSMutableSet": ['[NSMutableSet setWithObject:@"a"]'],
    "NSCountedSet": ['[NSCountedSet setWithObject:@"a"]'],
    "NSOrderedSet": ["[NSOrderedSet orderedSet]", '[NSOrderedSet orderedSetWithObjects:@"b", @"a", @"c", nil]'],
    "NSMutableOrderedSet": ['[NSMutableOrderedSet orderedSetWithObjects:@"b", @"a", @"c", nil]'],
    "NSData": ["[NSData data]", '[NSData dataWithBytes:"Hello\\0World" length:11]', '[NSData dataWithBytes:"\\xff\\xfe\\x41\\x00" length:4]'],
    "NSMutableData": ['[NSMutableData dataWithBytes:"Hello\\0World" length:11]', "[NSMutableData data]"],
    "NSDate": [DATE % "0", DATE % "788918400.25", DATE % "-1e9"],
    "NSURL": ['[NSURL URLWithString:@"https://user:pw@example.com:8080/a/b%20c.txt?q=1&r=2#frag"]', '[NSURL fileURLWithPath:@"/private/tmp/x.txt"]', '[NSURL URLWithString:@"../rel/path" relativeToURL:[NSURL URLWithString:@"http://example.com/a/b/c"]]', '[NSURL URLWithString:@"mailto:a@example.com"]'],
    "NSURLComponents": ['[NSURLComponents componentsWithString:@"https://user:pw@example.com:8080/a/b%20c.txt?q=1&r=#frag"]', "[[[NSURLComponents alloc] init] autorelease]"],
    "NSURLRequest": ['[NSURLRequest requestWithURL:[NSURL URLWithString:@"http://example.com/"]]'],
    "NSMutableURLRequest": ['[NSMutableURLRequest requestWithURL:[NSURL URLWithString:@"http://example.com/"]]'],
    "NSLocale": ['[NSLocale localeWithLocaleIdentifier:@"en_US"]', '[NSLocale localeWithLocaleIdentifier:@"de_DE"]', '[NSLocale localeWithLocaleIdentifier:@"ar_EG"]', '[NSLocale localeWithLocaleIdentifier:@""]'],
    "NSTimeZone": ['[NSTimeZone timeZoneWithName:@"America/New_York"]', "[NSTimeZone timeZoneForSecondsFromGMT:5400]", '[NSTimeZone timeZoneWithName:@"Europe/Berlin"]'],
    "NSCalendar": ["gregorian()", '[[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierHebrew] autorelease]', '[[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierISO8601] autorelease]'],
    "NSDateComponents": ["components()", "[[[NSDateComponents alloc] init] autorelease]"],
    "NSDateFormatter": ["dateFormatter(@\"en_US\")", "dateFormatter(@\"de_DE\")", "dateFormatter(@\"ja_JP\")"],
    "NSNumberFormatter": ["numberFormatter(@\"en_US\", 1)", "numberFormatter(@\"de_DE\", 2)", "numberFormatter(@\"en_US\", 3)", "numberFormatter(@\"en_US\", 5)", "[[[NSNumberFormatter alloc] init] autorelease]"],
    "NSCharacterSet": ["[NSCharacterSet alphanumericCharacterSet]", '[NSCharacterSet characterSetWithCharactersInString:@"abc"]', "[NSCharacterSet whitespaceAndNewlineCharacterSet]"],
    "NSMutableCharacterSet": ['[NSMutableCharacterSet characterSetWithCharactersInString:@"abc"]'],
    "NSIndexSet": ["[NSIndexSet indexSet]", "[NSIndexSet indexSetWithIndexesInRange:NSMakeRange(2, 5)]"],
    "NSMutableIndexSet": ["[NSMutableIndexSet indexSetWithIndexesInRange:NSMakeRange(2, 5)]"],
    "NSIndexPath": ["[NSIndexPath indexPathWithIndex:4]", "[[NSIndexPath indexPathWithIndex:1] indexPathByAddingIndex:2]"],
    "NSScanner": ['[NSScanner scannerWithString:@" 42 -3.5e2 abc 0x1F"]', '[NSScanner scannerWithString:@""]'],
    "NSPredicate": ['[NSPredicate predicateWithFormat:@"SELF CONTAINS[cd] \'a\'"]', '[NSPredicate predicateWithFormat:@"a > 3 AND b == \'x\'"]', "[NSPredicate predicateWithValue:YES]"],
    "NSExpression": ['[NSExpression expressionWithFormat:@"1 + 2 * 3"]', '[NSExpression expressionForConstantValue:@"x"]', '[NSExpression expressionForKeyPath:@"length"]'],
    "NSRegularExpression": ['[NSRegularExpression regularExpressionWithPattern:@"(\\\\w+) (\\\\w+)" options:0 error:NULL]', '[NSRegularExpression regularExpressionWithPattern:@"l" options:1 error:NULL]'],
    "NSSortDescriptor": ['[NSSortDescriptor sortDescriptorWithKey:@"length" ascending:NO]', '[NSSortDescriptor sortDescriptorWithKey:@"self" ascending:YES selector:@selector(caseInsensitiveCompare:)]'],
    "NSUUID": ['[[[NSUUID alloc] initWithUUIDString:@"E621E1F8-C36C-495A-93FC-0C247A3E6E5F"] autorelease]'],
    "NSError": ['[NSError errorWithDomain:NSCocoaErrorDomain code:260 userInfo:nil]', '[NSError errorWithDomain:NSPOSIXErrorDomain code:2 userInfo:[NSDictionary dictionaryWithObject:@"why" forKey:NSLocalizedDescriptionKey]]', "[NSError errorWithDomain:NSURLErrorDomain code:-1001 userInfo:nil]"],
    "NSException": ['[NSException exceptionWithName:@"N" reason:@"R" userInfo:nil]'],
    "NSNotification": ['[NSNotification notificationWithName:@"N" object:@"o" userInfo:[NSDictionary dictionaryWithObject:@"v" forKey:@"k"]]'],
    "NSAttributedString": ['[[[NSAttributedString alloc] initWithString:@"Hello World" attributes:[NSDictionary dictionaryWithObject:@"v" forKey:@"custom"]] autorelease]', "styled()"],
    "NSMutableAttributedString": ["[[styled() mutableCopy] autorelease]"],
    "NSTextStorage": ["[[[NSTextStorage alloc] initWithAttributedString:styled()] autorelease]"],
    "NSBundle": ["[NSBundle mainBundle]", '[NSBundle bundleWithPath:@"/System/Library/Frameworks/Foundation.framework"]'],
    "NSFileManager": ["[NSFileManager defaultManager]"], "NSUserDefaults": ["[[[NSUserDefaults alloc] initWithSuiteName:@\"maclab.lab\"] autorelease]"],
    "NSProcessInfo": ["[NSProcessInfo processInfo]"], "NSNotificationCenter": ["[[[NSNotificationCenter alloc] init] autorelease]"],
    "NSNull": ["[NSNull null]"], "NSDateInterval": ["[[[NSDateInterval alloc] initWithStartDate:" + DATE % "0" + " duration:3600] autorelease]"],
    "NSMeasurement": ["[[[NSMeasurement alloc] initWithDoubleValue:5 unit:[NSUnitLength kilometers]] autorelease]"],
    "NSURLQueryItem": ['[NSURLQueryItem queryItemWithName:@"n" value:@"v w"]'],
    "NSPersonNameComponents": ["personName()"],
    "NSTextCheckingResult": ["[NSTextCheckingResult replacementCheckingResultWithRange:NSMakeRange(1, 2) replacementString:@\"x\"]"],
    "NSAffineTransform": ["transform()", "[NSAffineTransform transform]"],
    "NSColor": ["[NSColor redColor]", "[NSColor colorWithCalibratedWhite:0.5 alpha:0.25]", "[NSColor colorWithSRGBRed:0.2 green:0.4 blue:0.6 alpha:0.8]", "[NSColor labelColor]", "[NSColor controlAccentColor]"],
    "NSColorSpace": ["[NSColorSpace sRGBColorSpace]", "[NSColorSpace deviceGrayColorSpace]", "[NSColorSpace genericCMYKColorSpace]"],
    "NSFont": ["[NSFont systemFontOfSize:13]", "[NSFont boldSystemFontOfSize:20]", '[NSFont fontWithName:@"Helvetica" size:12]', "[NSFont monospacedSystemFontOfSize:11 weight:0]"],
    "NSFontDescriptor": ["[[NSFont systemFontOfSize:13] fontDescriptor]"], "NSFontManager": ["[NSFontManager sharedFontManager]"],
    "NSBezierPath": ["curve()", "[NSBezierPath bezierPathWithOvalInRect:NSMakeRect(1, 2, 30, 40)]", "[NSBezierPath bezierPath]", "[NSBezierPath bezierPathWithRoundedRect:NSMakeRect(0, 0, 50, 20) xRadius:5 yRadius:5]"],
    "NSImage": ["picture()", "[[[NSImage alloc] initWithSize:NSMakeSize(20, 10)] autorelease]"],
    "NSBitmapImageRep": ["bitmap()"], "NSGradient": ["[[[NSGradient alloc] initWithStartingColor:[NSColor redColor] endingColor:[NSColor blueColor]] autorelease]"],
    "NSCursor": ["[NSCursor arrowCursor]", "[NSCursor IBeamCursor]"], "NSScreen": ["[NSScreen mainScreen]"], "NSWorkspace": ["[NSWorkspace sharedWorkspace]"],
    "NSApplication": ["NSApp"], "NSPasteboard": ["[NSPasteboard pasteboardWithUniqueName]"],
    "NSMutableParagraphStyle": ["[[[NSParagraphStyle defaultParagraphStyle] mutableCopy] autorelease]"], "NSParagraphStyle": ["[NSParagraphStyle defaultParagraphStyle]"],
    "NSTextTab": ["[[[NSTextTab alloc] initWithType:NSLeftTabStopType location:50] autorelease]"],
    "NSMenu": ["menu()", '[[[NSMenu alloc] initWithTitle:@"T"] autorelease]'], "NSMenuItem": ["[menu() itemAtIndex:0]", "[NSMenuItem separatorItem]"],
    "NSWindow": ["window()"], "NSPanel": ["[[[NSPanel alloc] initWithContentRect:" + FRAME + " styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:YES] autorelease]"],
    "NSEvent": ["[NSEvent keyEventWithType:NSEventTypeKeyDown location:NSMakePoint(1, 2) modifierFlags:NSEventModifierFlagShift timestamp:5 windowNumber:0 context:nil characters:@\"A\" charactersIgnoringModifiers:@\"a\" isARepeat:NO keyCode:0]", "[NSEvent mouseEventWithType:NSEventTypeLeftMouseDown location:NSMakePoint(3, 4) modifierFlags:0 timestamp:5 windowNumber:0 context:nil eventNumber:7 clickCount:2 pressure:1]"],
    "NSLayoutConstraint": ["constraint()"], "NSTableColumn": ['[[[NSTableColumn alloc] initWithIdentifier:@"c"] autorelease]'],
    "NSTabViewItem": ['[[[NSTabViewItem alloc] initWithIdentifier:@"i"] autorelease]'], "NSToolbar": ['[[[NSToolbar alloc] initWithIdentifier:@"t"] autorelease]'],
    "NSToolbarItem": ['[[[NSToolbarItem alloc] initWithItemIdentifier:@"t"] autorelease]'], "NSTableView": ["table()"], "NSOutlineView": ["[[[NSOutlineView alloc] initWithFrame:" + FRAME + "] autorelease]"],
    "NSTextView": ["textView()"], "NSTextField": ["[[[NSTextField alloc] initWithFrame:" + FRAME + "] autorelease]", '[NSTextField labelWithString:@"Hello World"]'],
    "NSButton": ["[[[NSButton alloc] initWithFrame:" + FRAME + "] autorelease]", '[NSButton buttonWithTitle:@"Push" target:nil action:NULL]', '[NSButton checkboxWithTitle:@"Check" target:nil action:NULL]'],
    "NSPopUpButton": ["popup()"], "NSSegmentedControl": ["segments()"], "NSComboBox": ["combo()"], "NSStackView": ["stack()"], "NSScrollView": ["scroll()"],
    "NSLayoutManager": ["layoutManager()"], "NSTextContainer": ["[[[NSTextContainer alloc] initWithContainerSize:NSMakeSize(100, 1000)] autorelease]"],
    "NSOperationQueue": ["[[[NSOperationQueue alloc] init] autorelease]"], "NSUndoManager": ["[[[NSUndoManager alloc] init] autorelease]"],
    "CALayer": ["layer()", "[CALayer layer]"], "CAShapeLayer": ["shapeLayer()"], "CATextLayer": ["textLayer()"], "CAGradientLayer": ["[CAGradientLayer layer]"],
    "CAMediaTimingFunction": ["[CAMediaTimingFunction functionWithName:kCAMediaTimingFunctionEaseInEaseOut]", "[CAMediaTimingFunction functionWithControlPoints:0.1 :0.2 :0.3 :0.4]"],
    "CABasicAnimation": ['[CABasicAnimation animationWithKeyPath:@"opacity"]'], "CAKeyframeAnimation": ['[CAKeyframeAnimation animationWithKeyPath:@"position"]'], "CASpringAnimation": ['[CASpringAnimation animationWithKeyPath:@"opacity"]'],
    "UTType": ['[UTType typeWithIdentifier:@"public.png"]', '[UTType typeWithFilenameExtension:@"txt"]', '[UTType typeWithIdentifier:@"public.folder"]'],
}

NUMBERS = ["0", "1", "-1", "2.5", "100", "NAN", "-0.75"]
WHOLE = ["0", "1", "2", "-1", "5", "3"]
UNSIGNED = ["0", "1", "2", "5", "3", "NSNotFound"]
ARGUMENTS = {
    "double": NUMBERS, "float": NUMBERS, "long": WHOLE, "int": WHOLE, "short": WHOLE, "char": ["65", "0"], "long long": WHOLE,
    "unsigned long": UNSIGNED, "unsigned int": ["0", "1", "2", "5", "255"], "unsigned long long": ["0", "1", "2", "5"], "unsigned short": ["0", "97", "65", "228"], "unsigned char": ["0", "65", "255"],
    "_Bool": ["1", "0"], "signed char": ["1", "0"], "enum": ["0", "1", "2", "3", "4", "-1"],
    "struct _NSRange": ["NSMakeRange(0, 0)", "NSMakeRange(0, 3)", "NSMakeRange(1, 4)", "NSMakeRange(2, 1000)", "NSMakeRange(NSNotFound, 0)"],
    "struct CGPoint": ["NSMakePoint(0, 0)", "NSMakePoint(15, 25)", "NSMakePoint(-3.5, 1000)"], "struct CGSize": ["NSMakeSize(0, 0)", "NSMakeSize(30, 12.5)", "NSMakeSize(-1, 5)"],
    "struct CGRect": ["NSMakeRect(0, 0, 50, 20)", "NSZeroRect", "NSMakeRect(5.25, -6, 40.5, 1000)", "NSMakeRect(10, 10, -5, 5)"],
    "struct CGAffineTransform": ["CGAffineTransformIdentity", "CGAffineTransformMakeScale(2, 0.5)", "CGAffineTransformMakeRotation(0.5)"],
    "struct CATransform3D": ["CATransform3DIdentity", "CATransform3DMakeRotation(0.5, 0, 1, 0)"], "struct NSEdgeInsets": ["NSEdgeInsetsMake(1, 2, 3, 4)", "NSEdgeInsetsMake(0, 0, 0, 0)"],
    "SEL": ["@selector(description)", "@selector(compare:)", "NULL"], "Class": ["[NSString class]", "[NSObject class]", "Nil"],
    "id": ['@"Hello"', "[NSNumber numberWithInt:7]", "nil", '[NSArray arrayWithObject:@"a"]'],
    "NSString *": ['@"Hello"', '@""', '@"a"', '@"World"', "nil", '@"length"', '@"x/y.txt"', '[NSString stringWithUTF8String:"\\xc3\\xa4\\xf0\\x9f\\x91\\xa7"]'],
    "NSError **": ["ERROR"], "NSURL *": ['[NSURL URLWithString:@"http://example.com/a/b?c#d"]', '[NSURL fileURLWithPath:@"/private/tmp"]', "nil"],
    "NSColor *": ["[NSColor blueColor]", "[NSColor colorWithSRGBRed:0.1 green:0.2 blue:0.3 alpha:0.4]", "nil"], "NSFont *": ["[NSFont systemFontOfSize:20]", '[NSFont fontWithName:@"Courier" size:9]', "nil"],
    "NSImage *": ["picture()", "nil"], "NSView *": ["[[[NSView alloc] initWithFrame:NSMakeRect(1, 2, 30, 40)] autorelease]", "nil"], "NSCell *": ['[[[NSTextFieldCell alloc] initTextCell:@"cell"] autorelease]', "nil"],
    "NSWindow *": ["window()", "nil"], "NSScreen *": ["[NSScreen mainScreen]", "nil"], "NSTimeZone *": ['[NSTimeZone timeZoneWithName:@"Asia/Tokyo"]', "nil"],
    "NSCalendar *": ["gregorian()", "nil"], "NSDateComponents *": ["components()", "nil"], "NSAttributedString *": ["styled()", "nil"],
    "NSDictionary *": ['[NSDictionary dictionaryWithObject:@"v" forKey:@"k"]', "[NSDictionary dictionary]", "nil"], "NSArray *": ['[NSArray arrayWithObjects:@"a", @"b", nil]', "[NSArray array]", "nil"],
    "NSSet *": ['[NSSet setWithObjects:@"a", @"b", nil]', "[NSSet set]", "nil"], "NSData *": ['[NSData dataWithBytes:"abc" length:3]', "[NSData data]", "nil"], "NSDate *": [DATE % "1000", DATE % "7e8", "nil"],
    "NSNumber *": ["[NSNumber numberWithInt:5]", "[NSNumber numberWithDouble:-2.5]", "nil"], "NSLocale *": ['[NSLocale localeWithLocaleIdentifier:@"fr_FR"]', "nil"],
    "NSCharacterSet *": ["[NSCharacterSet decimalDigitCharacterSet]", "[NSCharacterSet whitespaceCharacterSet]"], "NSIndexSet *": ["[NSIndexSet indexSetWithIndex:1]", "[NSIndexSet indexSetWithIndexesInRange:NSMakeRange(0, 9)]"],
    "NSEvent *": ["nil"], "NSCoder *": ["nil"], "NSDecimalNumber *": ['[NSDecimalNumber decimalNumberWithString:@"2.5"]', "[NSDecimalNumber zero]"],
    "NSMenu *": ["menu()", "nil"], "NSMenuItem *": ["[NSMenuItem separatorItem]", "nil"], "NSBezierPath *": ["curve()"], "NSParagraphStyle *": ["[NSParagraphStyle defaultParagraphStyle]"],
    "NSLayoutConstraint *": ["constraint()"], "NSPredicate *": ["[NSPredicate predicateWithValue:YES]", "nil"], "NSOrderedSet *": ['[NSOrderedSet orderedSetWithObjects:@"a", @"z", nil]'],
    "CALayer *": ["layer()", "nil"], "CAAnimation *": ['[CABasicAnimation animationWithKeyPath:@"opacity"]'], "CAMediaTimingFunction *": ["[CAMediaTimingFunction functionWithName:kCAMediaTimingFunctionLinear]", "nil"],
    "struct CGColor *": ["[[NSColor colorWithSRGBRed:0.5 green:0.25 blue:1 alpha:1] CGColor]", "NULL"], "const struct CGPath *": ["shape()", "NULL"],
    "NSTextContainer *": ["[[[NSTextContainer alloc] initWithContainerSize:NSMakeSize(50, 500)] autorelease]"], "NSOperation *": ["[[[NSOperation alloc] init] autorelease]"],
    "NSUnit *": ["[NSUnitLength meters]", "[NSUnitMass grams]"], "NSURLRequest *": ['[NSURLRequest requestWithURL:[NSURL URLWithString:@"http://example.com/x"]]'],
    "const char *": ['"abc"', '""'], "const unsigned short *": ["(const unichar *)u\"xyz\""],
}

HELPERS = r'''
static NSCalendar *gregorian(void) { NSCalendar *c = [[[NSCalendar alloc] initWithCalendarIdentifier:NSCalendarIdentifierGregorian] autorelease]; [c setTimeZone:[NSTimeZone timeZoneWithName:@"America/New_York"]]; [c setLocale:[NSLocale localeWithLocaleIdentifier:@"en_US"]]; return c; }
static NSDateComponents *components(void) { NSDateComponents *c = [[[NSDateComponents alloc] init] autorelease]; [c setYear:2024]; [c setMonth:2]; [c setDay:30]; [c setHour:25]; [c setMinute:-5]; return c; }
static NSDateFormatter *dateFormatter(NSString *l) { NSDateFormatter *f = [[[NSDateFormatter alloc] init] autorelease]; [f setLocale:[NSLocale localeWithLocaleIdentifier:l]]; [f setTimeZone:[NSTimeZone timeZoneForSecondsFromGMT:3600]]; [f setDateStyle:NSDateFormatterMediumStyle]; [f setTimeStyle:NSDateFormatterShortStyle]; return f; }
static NSNumberFormatter *numberFormatter(NSString *l, int style) { NSNumberFormatter *f = [[[NSNumberFormatter alloc] init] autorelease]; [f setLocale:[NSLocale localeWithLocaleIdentifier:l]]; [f setNumberStyle:(NSNumberFormatterStyle)style]; return f; }
static NSPersonNameComponents *personName(void) { NSPersonNameComponents *n = [[[NSPersonNameComponents alloc] init] autorelease]; [n setGivenName:@"Ada"]; [n setFamilyName:@"Lovelace"]; [n setNamePrefix:@"Dr."]; return n; }
'''
APPKIT_HELPERS = r'''
static NSAttributedString *styled(void) { NSMutableAttributedString *s = [[[NSMutableAttributedString alloc] initWithString:@"Hello big World"] autorelease]; [s addAttribute:NSFontAttributeName value:[NSFont boldSystemFontOfSize:14] range:NSMakeRange(6, 3)]; [s addAttribute:NSUnderlineStyleAttributeName value:[NSNumber numberWithInt:1] range:NSMakeRange(0, 5)]; return s; }
static NSAffineTransform *transform(void) { NSAffineTransform *t = [NSAffineTransform transform]; [t translateXBy:10 yBy:20]; [t rotateByDegrees:30]; [t scaleXBy:2 yBy:3]; return t; }
static NSBezierPath *curve(void) { NSBezierPath *p = [NSBezierPath bezierPath]; [p moveToPoint:NSMakePoint(0, 0)]; [p lineToPoint:NSMakePoint(30, 0)]; [p curveToPoint:NSMakePoint(0, 30) controlPoint1:NSMakePoint(40, 10) controlPoint2:NSMakePoint(10, 40)]; [p closePath]; return p; }
static NSBitmapImageRep *bitmap(void) { NSBitmapImageRep *r = [[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:8 pixelsHigh:4 bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:32 bitsPerPixel:32] autorelease]; unsigned char *b = [r bitmapData]; for (int i = 0; i < 128; i++) b[i] = i % 4 == 3 ? 255 : (unsigned char)(i * 7); return r; }
static NSImage *picture(void) { NSImage *i = [[[NSImage alloc] initWithSize:NSMakeSize(8, 4)] autorelease]; [i addRepresentation:bitmap()]; return i; }
static NSMenu *menu(void) { NSMenu *m = [[[NSMenu alloc] initWithTitle:@"M"] autorelease]; [m addItemWithTitle:@"One" action:@selector(copy:) keyEquivalent:@"c"]; [m addItem:[NSMenuItem separatorItem]]; [m addItemWithTitle:@"Two" action:NULL keyEquivalent:@""]; return m; }
static NSWindow *window(void) { NSWindow *w = [[[NSWindow alloc] initWithContentRect:NSMakeRect(100, 100, 300, 200) styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskResizable backing:NSBackingStoreBuffered defer:YES] autorelease]; [w setReleasedWhenClosed:NO]; [w setTitle:@"W"]; return w; }
static NSLayoutConstraint *constraint(void) { static NSView *a, *b; if (!a) { a = [[NSView alloc] init]; b = [[NSView alloc] init]; [a addSubview:b]; } return [NSLayoutConstraint constraintWithItem:b attribute:NSLayoutAttributeLeft relatedBy:NSLayoutRelationEqual toItem:a attribute:NSLayoutAttributeLeft multiplier:1 constant:8]; }
static NSTableView *table(void) { NSTableView *t = [[[NSTableView alloc] initWithFrame:NSMakeRect(0, 0, 300, 200)] autorelease]; for (int i = 0; i < 2; i++) { NSTableColumn *c = [[[NSTableColumn alloc] initWithIdentifier:i ? @"b" : @"a"] autorelease]; [c setWidth:80 + 20 * i]; [t addTableColumn:c]; } return t; }
static NSTextView *textView(void) { NSTextView *t = [[[NSTextView alloc] initWithFrame:NSMakeRect(0, 0, 200, 100)] autorelease]; [t setString:@"Hello big World"]; return t; }
static NSPopUpButton *popup(void) { NSPopUpButton *p = [[[NSPopUpButton alloc] initWithFrame:NSMakeRect(0, 0, 120, 25) pullsDown:NO] autorelease]; [p addItemsWithTitles:[NSArray arrayWithObjects:@"One", @"Two", @"Three", nil]]; return p; }
static NSSegmentedControl *segments(void) { NSSegmentedControl *s = [[[NSSegmentedControl alloc] initWithFrame:NSMakeRect(0, 0, 200, 25)] autorelease]; [s setSegmentCount:3]; [s setLabel:@"A" forSegment:0]; [s setSelectedSegment:1]; return s; }
static NSComboBox *combo(void) { NSComboBox *c = [[[NSComboBox alloc] initWithFrame:NSMakeRect(0, 0, 120, 25)] autorelease]; [c addItemsWithObjectValues:[NSArray arrayWithObjects:@"One", @"Two", nil]]; return c; }
static NSStackView *stack(void) { return [NSStackView stackViewWithViews:[NSArray arrayWithObjects:[[[NSView alloc] init] autorelease], [[[NSView alloc] init] autorelease], nil]]; }
static NSScrollView *scroll(void) { NSScrollView *s = [[[NSScrollView alloc] initWithFrame:NSMakeRect(0, 0, 100, 100)] autorelease]; [s setDocumentView:[[[NSView alloc] initWithFrame:NSMakeRect(0, 0, 500, 700)] autorelease]]; [s setHasVerticalScroller:YES]; return s; }
static NSLayoutManager *layoutManager(void) { static NSTextStorage *s; s = [[NSTextStorage alloc] initWithAttributedString:styled()]; NSLayoutManager *m = [[[NSLayoutManager alloc] init] autorelease]; [s addLayoutManager:m]; [m addTextContainer:[[[NSTextContainer alloc] initWithContainerSize:NSMakeSize(60, 1000)] autorelease]]; return m; }
static CALayer *layer(void) { CALayer *l = [CALayer layer]; [l setFrame:CGRectMake(5, 6, 70, 80)]; CALayer *s = [CALayer layer]; [s setFrame:CGRectMake(10, 10, 20, 20)]; [s setName:@"sub"]; [l addSublayer:s]; return l; }
static CGPathRef shape(void) { static CGPathRef p; if (!p) p = CGPathCreateWithRect(CGRectMake(1, 2, 3, 4), NULL); return p; }
static CAShapeLayer *shapeLayer(void) { CAShapeLayer *l = [CAShapeLayer layer]; [l setPath:shape()]; return l; }
static CATextLayer *textLayer(void) { CATextLayer *l = [CATextLayer layer]; [l setString:@"Hello"]; [l setFrame:CGRectMake(0, 0, 100, 20)]; return l; }
'''
