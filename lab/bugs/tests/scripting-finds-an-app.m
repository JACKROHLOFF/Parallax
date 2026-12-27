// Does ScriptingBridge give an object for an app that is installed? com.apple.finder is one that Darling has too.
// clang -fobjc-arc -framework Foundation -framework AppKit -framework ScriptingBridge scripting-finds-an-app.m -o t && ./t
// Exit 0: an object for the Finder, none for an app that isn't there. 1: not. 77 (SKIP): there is no Finder here.
#import <AppKit/AppKit.h>
#import <ScriptingBridge/ScriptingBridge.h>
#import <objc/runtime.h>

int main(void) {
    @autoreleasepool {
        if (![NSWorkspace.sharedWorkspace URLForApplicationWithBundleIdentifier:@"com.apple.finder"]) { puts("SKIP no Finder"); return 77; }
        id there = [SBApplication applicationWithBundleIdentifier:@"com.apple.finder"], missing = [SBApplication applicationWithBundleIdentifier:@"org.example.not-there"];
        printf("%s the Finder: %s\n", there ? "ok" : "FAIL", there ? object_getClassName(there) : "nil");
        printf("%s an app that isn't there: %s\n", missing ? "FAIL" : "ok", missing ? object_getClassName(missing) : "nil");
        return !there || missing;
    }
}
