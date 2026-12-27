// workflow-print.m: "Save as PDF" without a panel: a long text is printed to a file of several pages, whose words can be found again.
//   clang -o t workflow-print.m -framework Cocoa -framework Quartz && ./t
#include "check.h"
#import <Cocoa/Cocoa.h>
@interface NSObject (Pdf) - (id) initWithURL: (NSURL *) url; - (NSString *) string; - (NSUInteger) pageCount; @end
int main(void) {
  @autoreleasepool {
    [NSApplication sharedApplication]; [NSApp finishLaunching]; NSURL *url = [NSURL fileURLWithPath: [scratch() stringByAppendingPathComponent: @"out.pdf"]];
    NSMutableString *words = [NSMutableString string]; for (int i = 1; i <= 150; i++) [words appendFormat: @"Line number %d of the letter\n", i];
    NSTextView *text = [[NSTextView alloc] initWithFrame: NSMakeRect(0, 0, 450, 100)]; [text setString: words]; [text setFont: [NSFont fontWithName: @"Helvetica" size: 12]]; [text sizeToFit];
    NSPrintInfo *info = [[[NSPrintInfo sharedPrintInfo] copy] autorelease]; [info setPaperSize: NSMakeSize(595, 842)]; [info setJobDisposition: NSPrintSaveJob]; [[info dictionary] setObject: url forKey: NSPrintJobSavingURL]; [info setVerticallyCentered: NO];
    NSPrintOperation *o = [NSPrintOperation printOperationWithView: text printInfo: info]; [o setShowsPrintPanel: NO]; [o setShowsProgressPanel: NO];
    expect([o runOperation], "the text is printed to a file", "runOperation answered NO");
    CGPDFDocumentRef pdf = CGPDFDocumentCreateWithURL((CFURLRef)url); size_t pages = pdf ? CGPDFDocumentGetNumberOfPages(pdf) : 0; expect(pages >= 3 && pages <= 5, "on as many pages as it needs", "got %zu, expected 3 to 5", pages);
    if (pages) { CGRect box = CGPDFPageGetBoxRect(CGPDFDocumentGetPage(pdf, 1), kCGPDFMediaBox); expect(fabs(box.size.width - 595) < 1 && fabs(box.size.height - 842) < 1, "of A4", "got %gx%g", box.size.width, box.size.height); }
    [[NSBundle bundleWithPath: @"/System/Library/Frameworks/Quartz.framework"] load]; id read = [[NSClassFromString(@"PDFDocument") alloc] initWithURL: url]; NSString *found = [read string];
    expect([found rangeOfString: @"Line number 1 of the letter"].length && [found rangeOfString: @"Line number 150 of the letter"].length, "whose first and last line can be found", "%lu characters", (unsigned long)[found length]);
    [[NSFileManager defaultManager] removeItemAtPath: scratch() error: NULL];
  }
  return finish();
}
