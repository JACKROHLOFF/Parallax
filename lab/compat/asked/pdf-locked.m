// What Core Graphics says about protected PDF files: locked or not, what may be done, what a
// password opens. The files are made here with each scheme of ISO 32000 (7.6): RC4 with 40 and
// 128 bits, AES with 128 and 256 bits. No window.
#import <CommonCrypto/CommonCrypto.h>
#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>

static const unsigned char pad[32] = {
        0x28, 0xBF, 0x4E, 0x5E, 0x4E, 0x75, 0x8A, 0x41, 0x64, 0x00, 0x4E, 0x56, 0xFF, 0xFA, 0x01, 0x08,
        0x2E, 0x2E, 0x00, 0xB6, 0xD0, 0x68, 0x3E, 0x80, 0x2F, 0x0C, 0xA9, 0xFE, 0x64, 0x53, 0x69, 0x7A};
static const unsigned char fileID[16] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15};

typedef struct {
    int version, revision, length; // V, R, bytes of the key
    int permissions;
    const char *user, *owner;
    unsigned char O[48], U[48], OE[32], UE[32], perms[16], key[32];
} Lock;

static NSData *rc4(NSData *key, NSData *data) {
    NSMutableData *out = [NSMutableData dataWithLength: [data length]];
    size_t moved;
    CCCrypt(kCCEncrypt, kCCAlgorithmRC4, 0, [key bytes], [key length], NULL, [data bytes], [data length],
            [out mutableBytes], [out length], &moved);
    return out;
}

static NSData *aes(const void *key, size_t keyLength, const void *iv, NSData *data, BOOL padded) {
    NSMutableData *out = [NSMutableData dataWithLength: [data length] + 16];
    size_t moved = 0;
    CCCrypt(kCCEncrypt, kCCAlgorithmAES, padded ? kCCOptionPKCS7Padding : 0, key, keyLength, iv,
            [data bytes], [data length], [out mutableBytes], [out length], &moved);
    [out setLength: moved];
    return out;
}

static NSData *padded(const char *password) {
    size_t length = MIN(strlen(password), 32);
    NSMutableData *out = [NSMutableData dataWithBytes: password length: length];
    [out appendBytes: pad length: 32 - length];
    return out;
}

static NSData *md5(NSData *data) {
    unsigned char digest[16];
    CC_MD5([data bytes], (CC_LONG) [data length], digest);
    return [NSData dataWithBytes: digest length: 16];
}

static NSData *rounds(NSData *key, NSData *data, BOOL many) {
    data = rc4(key, data);
    for (int i = 1; many && i <= 19; i++) {
        NSMutableData *changed = [[key mutableCopy] autorelease];
        for (NSUInteger j = 0; j < [changed length]; j++)
            ((unsigned char *) [changed mutableBytes])[j] ^= i;
        data = rc4(changed, data);
    }
    return data;
}

// Algorithm 2.B of ISO 32000-2, or a plain SHA-256 for revision 5
static NSData *hash(int revision, const char *password, NSData *salt, NSData *user) {
    NSMutableData *input = [NSMutableData dataWithBytes: password length: strlen(password)];
    unsigned char k[64];
    size_t size = 32;
    [input appendData: salt];
    [input appendData: user];
    CC_SHA256([input bytes], (CC_LONG) [input length], k);
    if (revision < 6)
        return [NSData dataWithBytes: k length: 32];
    for (int i = 0;; i++) {
        NSMutableData *one = [NSMutableData dataWithBytes: password length: strlen(password)];
        [one appendBytes: k length: size];
        [one appendData: user];
        NSMutableData *all = [NSMutableData data];
        for (int j = 0; j < 64; j++)
            [all appendData: one];
        NSData *e = aes(k, 16, k + 16, all, NO);
        const unsigned char *bytes = [e bytes];
        int rest = 0;
        for (int j = 0; j < 16; j++)
            rest += bytes[j];
        if (rest % 3 == 0) { CC_SHA256(bytes, (CC_LONG) [e length], k); size = 32; }
        else if (rest % 3 == 1) { CC_SHA384(bytes, (CC_LONG) [e length], k); size = 48; }
        else { CC_SHA512(bytes, (CC_LONG) [e length], k); size = 64; }
        if (i >= 63 && bytes[[e length] - 1] <= i - 31)
            break;
    }
    return [NSData dataWithBytes: k length: 32];
}

static void make(Lock *lock) {
    if (lock->version == 5) {
        static const unsigned char zero[16];
        NSData *us = [@"uservali" dataUsingEncoding: NSASCIIStringEncoding], *uk = [@"userkeys" dataUsingEncoding: NSASCIIStringEncoding];
        NSData *os = [@"ownrvali" dataUsingEncoding: NSASCIIStringEncoding], *ok = [@"ownrkeys" dataUsingEncoding: NSASCIIStringEncoding];
        for (int i = 0; i < 32; i++)
            lock->key[i] = i * 7 + 3;
        NSData *key = [NSData dataWithBytes: lock->key length: 32];
        memcpy(lock->U, [hash(lock->revision, lock->user, us, [NSData data]) bytes], 32);
        memcpy(lock->U + 32, [us bytes], 8);
        memcpy(lock->U + 40, [uk bytes], 8);
        NSData *user = [NSData dataWithBytes: lock->U length: 48];
        memcpy(lock->UE, [aes([hash(lock->revision, lock->user, uk, [NSData data]) bytes], 32, zero, key, NO) bytes], 32);
        memcpy(lock->O, [hash(lock->revision, lock->owner, os, user) bytes], 32);
        memcpy(lock->O + 32, [os bytes], 8);
        memcpy(lock->O + 40, [ok bytes], 8);
        memcpy(lock->OE, [aes([hash(lock->revision, lock->owner, ok, user) bytes], 32, zero, key, NO) bytes], 32);
        unsigned char perms[16] = {lock->permissions, lock->permissions >> 8, lock->permissions >> 16, lock->permissions >> 24,
                                   255, 255, 255, 255, 'T', 'a', 'd', 'b', 1, 2, 3, 4};
        memcpy(lock->perms, [aes(lock->key, 32, zero, [NSData dataWithBytes: perms length: 16], NO) bytes], 16);
        return;
    }
    BOOL many = lock->revision >= 3;
    NSData *digest = md5(padded(*lock->owner ? lock->owner : lock->user));
    for (int i = 0; many && i < 50; i++)
        digest = md5([digest subdataWithRange: NSMakeRange(0, lock->length)]);
    memcpy(lock->O, [rounds([digest subdataWithRange: NSMakeRange(0, lock->length)], padded(lock->user), many) bytes], 32);
    NSMutableData *input = [[padded(lock->user) mutableCopy] autorelease];
    [input appendBytes: lock->O length: 32];
    unsigned char p[4] = {lock->permissions, lock->permissions >> 8, lock->permissions >> 16, lock->permissions >> 24};
    [input appendBytes: p length: 4];
    [input appendBytes: fileID length: 16];
    digest = md5(input);
    for (int i = 0; many && i < 50; i++)
        digest = md5([digest subdataWithRange: NSMakeRange(0, lock->length)]);
    memcpy(lock->key, [digest bytes], lock->length);
    NSData *key = [digest subdataWithRange: NSMakeRange(0, lock->length)];
    if (!many)
        memcpy(lock->U, [rc4(key, [NSData dataWithBytes: pad length: 32]) bytes], 32);
    else {
        NSMutableData *check = [NSMutableData dataWithBytes: pad length: 32];
        [check appendBytes: fileID length: 16];
        memcpy(lock->U, [rounds(key, md5(check), YES) bytes], 16);
    }
}

static NSData *locked(Lock *lock, int number, NSData *data) {
    static const unsigned char iv[16] = "initial vector!";
    if (lock->version == 0)
        return data;
    NSData *key = [NSData dataWithBytes: lock->key length: lock->length];
    if (lock->version < 5) {
        NSMutableData *input = [[key mutableCopy] autorelease];
        unsigned char n[5] = {number, number >> 8, number >> 16, 0, 0};
        [input appendBytes: n length: 5];
        if (lock->version == 4)
            [input appendBytes: "sAlT" length: 4];
        key = [md5(input) subdataWithRange: NSMakeRange(0, MIN(lock->length + 5, 16))];
        if (lock->version < 4)
            return rc4(key, data);
    }
    NSMutableData *out = [NSMutableData dataWithBytes: iv length: 16];
    [out appendData: aes([key bytes], [key length], iv, data, YES)];
    return out;
}

static NSString *hex(const void *bytes, NSUInteger length) {
    NSMutableString *out = [NSMutableString stringWithString: @"<"];
    for (NSUInteger i = 0; i < length; i++)
        [out appendFormat: @"%02X", ((const unsigned char *) bytes)[i]];
    [out appendString: @">"];
    return out;
}

static CGPDFDocumentRef document(Lock *lock) {
    NSMutableData *file = [NSMutableData dataWithData: [@"%PDF-1.7\n" dataUsingEncoding: NSASCIIStringEncoding]];
    NSMutableArray *places = [NSMutableArray array];
    NSData *title = locked(lock, 5, [@"A quiet title" dataUsingEncoding: NSASCIIStringEncoding]);
    NSData *content = locked(lock, 4, [@"1 0 0 rg 10 10 30 30 re f" dataUsingEncoding: NSASCIIStringEncoding]);
    void (^add)(NSString *) = ^(NSString *text) {
        [file appendData: [text dataUsingEncoding: NSASCIIStringEncoding]];
    };
    void (^start)(void) = ^{
        [places addObject: @([file length])];
        add([NSString stringWithFormat: @"%d 0 obj\n", (int) [places count]]);
    };
    start(); add(@"<< /Type /Catalog /Pages 2 0 R >>\nendobj\n");
    start(); add(@"<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n");
    start(); add(@"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 100 100] /Contents 4 0 R >>\nendobj\n");
    start(); add([NSString stringWithFormat: @"<< /Length %d >>\nstream\n", (int) [content length]]);
    [file appendData: content]; add(@"\nendstream\nendobj\n");
    start(); add([NSString stringWithFormat: @"<< /Title %@ >>\nendobj\n", hex([title bytes], [title length])]);
    if (lock->version) {
        start();
        add([NSString stringWithFormat: @"<< /Filter /Standard /V %d /R %d /Length %d /P %d /O %@ /U %@", lock->version, lock->revision,
                lock->length * 8, lock->permissions, hex(lock->O, lock->version == 5 ? 48 : 32), hex(lock->U, lock->version == 5 ? 48 : 32)]);
        if (lock->version >= 4)
            add([NSString stringWithFormat: @" /CF << /StdCF << /CFM /%@ /AuthEvent /DocOpen /Length %d >> >> /StmF /StdCF /StrF /StdCF",
                    lock->version == 5 ? @"AESV3" : @"AESV2", lock->length]);
        if (lock->version == 5)
            add([NSString stringWithFormat: @" /OE %@ /UE %@ /Perms %@", hex(lock->OE, 32), hex(lock->UE, 32), hex(lock->perms, 16)]);
        add(@" >>\nendobj\n");
    }
    int start0 = (int) [file length];
    add([NSString stringWithFormat: @"xref\n0 %d\n0000000000 65535 f \n", (int) [places count] + 1]);
    for (NSNumber *place in places)
        add([NSString stringWithFormat: @"%010d 00000 n \n", [place intValue]]);
    add([NSString stringWithFormat: @"trailer\n<< /Size %d /Root 1 0 R /Info 5 0 R /ID [%@ %@]%@ >>\nstartxref\n%d\n%%%%EOF\n",
            (int) [places count] + 1, hex(fileID, 16), hex(fileID, 16), lock->version ? @" /Encrypt 6 0 R" : @"", start0]);
    CGDataProviderRef provider = CGDataProviderCreateWithCFData((CFDataRef) file);
    CGPDFDocumentRef result = CGPDFDocumentCreateWithProvider(provider);
    CGDataProviderRelease(provider);
    return result;
}

static void say(const char *when, CGPDFDocumentRef d) {
    CGPDFPageRef page = CGPDFDocumentGetPage(d, 1);
    CGPDFDictionaryRef info = CGPDFDocumentGetInfo(d);
    CGPDFStringRef title = NULL;
    NSString *text = nil;
    unsigned char pixels[100 * 100 * 4];
    memset(pixels, 255, sizeof(pixels));
    if (info != NULL && CGPDFDictionaryGetString(info, "Title", &title))
        text = [(NSString *) CGPDFStringCopyTextString(title) autorelease];
    if (page != NULL) {
        CGColorSpaceRef space = CGColorSpaceCreateDeviceRGB();
        CGContextRef context = CGBitmapContextCreate(pixels, 100, 100, 8, 400, space, kCGImageAlphaPremultipliedLast);
        CGContextDrawPDFPage(context, page);
        CGContextRelease(context);
        CGColorSpaceRelease(space);
    }
    unsigned char *middle = pixels + 75 * 400 + 25 * 4;
    printf("  %-14s encrypted %d unlocked %d pages %zu page %d catalog %d info %d title %s copying %d printing %d permissions %u drawn %d\n", when,
           CGPDFDocumentIsEncrypted(d), CGPDFDocumentIsUnlocked(d), CGPDFDocumentGetNumberOfPages(d), page != NULL,
           CGPDFDocumentGetCatalog(d) != NULL, info != NULL, text ? [text UTF8String] : "none", CGPDFDocumentAllowsCopying(d),
           CGPDFDocumentAllowsPrinting(d), (unsigned) CGPDFDocumentGetAccessPermissions(d), middle[0] > 200 && middle[1] < 80);
}

int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    @autoreleasepool {
        static const struct { const char *name; int version, revision, length; } kinds[] = {
                {"none", 0, 0, 0}, {"rc4-40", 1, 2, 5}, {"rc4-128", 2, 3, 16}, {"aes-128", 4, 4, 16}, {"aes-256 r5", 5, 5, 32}, {"aes-256", 5, 6, 32}};
        static const char *users[] = {"", "secret"};
        static const int permissions[] = {-4, -3904, -44};
        for (int k = 0; k < 6; k++)
            for (int u = 0; u < 2; u++)
                for (int p = 0; p < 3; p++) {
                    if (k == 0 && (u || p))
                        continue;
                    Lock lock = {kinds[k].version, kinds[k].revision, kinds[k].length, permissions[p], users[u], "owner"};
                    if (lock.version)
                        make(&lock);
                    CGPDFDocumentRef d = document(&lock);
                    printf("%s, user '%s', P %d: %s\n", kinds[k].name, users[u], permissions[p], d ? "opened" : "not opened");
                    if (d == NULL)
                        continue;
                    say("fresh", d);
                    printf("  wrong password: %d\n", CGPDFDocumentUnlockWithPassword(d, "wrong"));
                    say("after wrong", d);
                    printf("  user password: %d\n", CGPDFDocumentUnlockWithPassword(d, users[u]));
                    say("after user", d);
                    printf("  owner password: %d\n", CGPDFDocumentUnlockWithPassword(d, "owner"));
                    say("after owner", d);
                    CGPDFDocumentRelease(d);
                    d = document(&lock);
                    printf("  owner password at once: %d\n", CGPDFDocumentUnlockWithPassword(d, "owner"));
                    say("then", d);
                    CGPDFDocumentRelease(d);
                }
        // every single permission bit, opened without a password
        for (int bit = 2; bit < 12; bit++) {
            Lock lock = {4, 4, 16, (int) (0xFFFFF0C0u | (1u << bit)), "", "owner"};
            make(&lock);
            CGPDFDocumentRef d = document(&lock);
            printf("bit %d: copying %d printing %d permissions %u\n", bit + 1, CGPDFDocumentAllowsCopying(d), CGPDFDocumentAllowsPrinting(d),
                   (unsigned) CGPDFDocumentGetAccessPermissions(d));
            CGPDFDocumentRelease(d);
            Lock old = {1, 2, 5, (int) (0xFFFFFFC0u | (1u << bit)), "", "owner"};
            make(&old);
            d = document(&old);
            printf("bit %d, revision 2: permissions %u\n", bit + 1, (unsigned) CGPDFDocumentGetAccessPermissions(d));
            CGPDFDocumentRelease(d);
        }
        printf("NULL document: %d %d %d\n", CGPDFDocumentIsEncrypted(NULL), CGPDFDocumentIsUnlocked(NULL), CGPDFDocumentUnlockWithPassword(NULL, ""));
    }
    return 0;
}
