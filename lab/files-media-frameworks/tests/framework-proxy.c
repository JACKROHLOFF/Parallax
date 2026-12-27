// framework-proxy.c: which proxy an address goes through. CFProxySupport.h: CFNetworkCopyProxiesForURL reads the settings it is given; CFNetworkCopyProxiesForAutoConfigurationScript runs the script.
// Each question in a child, so that one that ends the program costs only itself. clang -framework CFNetwork -framework CoreFoundation framework-proxy.c
#include <CFNetwork/CFNetwork.h>
#include <CoreFoundation/CoreFoundation.h>
#include <sys/wait.h>
#include "check.h"
static CFTypeRef first(CFArrayRef list, CFStringRef key) { return list && CFArrayGetCount(list) ? CFDictionaryGetValue(CFArrayGetValueAtIndex(list, 0), key) : NULL; }
static void judge(const char *what, CFArrayRef list, CFStringRef type, CFStringRef host) {
  CFTypeRef t = first(list, kCFProxyTypeKey), h = first(list, kCFProxyHostNameKey); char a[99] = "nothing", b[99] = "nothing";
  if (t) CFStringGetCString(t, a, 99, kCFStringEncodingUTF8); if (h) CFStringGetCString(h, b, 99, kCFStringEncodingUTF8);
  expect(t && CFEqual(t, type) && (host ? h && CFEqual(h, host) : !h), what, "type %s, host %s", a, b);
}
static CFDictionaryRef settings(void) {
  int one = 1, port = 3128; CFNumberRef on = CFNumberCreate(NULL, kCFNumberIntType, &one), at = CFNumberCreate(NULL, kCFNumberIntType, &port); CFStringRef name = CFSTR("local.example"); CFArrayRef not = CFArrayCreate(NULL, (const void **) &name, 1, &kCFTypeArrayCallBacks);
  const void *k[] = { CFSTR("HTTPEnable"), CFSTR("HTTPProxy"), CFSTR("HTTPPort"), CFSTR("ExceptionsList") }, *v[] = { on, CFSTR("proxy.example"), at, not }; return CFDictionaryCreate(NULL, k, v, 4, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks); }
static void ask(int i) {
  CFURLRef far = CFURLCreateWithString(NULL, CFSTR("http://www.example/"), NULL), near = CFURLCreateWithString(NULL, CFSTR("http://local.example/"), NULL); CFErrorRef error = NULL;
  if (i == 0) judge("an address through the proxy", CFNetworkCopyProxiesForURL(far, settings()), kCFProxyTypeHTTP, CFSTR("proxy.example"));
  if (i == 1) judge("an exception goes straight", CFNetworkCopyProxiesForURL(near, settings()), kCFProxyTypeNone, NULL);
  if (i == 2) judge("a script names a proxy", CFNetworkCopyProxiesForAutoConfigurationScript(CFSTR("function FindProxyForURL(url, host) { return 'PROXY script.example:8080'; }"), far, &error), kCFProxyTypeHTTP, CFSTR("script.example"));
  if (i == 3) { CFStreamClientContext c = { 0 }; CFRunLoopSourceRef s = CFNetworkExecuteProxyAutoConfigurationURL(CFURLCreateWithString(NULL, CFSTR("http://127.0.0.1:9/proxy.pac"), NULL), far, NULL, &c); expect(s != NULL, "a script's address gives a source", "NULL"); } // never put on a run loop
}
int main(void) {
  for (int i = 0; i < 4; i++) { fflush(stdout); pid_t child = fork(); if (!child) { ask(i); fflush(stdout); _exit(failed); } int s = 0; waitpid(child, &s, 0);
    if (WIFSIGNALED(s)) { char n[40]; snprintf(n, 40, "question %d comes back", i); expect(0, n, "the program was ended by signal %d", WTERMSIG(s)); } else failed += WEXITSTATUS(s); }
  return finish();
}
