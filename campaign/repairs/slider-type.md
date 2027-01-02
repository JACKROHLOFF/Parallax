WHY: The crash occurs because NSSlider lacks the `sliderType` property (and `sliderWithTarget:action:` convenience constructor) that Apple's documentation specifies. The cell already has `sliderType` but the control doesn't forward to it. `trackFillColor` is also documented as forwarding to the cell, so it must be added to both NSSlider and NSSliderCell with proper encoding/decoding.

### FILE: src/external/cocotron/AppKit/include/AppKit/NSSlider.h
<<<<<<< SEARCH
@property(nonatomic) CGFloat knobThickness;
@property(nonatomic) NSTintProminence tintProminence API_AVAILABLE(macos(26.0));



- (NSInteger) isVertical;
=======
@property(nonatomic) CGFloat knobThickness;
@property(nonatomic) NSSliderType sliderType API_AVAILABLE(macos(10.12.2));
@property(nonatomic, copy) NSColor *trackFillColor API_AVAILABLE(macos(10.12.2));
@property(nonatomic) NSTintProminence tintProminence API_AVAILABLE(macos(26.0));



- (NSInteger) isVertical;
>>>>>>> REPLACE
### FILE: src/external/cocotron/AppKit/include/AppKit/NSSlider.h
<<<<<<< SEARCH
+ (instancetype) sliderWithValue: (double) value minValue: (double) minValue maxValue: (double) maxValue target: (nullable id) target action: (nullable SEL) action API_AVAILABLE(macos(10.12));

@property(nonatomic) double minValue;
=======
+ (instancetype) sliderWithValue: (double) value minValue: (double) minValue maxValue: (double) maxValue target: (nullable id) target action: (nullable SEL) action API_AVAILABLE(macos(10.12));
+ (instancetype) sliderWithTarget: (nullable id) target action: (nullable SEL) action API_AVAILABLE(macos(10.12));

@property(nonatomic) double minValue;
>>>>>>> REPLACE
### FILE: src/external/cocotron/AppKit/NSSlider.m
<<<<<<< SEARCH
- (void) setKnobThickness: (CGFloat) thickness {
    [[self selectedCell] setKnobThickness: thickness];
    [self setNeedsDisplay: YES];
}

- (NSInteger) isVertical {
=======
- (void) setKnobThickness: (CGFloat) thickness {
    [[self selectedCell] setKnobThickness: thickness];
    [self setNeedsDisplay: YES];
}

- (NSSliderType) sliderType {
    return [[self selectedCell] sliderType];
}

- (void) setSliderType: (NSSliderType) type {
    [[self selectedCell] setSliderType: type];
    [self invalidateIntrinsicContentSize];
    [self setNeedsDisplay: YES];
}

- (NSColor *) trackFillColor {
    return [[self selectedCell] trackFillColor];
}

- (void) setTrackFillColor: (NSColor *) color {
    [[self selectedCell] setTrackFillColor: color];
    [self setNeedsDisplay: YES];
}

- (NSInteger) isVertical {
>>>>>>> REPLACE
### FILE: src/external/cocotron/AppKit/NSSlider.m
<<<<<<< SEARCH
+ (instancetype) sliderWithValue: (double) value minValue: (double) minValue maxValue: (double) maxValue target: (id) target action: (SEL) action {
    NSSlider *slider = [[[self alloc] initWithFrame: NSMakeRect(0, 0, 96, 15)] autorelease];
    [slider setMinValue: minValue];
    [slider setMaxValue: maxValue];
    [slider setDoubleValue: value];
    [slider setTarget: target];
    [slider setAction: action];
    [slider setContinuous: YES];
    return slider;
}
=======
+ (instancetype) sliderWithValue: (double) value minValue: (double) minValue maxValue: (double) maxValue target: (id) target action: (SEL) action {
    NSSlider *slider = [[[self alloc] initWithFrame: NSMakeRect(0, 0, 96, 15)] autorelease];
    [slider setMinValue: minValue];
    [slider setMaxValue: maxValue];
    [slider setDoubleValue: value];
    [slider setTarget: target];
    [slider setAction: action];
    [slider setContinuous: YES];
    return slider;
}

+ (instancetype) sliderWithTarget: (id) target action: (SEL) action {
    NSSlider *slider = [[[self alloc] initWithFrame: NSMakeRect(0, 0, 96, 15)] autorelease];
    [slider setTarget: target];
    [slider setAction: action];
    [slider setContinuous: YES];
    return slider;
}
>>>>>>> REPLACE
### FILE: src/external/cocotron/AppKit/include/AppKit/NSSliderCell.h
<<<<<<< SEARCH
    BOOL _allowsTickMarkValuesOnly;
    NS_LEGACY_IVAR_PAD(_NSSliderCellReserved, 8)
}

- (NSSliderType) sliderType;
=======
    BOOL _allowsTickMarkValuesOnly;
    NSColor *_trackFillColor;
    NS_LEGACY_IVAR_PAD(_NSSliderCellReserved, 8)
}

- (NSSliderType) sliderType;
- (NSColor *) trackFillColor;
- (void) setTrackFillColor: (NSColor *) color;
>>>>>>> REPLACE
### FILE: src/external/cocotron/AppKit/NSSliderCell.m
<<<<<<< SEARCH
static void initSliderCellState(NSSliderCell *self) {
    NS_EXTRA(NSCell, self)->_isContinuous = YES; // NSCell defaults to NO, NSSliderCell defaults to YES
    self->_type = NSLinearSlider;
    self->_minValue = 0;
    self->_maxValue = 1.0;
    self->_altIncrementValue = 0;
    self->_isVertical = -1;
    self->_lastRect = NSZeroRect;
    self->_numberOfTickMarks = 0;
    self->_tickMarkPosition = NSTickMarkBelow;
    self->_allowsTickMarkValuesOnly = NO;
}
=======
static void initSliderCellState(NSSliderCell *self) {
    NS_EXTRA(NSCell, self)->_isContinuous = YES; // NSCell defaults to NO, NSSliderCell defaults to YES
    self->_type = NSLinearSlider;
    self->_minValue = 0;
    self->_maxValue = 1.0;
    self->_altIncrementValue = 0;
    self->_isVertical = -1;
    self->_lastRect = NSZeroRect;
    self->_numberOfTickMarks = 0;
    self->_tickMarkPosition = NSTickMarkBelow;
    self->_allowsTickMarkValuesOnly = NO;
    self->_trackFillColor = nil;
}
>>>>>>> REPLACE
### FILE: src/external/cocotron/AppKit/NSSliderCell.m
<<<<<<< SEARCH
- (void) encodeWithCoder: (NSCoder *) coder {
    NSUnimplementedMethod();
}
=======
- (void) encodeWithCoder: (NSCoder *) coder {
    if ([coder allowsKeyedCoding]) {
        NSKeyedArchiver *keyed = (NSKeyedArchiver *) coder;
        [keyed encodeInt: _type forKey: @"NSSliderType"];
        [keyed encodeDouble: _minValue forKey: @"NSMinValue"];
        [keyed encodeDouble: _maxValue forKey: @"NSMaxValue"];
        [keyed encodeDouble: _altIncrementValue forKey: @"NSAltIncrementValue"];
        [keyed encodeInt: _numberOfTickMarks forKey: @"NSNumberOfTickMarks"];
        [keyed encodeInt: _tickMarkPosition forKey: @"NSTickMarkPosition"];
        [keyed encodeBool: _allowsTickMarkValuesOnly forKey: @"NSAllowsTickMarkValuesOnly"];
        [keyed encodeObject: _trackFillColor forKey: @"NSTrackFillColor"];
    } else {
        NSUnimplementedMethod();
    }
}
>>>>>>> REPLACE
### FILE: src/external/cocotron/AppKit/NSSliderCell.m
<<<<<<< SEARCH
    if ([coder allowsKeyedCoding]) {
        NSKeyedUnarchiver *keyed = (NSKeyedUnarchiver *) coder;

        _type = [keyed decodeIntForKey: @"NSSliderType"];
        _minValue = [keyed decodeDoubleForKey: @"NSMinValue"];
        _maxValue = [keyed decodeDoubleForKey: @"NSMaxValue"];
        if ([keyed containsValueForKey: @"NSValue"]) {
            // This cell prefers NSValue to NSContents
            [NS_EXTRA(NSCell, self)->_objectValue release];
            NS_EXTRA(NSCell, self)->_objectValue = [[keyed decodeObjectForKey: @"NSValue"] retain];
        }
        _numberOfTickMarks = [keyed decodeIntForKey: @"NSNumberOfTickMarks"];
        _tickMarkPosition = [keyed decodeIntForKey: @"NSTickMarkPosition"];
        _allowsTickMarkValuesOnly =
                [keyed decodeBoolForKey: @"NSAllowsTickMarkValuesOnly"];
    } else {
=======
    if ([coder allowsKeyedCoding]) {
        NSKeyedUnarchiver *keyed = (NSKeyedUnarchiver *) coder;

        _type = [keyed decodeIntForKey: @"NSSliderType"];
        _minValue = [keyed decodeDoubleForKey: @"NSMinValue"];
        _maxValue = [keyed decodeDoubleForKey: @"NSMaxValue"];
        _altIncrementValue = [keyed decodeDoubleForKey: @"NSAltIncrementValue"];
        if ([keyed containsValueForKey: @"NSValue"]) {
            // This cell prefers NSValue to NSContents
            [NS_EXTRA(NSCell, self)->_objectValue release];
            NS_EXTRA(NSCell, self)->_objectValue = [[keyed decodeObjectForKey: @"NSValue"] retain];
        }
        _numberOfTickMarks = [keyed decodeIntForKey: @"NSNumberOfTickMarks"];
        _tickMarkPosition = [keyed decodeIntForKey: @"NSTickMarkPosition"];
        _allowsTickMarkValuesOnly =
                [keyed decodeBoolForKey: @"NSAllowsTickMarkValuesOnly"];
        _trackFillColor = [[keyed decodeObjectForKey: @"NSTrackFillColor"] retain];
    } else {
>>>>>>> REPLACE
### FILE: src/external/cocotron/AppKit/NSSliderCell.m
<<<<<<< SEARCH
- (void) setKnobThickness: (CGFloat) thickness {
    // deprecated, do nothing
}

// _isVertical is -1 until the orientation is known, then 0 or 1: taken from the frame the cell
// draws in, or with kVerticalSet added when it was set explicitly, which the frame does not change.
=======
- (void) setKnobThickness: (CGFloat) thickness {
    // deprecated, do nothing
}

- (NSColor *) trackFillColor {
    return _trackFillColor;
}

- (void) setTrackFillColor: (NSColor *) color {
    if (_trackFillColor != color) {
        [_trackFillColor release];
        _trackFillColor = [color retain];
    }
}

// _isVertical is -1 until the orientation is known, then 0 or 1: taken from the frame the cell
// draws in, or with kVerticalSet added when it was set explicitly, which the frame does not change.
>>>>>>> REPLACE
