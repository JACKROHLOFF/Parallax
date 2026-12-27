// What Core Graphics makes of PDF files that are not quite right: the same small file, damaged in
// one way after another. No window.
#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>

static NSString *objects[6];
static NSString *form(BOOL table, int shift, NSString *end, NSString *line) {
    NSMutableString *file = [NSMutableString stringWithFormat: @"%%PDF-1.4%@", line];
    int places[6];
    for (int i = 0; i < 6; i++) {
        places[i] = (int) [file length] + shift;
        [file appendFormat: @"%d 0 obj%@%@%@endobj%@", i + 1, line, objects[i], line, line];
    }
    int start = (int) [file length] + shift;
    if (table) {
        [file appendFormat: @"xref%@0 7%@0000000000 65535 f \n", line, line];
        for (int i = 0; i < 6; i++)
            [file appendFormat: @"%010d 00000 n \n", places[i]];
        [file appendFormat: @"trailer%@<< /Size 7 /Root 1 0 R /Info 6 0 R >>%@startxref%@%d%@", line, line, line, start, line];
    }
    [file appendString: end];
    return file;
}

static void show(const char *name, NSData *data) {
    CGDataProviderRef provider = CGDataProviderCreateWithCFData((CFDataRef) data);
    CGPDFDocumentRef d = CGPDFDocumentCreateWithProvider(provider);
    printf("%-34s ", name);
    if (d == NULL) {
        printf("not opened\n");
        return;
    }
    int major = -1, minor = -1, drawn = 0;
    CGPDFDocumentGetVersion(d, &major, &minor);
    size_t pages = CGPDFDocumentGetNumberOfPages(d);
    for (size_t i = 1; i <= pages && i < 9; i++) {
        CGPDFPageRef page = CGPDFDocumentGetPage(d, i);
        unsigned char pixels[100 * 100 * 4];
        memset(pixels, 255, sizeof(pixels));
        if (page == NULL)
            continue;
        CGColorSpaceRef space = CGColorSpaceCreateDeviceRGB();
        CGContextRef context = CGBitmapContextCreate(pixels, 100, 100, 8, 400, space, kCGImageAlphaPremultipliedLast);
        CGContextDrawPDFPage(context, page);
        unsigned char *middle = pixels + 75 * 400 + 25 * 4;
        drawn += middle[0] > 200 && middle[1] < 80;
        CGContextRelease(context);
        CGColorSpaceRelease(space);
    }
    CGPDFStringRef title = NULL;
    CGPDFDictionaryRef info = CGPDFDocumentGetInfo(d);
    if (info) CGPDFDictionaryGetString(info, "Title", &title);
    printf("version %d.%d pages %zu drawn %d catalog %d title %s\n", major, minor, pages, drawn, CGPDFDocumentGetCatalog(d) != NULL,
           title ? [[(NSString *) CGPDFStringCopyTextString(title) autorelease] UTF8String] : "none");
}

static NSData *bytes(NSString *text) { return [text dataUsingEncoding: NSISOLatin1StringEncoding]; }
static void reset(void) {
    objects[0] = @"<< /Type /Catalog /Pages 2 0 R >>";
    objects[1] = @"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 /MediaBox [0 0 100 100] /Resources << >> >>";
    objects[2] = @"<< /Type /Page /Parent 2 0 R /Contents 5 0 R >>";
    objects[3] = @"<< /Type /Page /Parent 2 0 R /Contents 5 0 R >>";
    objects[4] = @"<< /Length 25 >>\nstream\n1 0 0 rg 10 10 30 30 re f\nendstream";
    objects[5] = @"<< /Title (Whole) >>";
}
#define WITH(name, index, text) do { reset(); objects[index] = text; show(name, bytes(form(YES, 0, @"%%EOF\n", @"\n"))); reset(); } while (0)

int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    @autoreleasepool {
        reset();
        NSString *eof = @"%%EOF\n", *lf = @"\n";
        NSString *whole = form(YES, 0, eof, lf);
        show("whole", bytes(whole));
        show("lines end with CR", bytes(form(YES, 0, eof, @"\r")));
        show("lines end with CR LF", bytes(form(YES, 0, eof, @"\r\n")));
        show("no table, no trailer", bytes(form(NO, 0, eof, lf)));
        show("no table, no trailer, no end", bytes(form(NO, 0, @"", lf)));
        show("only a trailer", bytes([form(NO, 0, @"trailer\n<< /Root 1 0 R /Info 6 0 R >>\n", lf) stringByAppendingString: eof]));
        show("no end mark", bytes(form(YES, 0, @"", lf)));
        show("no last line end", bytes(form(YES, 0, @"%%EOF", lf)));
        for (int n = 1; n <= 2000; n = n * 4 + (n == 1) * 3) {
            NSString *junk = [@"" stringByPaddingToLength: n withString: @"junk\n" startingAtIndex: 0];
            show([[NSString stringWithFormat: @"%d bytes behind the end", n] UTF8String], bytes([whole stringByAppendingString: junk]));
            show([[NSString stringWithFormat: @"%d bytes before, places as before", n] UTF8String], bytes([junk stringByAppendingString: whole]));
            show([[NSString stringWithFormat: @"%d bytes before, places counted", n] UTF8String], bytes([junk stringByAppendingString: form(YES, n, eof, lf)]));
        }
        NSMutableData *zeros = [NSMutableData dataWithData: bytes(whole)];
        [zeros increaseLengthBy: 300];
        show("zeros behind the end", zeros);
        for (int s = -3; s <= 40; s += s < 3 ? 1 : 37)
            show([[NSString stringWithFormat: @"places off by %d", s] UTF8String], bytes(form(YES, s, eof, lf)));
        show("start of the table is 0", bytes([whole stringByReplacingOccurrencesOfString: [whole substringFromIndex: [whole rangeOfString: @"startxref"].location] withString: @"startxref\n0\n%%EOF\n"]));
        show("start of the table too far", bytes([whole stringByReplacingOccurrencesOfString: [whole substringFromIndex: [whole rangeOfString: @"startxref"].location] withString: @"startxref\n999999\n%%EOF\n"]));
        for (int cut = 1; cut < 10; cut++)
            show([[NSString stringWithFormat: @"first %d tenths", cut] UTF8String], bytes([whole substringToIndex: [whole length] * cut / 10]));
        show("no head", bytes([whole substringFromIndex: 9]));
        show("head of a later version", bytes([whole stringByReplacingOccurrencesOfString: @"PDF-1.4" withString: @"PDF-3.7"]));
        show("head without a number", bytes([whole stringByReplacingOccurrencesOfString: @"PDF-1.4" withString: @"PDF-abc"]));
        show("PS head", bytes([@"%!PS-Adobe-3.0 PDF-1.4\n" stringByAppendingString: whole]));
        show("table entries without spaces", bytes([whole stringByReplacingOccurrencesOfString: @" n \n" withString: @" n\n"]));
        show("table counts one too few", bytes([whole stringByReplacingOccurrencesOfString: @"xref\n0 7" withString: @"xref\n0 6"]));
        show("table counts one too many", bytes([whole stringByReplacingOccurrencesOfString: @"xref\n0 7" withString: @"xref\n0 8"]));
        show("table begins at 1", bytes([whole stringByReplacingOccurrencesOfString: @"xref\n0 7" withString: @"xref\n1 7"]));
        show("no endobj", bytes([whole stringByReplacingOccurrencesOfString: @"endobj" withString: @"      "]));
        show("an object twice", bytes([form(NO, 0, @"6 0 obj << /Title (Second) >> endobj\ntrailer << /Root 1 0 R /Info 6 0 R >>\n", lf) stringByAppendingString: eof]));
        WITH("stream length too small", 4, @"<< /Length 5 >>\nstream\n1 0 0 rg 10 10 30 30 re f\nendstream");
        WITH("stream length too great", 4, @"<< /Length 50 >>\nstream\n1 0 0 rg 10 10 30 30 re f\nendstream");
        WITH("stream length far too great", 4, @"<< /Length 5000000 >>\nstream\n1 0 0 rg 10 10 30 30 re f\nendstream");
        WITH("stream without length", 4, @"<< >>\nstream\n1 0 0 rg 10 10 30 30 re f\nendstream");
        WITH("stream length negative", 4, @"<< /Length -5 >>\nstream\n1 0 0 rg 10 10 30 30 re f\nendstream");
        WITH("stream length missing object", 4, @"<< /Length 99 0 R >>\nstream\n1 0 0 rg 10 10 30 30 re f\nendstream");
        WITH("stream without endstream", 4, @"<< /Length 25 >>\nstream\n1 0 0 rg 10 10 30 30 re f\n");
        WITH("stream with CR only", 4, @"<< /Length 25 >>\nstream\r1 0 0 rg 10 10 30 30 re f\nendstream");
        WITH("pages count too small", 1, @"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 1 /MediaBox [0 0 100 100] >>");
        WITH("pages count too great", 1, @"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 5 /MediaBox [0 0 100 100] >>");
        WITH("pages without count", 1, @"<< /Type /Pages /Kids [3 0 R 4 0 R] /MediaBox [0 0 100 100] >>");
        WITH("pages count 0", 1, @"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 0 /MediaBox [0 0 100 100] >>");
        WITH("pages count negative", 1, @"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count -1 /MediaBox [0 0 100 100] >>");
        WITH("a page that is missing", 1, @"<< /Type /Pages /Kids [3 0 R 9 0 R 4 0 R] /Count 3 /MediaBox [0 0 100 100] >>");
        WITH("a page that is null", 1, @"<< /Type /Pages /Kids [3 0 R null 4 0 R] /Count 3 /MediaBox [0 0 100 100] >>");
        WITH("pages without type", 1, @"<< /Kids [3 0 R 4 0 R] /Count 2 /MediaBox [0 0 100 100] >>");
        WITH("page without type", 2, @"<< /Parent 2 0 R /Contents 5 0 R >>");
        WITH("page of another type", 2, @"<< /Type /Template /Parent 2 0 R /Contents 5 0 R >>");
        WITH("page without parent", 2, @"<< /Type /Page /MediaBox [0 0 100 100] /Contents 5 0 R >>");
        WITH("no media box", 1, @"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>");
        WITH("pages in a circle", 1, @"<< /Type /Pages /Kids [2 0 R 4 0 R] /Count 2 /MediaBox [0 0 100 100] >>");
        WITH("the root is a page", 0, @"<< /Type /Catalog /Pages 3 0 R >>");
        WITH("catalog without type", 0, @"<< /Pages 2 0 R >>");
        WITH("catalog of another type", 0, @"<< /Type /Other /Pages 2 0 R >>");
        WITH("catalog without pages", 0, @"<< /Type /Catalog >>");
        WITH("catalog names version 1.7", 0, @"<< /Type /Catalog /Version /1.7 /Pages 2 0 R >>");
        WITH("catalog names version 1.2", 0, @"<< /Type /Catalog /Version /1.2 /Pages 2 0 R >>");
        WITH("catalog is no dictionary", 0, @"[1 2 3]");
        WITH("dictionary not closed", 5, @"<< /Title (Whole)");
        show("nothing", [NSData data]);
        show("text", bytes(@"This is no PDF file at all, only a line of words.\n"));
    }
    return 0;
}
