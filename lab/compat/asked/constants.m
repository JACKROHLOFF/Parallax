// clang -framework Foundation constants.m -o constants && ./constants constants.names > constants.macos
// What the named constants of the frameworks hold: a key or a name that is spelled differently here fails without a word in every program that uses it, or that has
// the text from a file or from another framework's name for it. constants.names has one "Framework symbol" in each line (the ones that Darling exports); more may
// be added. One line for each that macOS has: framework, symbol, and the text, number, or the kind of thing that is there. Only the values of public constants.
#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#include <dlfcn.h>
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <stdio.h>
#include <string.h>

static BOOL readable(const void *address, size_t length) {
    char buffer[16];
    mach_vm_size_t got = 0;
    return length <= sizeof(buffer) && mach_vm_read_overwrite(mach_task_self(), (mach_vm_address_t) address, length, (mach_vm_address_t) buffer, &got) == KERN_SUCCESS && got == length;
}

// The class is compared and the text read from the string's four fields (class, flags, characters, length), as the compiler lays them: on macOS 27.3 a few hundred of
// these constants (NSMetadataUbiquitousItemPercentUploadedKey is the first) stop a program with SIGTRAP when it asks them for their class or sends them a message here.
static BOOL isLaid(void *value, Class laid) {
    return readable((char *) value + 16, 16) && ((*(uintptr_t *) value ^ (uintptr_t) laid) & 0x7ffffffffff8) == 0;
}
static NSString *textOf(void *value) {
    uintptr_t *field = value;
    BOOL wide = (field[1] & 0x10) != 0;
    return [[[NSString alloc] initWithBytes: (void *) (field[2] & 0x7fffffffffff) length: field[3] * (wide ? 2 : 1) encoding: wide ? NSUTF16LittleEndianStringEncoding : NSUTF8StringEncoding] autorelease];
}

int main(int argc, char **argv) {
    @autoreleasepool {
        FILE *names = fopen(argc > 1 ? argv[1] : "constants.names", "r");
        if (names == NULL)
            return 2;
        // The class of the strings that a compiler lays down; anything else is only believed when it is a tagged value
        Class laid = [@"constant" class];
        char line[512], framework[200], symbol[300], last[200] = "";
        while (fgets(line, sizeof(line), names) != NULL) {
            if (sscanf(line, "%199s %299s", framework, symbol) != 2)
                continue;
            if (strcmp(framework, last) != 0) {
                char path[600];
                snprintf(path, sizeof(path), "/System/Library/Frameworks/%s.framework/%s", framework, framework);
                dlopen(path, RTLD_LAZY | RTLD_GLOBAL);
                strcpy(last, framework);
                fflush(stdout);
            }
            void **at = dlsym(RTLD_DEFAULT, symbol);
            Dl_info info;
            if (at == NULL || dladdr(at, &info) == 0 || !readable(at, 8) || ((uintptr_t) at & 7) != 0)
                continue;
            void *value = *at;
            if (value == NULL) {
                printf("%s\t%s\tnull\n", framework, symbol);
            } else if (((uintptr_t) value & 7) == 0 && (uintptr_t) value > 0x100000 && readable(value, 16) && isLaid(value, laid)) {
                NSString *text = [textOf(value) stringByReplacingOccurrencesOfString: @"\n" withString: @"\\n"];
                printf("%s\t%s\t\"%s\"\n", framework, symbol, [text UTF8String]);
            } else {
                double number;
                memcpy(&number, at, sizeof(number));
                if (number > 1e-6 && number < 1e9)
                    printf("%s\t%s\tnumber %g\n", framework, symbol, number);
                else
                    printf("%s\t%s\tsomething else\n", framework, symbol);
            }
        }
    }
    return 0;
}
