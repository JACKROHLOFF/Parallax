// build: -framework Foundation -framework AppKit
#import <Foundation/Foundation.h>
#include <sys/sysctl.h>
#include <sys/utsname.h>
int main(void) { char v[64] = "", c[64] = ""; size_t n = 64, m = 64; int on = -1; size_t k = 4; sysctlbyname("kern.osproductversion", v, &n, 0, 0); sysctlbyname("kern.osproductversioncompat", c, &m, 0, 0); sysctlbyname("kern.system_version_compat", &on, &k, 0, 0); struct utsname u; uname(&u);
	NSOperatingSystemVersion o = NSProcessInfo.processInfo.operatingSystemVersion; NSDictionary *d = [NSDictionary dictionaryWithContentsOfFile:@"/System/Library/CoreServices/SystemVersion.plist"];
	printf("sysctl %s compat %s on %d  NSProcessInfo %ld.%ld.%ld  file %s  uname %s  @available(26) %d\n", v, c, on, (long)o.majorVersion, (long)o.minorVersion, (long)o.patchVersion, [d[@"ProductVersion"] UTF8String], u.release, __builtin_available(macOS 26, *)); }
