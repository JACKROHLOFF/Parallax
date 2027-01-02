#!/usr/bin/env python3
"""Blocker, found in MiaoYan: setting the margin of a text view sized the view on the spot and announced that, so an application that answers the announcement by
setting a margin never came to an end. On macOS the margin that the view has changes nothing, and another one leaves the size to the next layout.
Independent of the editing repair: text-margin.py SOURCE_ROOT"""
import sys
p = f'{sys.argv[1]}/src/external/cocotron/AppKit/NSTextView.subproj/NSTextView.m'; s = open(p).read()
a = '''- (void) setTextContainerInset: (NSSize) size {
'''
if s.count(a) != 1: sys.exit('setTextContainerInset:')
s = s.replace(a, '''// The margin that the view already has changes nothing and announces nothing. Another one leaves the size of the view as it is; the height that the text now needs
// comes with the next pass of the run loop. Evidence: black-box observation on macOS 27.3.1 (tier 2).
- (void) setTextContainerInset: (NSSize) size {
    if (NSEqualSizes(size, NS_EXTRA(NSTextView, self)->_textContainerInset))
        return;
''')
b = '''    [NS_EXTRA(NSTextView, self)->_textContainer _resizeToTextView];
    [self sizeToFit];
    [self setNeedsDisplay: YES];
}'''
if s.count(b) != 1: sys.exit('sizing')
open(p, 'w').write(s.replace(b, '''    [NS_EXTRA(NSTextView, self)->_textContainer _resizeToTextView];
    [self setFrameSize: [self frame].size];
    [NSObject cancelPreviousPerformRequestsWithTarget: self selector: @selector(sizeToFit) object: nil];
    [self performSelector: @selector(sizeToFit) withObject: nil afterDelay: 0 inModes: [NSArray arrayWithObject: NSRunLoopCommonModes]];
    [self setNeedsDisplay: YES];
}'''))
