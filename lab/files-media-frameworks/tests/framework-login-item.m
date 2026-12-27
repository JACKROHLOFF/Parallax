// framework-login-item.m: "Open at login" of an app. Apple's page on SMAppService: mainAppService, registerAndReturnError:, status. It CHANGES the login items of who runs it (and takes the change back),
// so it only does so with the word "really"; meant for a test Mac folder. It must run from inside an app bundle, which it makes for itself. clang -framework ServiceManagement -framework Foundation framework-login-item.m
#import <ServiceManagement/ServiceManagement.h>
#import <ServiceManagement/SMAppService.h>
#include "check.h"
int main(int argc, char **argv) { @autoreleasepool {
  if (argc < 2 || strcmp(argv[1], "really")) { printf("SKIP: say \"really\" to change the login items\n"); return 77; }
  if (![[NSBundle mainBundle] bundleIdentifier]) {
    NSString *app = [scratch() stringByAppendingPathComponent: @"Login Test.app/Contents"], *inside = [app stringByAppendingPathComponent: @"MacOS/login-test"]; NSFileManager *files = [NSFileManager defaultManager];
    [files createDirectoryAtPath: [app stringByAppendingPathComponent: @"MacOS"] withIntermediateDirectories: YES attributes: nil error: NULL]; [files copyItemAtPath: [[NSBundle mainBundle] executablePath] toPath: inside error: NULL];
    [[NSDictionary dictionaryWithObjectsAndKeys: @"org.ourdesktop.login-test", @"CFBundleIdentifier", @"login-test", @"CFBundleExecutable", @"APPL", @"CFBundlePackageType", @"Login Test", @"CFBundleName", nil] writeToFile: [app stringByAppendingPathComponent: @"Info.plist"] atomically: YES];
    fflush(stdout); execl([inside fileSystemRepresentation], "login-test", "really", NULL); perror("execl"); return 2;
  }
  SMAppService *me = [SMAppService mainAppService]; NSError *error = nil; printf("note status before: %ld\n", (long) [me status]);
  BOOL on = [me registerAndReturnError: &error]; expect(on, "the app opens at login", "NO, %s", [[error description] UTF8String]); expect([me status] == 1 /* enabled */ || [me status] == 2 /* the user has to allow it */, "and says so", "status %ld, expected 1 or 2", (long) [me status]);
  if (on) { expect([me unregisterAndReturnError: &error], "taken back", "%s", [[error description] UTF8String]); expect([me status] != 1, "and says that too", "still 1"); }
  return finish();
} }
