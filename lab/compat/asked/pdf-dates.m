// How Core Graphics reads the dates of a PDF file (CGPDFStringCopyDate), and how walking an array
// or a dictionary ends early. No window.
#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>

int main(void) {
    @autoreleasepool {
        NSArray *dates = @[@"D:20240102030405Z", @"D:20240102030405+01'30'", @"D:20240102030405-08'00", @"D:20240102030405+0100", @"D:20240102030405+01",
                @"D:20240102030405Z00'00'", @"D:20240102030405", @"D:202401020304", @"D:2024010203", @"D:20240102", @"D:202401", @"D:2024", @"D:202", @"D:",
                @"20240102030405Z", @"2024", @"", @"D:20241302030405Z", @"D:20240230030405Z", @"D:20240102250405Z", @"D:20240102036105Z", @"D:20240102030461Z", @"D:20240002030405Z",
                @"D:20240100030405Z", @"D: 20240102030405Z", @"D:20240102030405 Z", @"D:20240102030405X", @"D:20240102030405+25'00'", @"D:20240102030405+01'75'",
                @"D:19991231235959-23'59'", @"d:20240102030405Z", @"D:2024-01-02", @"D:191000102030405Z", @"D:00000102030405Z", @"Tue Jan 2 2024", @"D:20240102030405Zxx", @"D:2024010", @"D:202401023", @"D:20240102030405+", @"D:20240102030405+1",
                @"D:20240102030405-08'00'", @"D:20240102030405+08'00'", @"D:20240102030405-01'30'", @"D:20240102030405+14'00'", @"D:20240102030405+15'00'", @"D:20240102030405+12'00'", @"D:20240102030405-12'00'", @"D:20240102030405-13'00'", @"D:20240102030405+23'59'", @"D:20240102030405+23'00'", @"D:20240102030405-23'00'", @"D:20240102030405+24'00'", @"D:20240102030405+01'59'", @"D:20240102030405+01'60'", @"D:20240102030405+01'30'x", @"D:20240102030405+1'30'", @"D:20240102030405+01'30", @"D:20240102030405+01'3'", @"D:20240102030405-00'30'", @"D:20240102030405 +01'30'", @"D:20240102030405+01 30'"];
        NSMutableString *file = [NSMutableString stringWithString: @"%PDF-1.4\n"];
        NSMutableArray *places = [NSMutableArray array];
        NSString *objects[] = {@"<< /Type /Catalog /Pages 2 0 R /A 1 /B 2 /C 3 >>", @"<< /Type /Pages /Kids [4 0 R] /Count 1 >>", nil, @"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 9 9] >>"};
        NSMutableString *list = [NSMutableString stringWithString: @"<< /Dates [\n"];
        for (NSString *date in dates)
            [list appendFormat: @"(%@)\n", date];
        [list appendString: @"] >>"];
        objects[2] = list;
        for (int i = 0; i < 4; i++) {
            [places addObject: @([file length])];
            [file appendFormat: @"%d 0 obj\n%@\nendobj\n", i + 1, objects[i]];
        }
        int start = (int) [file length];
        [file appendString: @"xref\n0 5\n0000000000 65535 f \n"];
        for (NSNumber *place in places)
            [file appendFormat: @"%010d 00000 n \n", [place intValue]];
        [file appendFormat: @"trailer\n<< /Size 5 /Root 1 0 R /Info 3 0 R >>\nstartxref\n%d\n%%%%EOF\n", start];
        CGDataProviderRef provider = CGDataProviderCreateWithCFData((CFDataRef) [file dataUsingEncoding: NSASCIIStringEncoding]);
        CGPDFDocumentRef d = CGPDFDocumentCreateWithProvider(provider);
        CGPDFArrayRef array = NULL;
        CGPDFDictionaryGetArray(CGPDFDocumentGetInfo(d), "Dates", &array);
        for (size_t i = 0; i < CGPDFArrayGetCount(array); i++) {
            CGPDFStringRef string;
            CGPDFArrayGetString(array, i, &string);
            NSDate *date = (NSDate *) CGPDFStringCopyDate(string);
            printf("'%s' %s\n", [dates[i] UTF8String], date ? [[NSString stringWithFormat: @"%.3f", [date timeIntervalSince1970]] UTF8String] : "nil");
        }
        __block int walked = 0;
        CGPDFArrayApplyBlock(array, ^bool(size_t index, CGPDFObjectRef value, void *info) { walked++; return index < 4; }, NULL);
        printf("array walked %d\n", walked);
        walked = 0;
        CGPDFDictionaryApplyBlock(CGPDFDocumentGetCatalog(d), ^bool(const char *key, CGPDFObjectRef value, void *info) { walked++; return walked < 3; }, NULL);
        printf("dictionary walked %d\n", walked);
    }
    return 0;
}
