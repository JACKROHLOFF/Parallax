/* For native runs only: Darling's own NLTokenizer needs ICU through CoreFoundation. This one knows whole texts and words between blanks. */
#import <NaturalLanguage/NLTokenizer.h>

@implementation NLTokenizer
- (instancetype)initWithUnit:(NLTokenUnit)unit { if ((self = [super init])) _unit = unit; return self; }
- (void)dealloc { [_string release]; [super dealloc]; }
- (NLTokenUnit)unit { return _unit; }
- (NSString *)string { return _string; }
- (void)setString:(NSString *)string { [_string autorelease]; _string = [string retain]; }
- (void)setLanguage:(NLLanguage)language {}
- (NSRange)tokenRangeAtIndex:(NSUInteger)index
{
	for (NSValue *v in [self tokensForRange:NSMakeRange(0, [_string length])]) if (NSLocationInRange(index, [v rangeValue])) return [v rangeValue];
	return NSMakeRange(NSNotFound, 0);
}
- (void)enumerateTokensInRange:(NSRange)range usingBlock:(void (^)(NSRange, NLTokenizerAttributes, BOOL *))block {}
- (NSRange)tokenRangeForRange:(NSRange)range { return range; }
- (NSArray *)tokensForRange:(NSRange)range
{
	NSMutableArray *all = [NSMutableArray array];
	NSUInteger length = [_string length], from = 0;
	if (length == 0) return all;
	if (_unit != NLTokenUnitWord) return [NSArray arrayWithObject:[NSValue valueWithRange:NSMakeRange(0, length)]];
	for (NSUInteger i = 0; i <= length; i++)
		if (i == length || [_string characterAtIndex:i] == ' ') { if (i > from) [all addObject:[NSValue valueWithRange:NSMakeRange(from, i - from)]]; from = i + 1; }
	return all;
}
@end
