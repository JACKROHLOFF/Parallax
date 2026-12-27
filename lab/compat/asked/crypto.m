// Every cipher, mode, digest, MAC and key derivation of CommonCrypto, and the keys of Security, on
// fixed input. No window. What a real library gives is the same everywhere; a hollow one shows at once.
#import <CommonCrypto/CommonCrypto.h>
#import <CommonCrypto/CommonRandom.h>
#import <Foundation/Foundation.h>
#import <Security/Security.h>
#include "survive.h"

static unsigned char in[256], key[64], iv[32];
static void hex(const char *what, const void *bytes, size_t length) {
    printf("%s ", what);
    for (size_t i = 0; i < length && i < 40; i++) printf("%02x", ((const unsigned char *) bytes)[i]);
    printf(" (%zu)\n", length);
}

static void ciphers(CCAlgorithm a, const char *name, const int *lengths) {
    static const struct { CCMode mode; const char *name; } modes[] = {{kCCModeECB, "ecb"}, {kCCModeCBC, "cbc"}, {kCCModeCFB, "cfb"}, {kCCModeCTR, "ctr"},
            {kCCModeOFB, "ofb"}, {kCCModeRC4, "rc4"}, {kCCModeCFB8, "cfb8"}};
    for (int l = 0; lengths[l]; l++) {
        for (int m = 0; m < 7; m++) {
            // macOS ends the program in CCCryptorRelease for the RC4 mode of any other cipher
            if ((modes[m].mode == kCCModeRC4) != (a == kCCAlgorithmRC4)) continue;
            for (int padding = 0; padding < 2; padding++)
                for (int size = 16; size <= 48; size += 16 + (size == 16) * 5) {
                    CCCryptorRef c = NULL;
                    unsigned char out[128] = {0}, back[128] = {0};
                    size_t moved = 0, last = 0;
                    int s = CCCryptorCreateWithMode(kCCEncrypt, modes[m].mode, a, padding ? ccPKCS7Padding : ccNoPadding, iv, key, lengths[l], NULL, 0, 0,
                            modes[m].mode == kCCModeCTR ? kCCModeOptionCTR_BE : 0, &c);
                    char what[100];
                    snprintf(what, sizeof what, "%s-%d %s%s %d:", name, lengths[l] * 8, modes[m].name, padding ? " padded" : "", size);
                    if (s) { printf("%s create %d\n", what, s); break; }
                    int u = CCCryptorUpdate(c, in, size, out, sizeof out, &moved);
                    int f = CCCryptorFinal(c, out + moved, sizeof out - moved, &last);
                    CCCryptorRelease(c);
                    printf("%d %d ", u, f);
                    hex(what, out, moved + last);
                    size_t total = moved + last;
                    if (u || f || CCCryptorCreateWithMode(kCCDecrypt, modes[m].mode, a, padding ? ccPKCS7Padding : ccNoPadding, iv, key, lengths[l], NULL, 0, 0,
                            modes[m].mode == kCCModeCTR ? kCCModeOptionCTR_BE : 0, &c)) continue;
                    moved = last = 0;
                    u = CCCryptorUpdate(c, out, total, back, sizeof back, &moved);
                    f = CCCryptorFinal(c, back + moved, sizeof back - moved, &last);
                    CCCryptorRelease(c);
                    printf("  back %d %d %zu same %d\n", u, f, moved + last, memcmp(back, in, moved + last) == 0);
                }
        }
        unsigned char out[200];
        size_t moved = 0;
        for (int options = 0; options < 4; options++) {
            int s = CCCrypt(kCCEncrypt, a, options, key, lengths[l], iv, in, 40, out, sizeof out, &moved);
            printf("%s-%d one call, options %d: %d ", name, lengths[l] * 8, options, s);
            hex("", out, s ? 0 : moved);
        }
    }
}

int main(int argc, char **argv) {
    SURVIVE(argc, argv, 20);
    for (int i = 0; i < 256; i++) in[i] = i * 13 + 5;
    for (int i = 0; i < 64; i++) key[i] = i * 7 + 1;
    for (int i = 0; i < 32; i++) iv[i] = i * 3 + 9;
    if (ASK("aes")) ciphers(kCCAlgorithmAES, "aes", (int[]){16, 24, 32, 0});
    if (ASK("des")) ciphers(kCCAlgorithmDES, "des", (int[]){8, 0});
    if (ASK("3des")) ciphers(kCCAlgorithm3DES, "3des", (int[]){24, 0});
    if (ASK("cast")) ciphers(kCCAlgorithmCAST, "cast", (int[]){5, 10, 16, 0});
    if (ASK("rc4")) ciphers(kCCAlgorithmRC4, "rc4", (int[]){5, 16, 32, 0});
    if (ASK("rc2")) ciphers(kCCAlgorithmRC2, "rc2", (int[]){5, 8, 16, 0});
    if (ASK("blowfish")) ciphers(kCCAlgorithmBlowfish, "blowfish", (int[]){8, 16, 56, 0});
    unsigned char out[128];
    if (ASK("digests")) {
        for (int n = 0; n < 200; n += 67) {
            CC_MD2(in, n, out); hex("md2", out, 16);
            CC_MD4(in, n, out); hex("md4", out, 16);
            CC_MD5(in, n, out); hex("md5", out, 16);
            CC_SHA1(in, n, out); hex("sha1", out, 20);
            CC_SHA224(in, n, out); hex("sha224", out, 28);
            CC_SHA256(in, n, out); hex("sha256", out, 32);
            CC_SHA384(in, n, out); hex("sha384", out, 48);
            CC_SHA512(in, n, out); hex("sha512", out, 64);
        }
    }
    if (ASK("hmac"))
        for (int a = 0; a <= 5; a++) for (int k = 5; k <= 64; k += 59) { memset(out, 0, 64); CCHmac(a, key, k, in, 100, out); char w[40]; snprintf(w, 40, "hmac %d key %d", a, k); hex(w, out, a == 0 ? 20 : a == 1 ? 16 : a == 2 ? 32 : a == 3 ? 48 : a == 4 ? 64 : 28); }
    if (ASK("pbkdf2"))
        for (int a = 1; a <= 5; a++) { int s = CCKeyDerivationPBKDF(kCCPBKDF2, "password", 8, in, 16, a, 1000, out, 48); printf("%d ", s); hex("pbkdf2", out, 48); }
    if (ASK("calibrate")) printf("calibrate %d\n", CCCalibratePBKDF(kCCPBKDF2, 8, 16, kCCPRFHmacAlgSHA256, 32, 50) > 1000);
    if (ASK("wrap")) {
        size_t size = CCSymmetricWrappedSize(kCCWRAPAES, 32), got = sizeof out;
        int s = CCSymmetricKeyWrap(kCCWRAPAES, CCrfc3394_iv, CCrfc3394_ivLen, key, 16, in, 32, out, &size);
        printf("wrap %d ", s); hex("", out, size);
        unsigned char back[64]; size_t length = sizeof back;
        s = CCSymmetricKeyUnwrap(kCCWRAPAES, CCrfc3394_iv, CCrfc3394_ivLen, key, 16, out, size, back, &length);
        printf("unwrap %d %zu same %d\n", s, length, memcmp(back, in, 32) == 0); (void) got;
    }
    if (ASK("random")) { unsigned char a[16] = {0}, b[16] = {0}; int s = CCRandomGenerateBytes(a, 16); s |= SecRandomCopyBytes(kSecRandomDefault, 16, b); printf("random %d differ %d\n", s, memcmp(a, b, 16) != 0); }
    static const struct { const char *name; int ec, bits; } kinds[] = {{"rsa", 0, 2048}, {"p256", 1, 256}, {"p384", 1, 384}, {"p521", 1, 521}};
    for (int k = 0; k < 4; k++) {
        if (!ASK(kinds[k].name)) continue;
        @autoreleasepool {
            CFErrorRef e = NULL;
            SecKeyRef private = SecKeyCreateRandomKey((CFDictionaryRef) @{(id) kSecAttrKeyType: (id) (kinds[k].ec ? kSecAttrKeyTypeECSECPrimeRandom : kSecAttrKeyTypeRSA), (id) kSecAttrKeySizeInBits: @(kinds[k].bits)}, &e);
            printf("%s key %d error %ld block %zu\n", kinds[k].name, private != NULL, e ? CFErrorGetCode(e) : 0, private ? SecKeyGetBlockSize(private) : 0);
            if (private == NULL) continue;
            SecKeyRef public = SecKeyCopyPublicKey(private);
            NSData *outside = (NSData *) SecKeyCopyExternalRepresentation(public, NULL), *inside = (NSData *) SecKeyCopyExternalRepresentation(private, NULL);
            printf("  public %d private %d\n", (int) [outside length] / 4, [inside length] > 60);
            SecKeyRef again = SecKeyCreateWithData((CFDataRef) outside, (CFDictionaryRef) @{(id) kSecAttrKeyType: (id) (kinds[k].ec ? kSecAttrKeyTypeECSECPrimeRandom : kSecAttrKeyTypeRSA), (id) kSecAttrKeyClass: (id) kSecAttrKeyClassPublic}, NULL);
            printf("  read again %d\n", again != NULL);
            NSArray *signs = kinds[k].ec ? @[(id) kSecKeyAlgorithmECDSASignatureMessageX962SHA256, (id) kSecKeyAlgorithmECDSASignatureMessageX962SHA512, (id) kSecKeyAlgorithmECDSASignatureDigestX962SHA256]
                    : @[(id) kSecKeyAlgorithmRSASignatureMessagePKCS1v15SHA256, (id) kSecKeyAlgorithmRSASignatureMessagePSSSHA256, (id) kSecKeyAlgorithmRSASignatureDigestPKCS1v15SHA1];
            for (id algorithm in signs) {
                NSData *message = [NSData dataWithBytes: in length: algorithm == [signs lastObject] ? (kinds[k].ec ? 32 : 20) : 100];
                NSData *signature = (NSData *) SecKeyCreateSignature(private, (SecKeyAlgorithm) algorithm, (CFDataRef) message, NULL);
                NSMutableData *wrong = [[message mutableCopy] autorelease]; ((char *) [wrong mutableBytes])[3] ^= 1;
                printf("  %s: supported %d signed %d right %d wrong %d\n", [algorithm UTF8String], SecKeyIsAlgorithmSupported(private, kSecKeyOperationTypeSign, (SecKeyAlgorithm) algorithm), signature != nil,
                       signature && again && SecKeyVerifySignature(again, (SecKeyAlgorithm) algorithm, (CFDataRef) message, (CFDataRef) signature, NULL), signature && again && SecKeyVerifySignature(again, (SecKeyAlgorithm) algorithm, (CFDataRef) wrong, (CFDataRef) signature, NULL));
            }
            NSArray *seals = kinds[k].ec ? @[(id) kSecKeyAlgorithmECIESEncryptionCofactorX963SHA256AESGCM, (id) kSecKeyAlgorithmECIESEncryptionStandardVariableIVX963SHA256AESGCM] : @[(id) kSecKeyAlgorithmRSAEncryptionPKCS1, (id) kSecKeyAlgorithmRSAEncryptionOAEPSHA256, (id) kSecKeyAlgorithmRSAEncryptionOAEPSHA1AESGCM];
            for (id algorithm in seals) {
                NSData *message = [NSData dataWithBytes: in length: 50];
                NSData *sealed = (NSData *) SecKeyCreateEncryptedData(public, (SecKeyAlgorithm) algorithm, (CFDataRef) message, NULL);
                NSData *open = sealed ? (NSData *) SecKeyCreateDecryptedData(private, (SecKeyAlgorithm) algorithm, (CFDataRef) sealed, NULL) : nil;
                printf("  %s: %d bytes, opened %d\n", [algorithm UTF8String], (int) [sealed length], [open isEqual: message]);
            }
            if (kinds[k].ec) {
                SecKeyRef other = SecKeyCreateRandomKey((CFDictionaryRef) @{(id) kSecAttrKeyType: (id) kSecAttrKeyTypeECSECPrimeRandom, (id) kSecAttrKeySizeInBits: @(kinds[k].bits)}, NULL);
                NSData *one = other ? (NSData *) SecKeyCopyKeyExchangeResult(private, kSecKeyAlgorithmECDHKeyExchangeStandard, SecKeyCopyPublicKey(other), (CFDictionaryRef) @{}, NULL) : nil;
                NSData *two = other ? (NSData *) SecKeyCopyKeyExchangeResult(other, kSecKeyAlgorithmECDHKeyExchangeStandard, public, (CFDictionaryRef) @{}, NULL) : nil;
                printf("  exchange %d bytes same %d\n", (int) [one length], one && [one isEqual: two]);
            }
        }
    }
    return 0;
}
