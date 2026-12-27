// clang -fno-objc-arc -framework AppKit -framework QuartzCore -framework CoreData archives-of-values.m -o /tmp/a && /tmp/a > archives-of-values.macos
// What a keyed archive of each of these objects holds: the class names, the keys and the values. Darling's classes lack NSCoding here; an archive that an app wrote on a Mac has to be readable, and the
// other way round. Of raw data (colour profiles) only the length is written. Then, per class: does it come back through secure decoding, and is it equal?
#import <AppKit/AppKit.h>
#import <CoreData/CoreData.h>
#import <QuartzCore/QuartzCore.h>

// A reference is a dictionary with one entry in what older systems read from an XML archive; macOS 27 reads an object from it whose description says the number ("{value = 1}").
static BOOL isReference(id v) { return ([v isKindOfClass: [NSDictionary class]] && [v count] == 1 && v[@"CF$UID"]) || [[v description] hasPrefix: @"<CFKeyedArchiverUID "]; }
static NSUInteger number(id v) {
	if ([v isKindOfClass: [NSDictionary class]]) return [v[@"CF$UID"] unsignedIntegerValue];
	NSString *s = [v description]; return [[s substringFromIndex: NSMaxRange([s rangeOfString: @"{value = "])] integerValue];
}

static void show(id v, NSArray *all, int deep, NSMutableSet *open) {
	NSString *in = [@"" stringByPaddingToLength: deep * 2 withString: @" " startingAtIndex: 0];
	if (isReference(v)) {
		NSUInteger n = number(v); id o = all[n];
		if ([open containsObject: @(n)]) { printf("(again #%lu)\n", (unsigned long) n); return; }
		[open addObject: @(n)]; show(o, all, deep, open); [open removeObject: @(n)];
	} else if ([v isKindOfClass: [NSDictionary class]]) {
		id c = v[@"$class"]; NSString *name = @"";
		if (c) name = [all[number(c)][@"$classes"] componentsJoinedByString: @" < "];
		printf("%s\n", name.UTF8String);
		for (NSString *k in [[v allKeys] sortedArrayUsingSelector: @selector(compare:)]) {
			if ([k isEqual: @"$class"]) continue;
			printf("%s  %s = ", in.UTF8String, k.UTF8String); show(v[k], all, deep + 1, open);
		}
	} else if ([v isKindOfClass: [NSArray class]]) {
		printf("%lu:\n", (unsigned long) [v count]);
		for (id e in v) { printf("%s  - ", in.UTF8String); show(e, all, deep + 1, open); }
	} else if ([v isKindOfClass: [NSData class]]) printf("data, %lu bytes\n", (unsigned long) [v length]);
	else printf("%s %s\n", [v isKindOfClass: [NSString class]] ? "string" : CFGetTypeID(v) == CFBooleanGetTypeID() ? "bool" : [v isKindOfClass: [NSNumber class]] ? [v objCType] : "", [[v description] UTF8String]);
}

static void ask(const char *what, id (^make)(void)) {
	@autoreleasepool {
		printf("\n== %s\n", what);
		@try {
			id v = make(); if (!v) { printf("nil\n"); return; }
			NSError *e = nil; NSKeyedArchiver *a = [[[NSKeyedArchiver alloc] initRequiringSecureCoding: NO] autorelease];
			a.outputFormat = NSPropertyListXMLFormat_v1_0; [a encodeObject: v forKey: @"root"]; [a finishEncoding]; NSData *d = a.encodedData;
			NSDictionary *p = [NSPropertyListSerialization propertyListWithData: d options: 0 format: NULL error: NULL];
			show(p[@"$top"][@"root"], p[@"$objects"], 0, [NSMutableSet set]);
			id back = [NSKeyedUnarchiver unarchivedObjectOfClass: [v class] fromData: d error: &e];
			printf("back through secure decoding: %s%s\n", back ? "yes" : "no", back ? [back isEqual: v] ? ", equal" : ", not equal" : "");
		} @catch (NSException *x) { printf("exception %s\n", x.name.UTF8String); }
	}
}

int main(void) {
	@autoreleasepool {
		[NSApplication sharedApplication];
		ask("NSColorSpace sRGB", ^id { return NSColorSpace.sRGBColorSpace; });
		ask("NSColorSpace displayP3", ^id { return NSColorSpace.displayP3ColorSpace; });
		ask("NSColorSpace deviceRGB", ^id { return NSColorSpace.deviceRGBColorSpace; });
		ask("NSColorSpace genericRGB", ^id { return NSColorSpace.genericRGBColorSpace; });
		ask("NSColorSpace genericGray", ^id { return NSColorSpace.genericGrayColorSpace; });
		ask("NSColorSpace genericGamma22Gray", ^id { return NSColorSpace.genericGamma22GrayColorSpace; });
		ask("NSColorSpace deviceGray", ^id { return NSColorSpace.deviceGrayColorSpace; });
		ask("NSColorSpace genericCMYK", ^id { return NSColorSpace.genericCMYKColorSpace; });
		ask("NSColorSpace deviceCMYK", ^id { return NSColorSpace.deviceCMYKColorSpace; });
		ask("NSColorSpace adobeRGB1998", ^id { return NSColorSpace.adobeRGB1998ColorSpace; });
		ask("NSColorSpace extendedSRGB", ^id { return NSColorSpace.extendedSRGBColorSpace; });
		ask("NSColorSpace of linear sRGB", ^id { CGColorSpaceRef c = CGColorSpaceCreateWithName(kCGColorSpaceLinearSRGB); return [[[NSColorSpace alloc] initWithCGColorSpace: c] autorelease]; });
		ask("NSColorSpace from a profile", ^id { return [[[NSColorSpace alloc] initWithICCProfileData: NSColorSpace.sRGBColorSpace.ICCProfileData] autorelease]; });
		ask("NSGradient", ^id { return [[[NSGradient alloc] initWithColorsAndLocations: NSColor.redColor, 0.0, NSColor.greenColor, 0.25, NSColor.blueColor, 1.0, nil] autorelease]; });
		ask("NSFontDescriptor", ^id { return [[NSFontDescriptor fontDescriptorWithName: @"Helvetica" size: 13] fontDescriptorWithSymbolicTraits: NSFontDescriptorTraitBold]; });
		ask("NSCursor arrow", ^id { return NSCursor.arrowCursor; });
		ask("NSColorList", ^id { NSColorList *l = [[[NSColorList alloc] initWithName: @"ours"] autorelease]; [l setColor: NSColor.redColor forKey: @"a"]; [l setColor: NSColor.blueColor forKey: @"b"]; return l; });
		ask("NSTrackingArea", ^id { return [[[NSTrackingArea alloc] initWithRect: NSMakeRect(1, 2, 3, 4) options: NSTrackingMouseMoved | NSTrackingActiveAlways owner: nil userInfo: @{@"a": @"b"}] autorelease]; });
		ask("NSAnimation", ^id { return [[[NSAnimation alloc] initWithDuration: 2 animationCurve: NSAnimationEaseIn] autorelease]; });
		ask("NSPrintInfo", ^id { return [[[NSPrintInfo alloc] init] autorelease]; });
		ask("NSRulerMarker", ^id { NSRulerView *r = [[[NSRulerView alloc] initWithScrollView: nil orientation: NSHorizontalRuler] autorelease]; NSImage *i = [[[NSImage alloc] initWithSize: NSMakeSize(4, 4)] autorelease]; return [[[NSRulerMarker alloc] initWithRulerView: r markerLocation: 5 image: i imageOrigin: NSMakePoint(1, 2)] autorelease]; });
		ask("CABasicAnimation", ^id { CABasicAnimation *a = [CABasicAnimation animationWithKeyPath: @"opacity"]; a.fromValue = @0; a.toValue = @1; a.duration = 2; a.beginTime = 3; a.repeatCount = 4; a.autoreverses = YES; a.fillMode = kCAFillModeForwards; a.removedOnCompletion = NO; a.additive = YES; a.timingFunction = [CAMediaTimingFunction functionWithName: kCAMediaTimingFunctionEaseIn]; [a setValue: @"mine" forKey: @"own"]; return a; });
		ask("CABasicAnimation untouched", ^id { return [CABasicAnimation animation]; });
		ask("CABasicAnimation with structures", ^id { CABasicAnimation *a = [CABasicAnimation animationWithKeyPath: @"bounds"]; a.fromValue = [NSValue valueWithRect: NSMakeRect(1, 2, 3, 4)]; a.toValue = (id) NSColor.redColor.CGColor; a.byValue = [NSValue valueWithCATransform3D: CATransform3DMakeScale(2, 3, 4)]; return a; });
		ask("CAKeyframeAnimation", ^id { CAKeyframeAnimation *a = [CAKeyframeAnimation animationWithKeyPath: @"position"]; a.values = @[ @1, @2 ]; a.keyTimes = @[ @0, @1 ]; a.calculationMode = kCAAnimationCubic; a.rotationMode = kCAAnimationRotateAuto; CGMutablePathRef p = CGPathCreateMutable(); CGPathMoveToPoint(p, NULL, 1, 2); CGPathAddLineToPoint(p, NULL, 3, 4); a.path = p; return a; });
		ask("CASpringAnimation", ^id { CASpringAnimation *a = [CASpringAnimation animationWithKeyPath: @"x"]; a.mass = 2; a.stiffness = 50; a.damping = 5; a.initialVelocity = 1; return a; });
		ask("CAAnimationGroup", ^id { CAAnimationGroup *g = [CAAnimationGroup animation]; g.animations = @[ [CABasicAnimation animationWithKeyPath: @"a"] ]; return g; });
		ask("CATransition", ^id { CATransition *t = [CATransition animation]; t.type = kCATransitionPush; t.subtype = kCATransitionFromLeft; t.startProgress = 0.25; t.endProgress = 0.5; return t; });
		ask("CAMediaTimingFunction by numbers", ^id { return [CAMediaTimingFunction functionWithControlPoints: 0.1 : 0.2 : 0.3 : 0.4]; });
		ask("CAValueFunction", ^id { return [CAValueFunction functionWithName: kCAValueFunctionRotateZ]; });
		ask("CAEmitterCell", ^id { CAEmitterCell *c = [CAEmitterCell emitterCell]; c.birthRate = 3; c.lifetime = 4; c.name = @"n"; return c; });
		ask("CALayer", ^id { CALayer *l = [CALayer layer]; l.bounds = CGRectMake(0, 0, 5, 6); l.cornerRadius = 3; l.backgroundColor = NSColor.redColor.CGColor; return l; });
		ask("NSTextBlock", ^id { NSTextBlock *b = [[[NSTextBlock alloc] init] autorelease]; [b setWidth: 3 type: NSTextBlockAbsoluteValueType forLayer: NSTextBlockPadding edge: NSRectEdgeMinX]; [b setBorderColor: NSColor.redColor]; b.backgroundColor = NSColor.blueColor; return b; });
		ask("NSTextTable", ^id { NSTextTable *t = [[[NSTextTable alloc] init] autorelease]; t.numberOfColumns = 3; t.collapsesBorders = YES; return t; });
		ask("NSTextTableBlock", ^id { NSTextTable *t = [[[NSTextTable alloc] init] autorelease]; t.numberOfColumns = 3; return [[[NSTextTableBlock alloc] initWithTable: t startingRow: 1 rowSpan: 2 startingColumn: 1 columnSpan: 2] autorelease]; });
		ask("NSTextList", ^id { NSTextList *l = [[[NSTextList alloc] initWithMarkerFormat: @"{decimal}." options: 1] autorelease]; l.startingItemNumber = 4; return l; });
		ask("NSTextContainer", ^id { NSTextContainer *c = [[[NSTextContainer alloc] initWithSize: NSMakeSize(100, 200)] autorelease]; c.lineFragmentPadding = 7; c.widthTracksTextView = YES; return c; });
		ask("NSLayoutManager", ^id { return [[[NSLayoutManager alloc] init] autorelease]; });
		ask("NSAppleEventDescriptor", ^id { return [NSAppleEventDescriptor descriptorWithString: @"abc"]; });
		ask("NSExtensionItem", ^id { NSExtensionItem *i = [[[NSExtensionItem alloc] init] autorelease]; i.attributedTitle = [[[NSAttributedString alloc] initWithString: @"t"] autorelease]; return i; });
		ask("NSFileWrapper", ^id { NSFileWrapper *w = [[[NSFileWrapper alloc] initRegularFileWithContents: [@"abc" dataUsingEncoding: 4]] autorelease]; w.preferredFilename = @"a.txt"; return w; });
		ask("NSLayoutAnchor", ^id { return [[[[NSView alloc] init] autorelease] leadingAnchor]; });
		ask("NSSliderAccessoryBehavior", ^id { return [NSSliderAccessoryBehavior automaticBehavior]; });
		ask("NSMenu", ^id { NSMenu *m = [[[NSMenu alloc] initWithTitle: @"M"] autorelease]; [m addItemWithTitle: @"One" action: @selector(copy:) keyEquivalent: @"c"]; return m; });
		ask("NSTableColumn", ^id { NSTableColumn *c = [[[NSTableColumn alloc] initWithIdentifier: @"id"] autorelease]; c.width = 50; c.title = @"T"; return c; });
	}
}
