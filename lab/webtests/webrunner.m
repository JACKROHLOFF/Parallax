// CFLAGS: -framework AppKit -framework WebKit
// Runs web tests in a WKWebView and writes down what each one answers. Used by webtests.py, which chooses the tests and compares the
// answers with those that WebKit publishes for macOS.
//
// webrunner ROOT LIST OUT: ROOT is a LayoutTests directory. Each line of LIST is one test:
//   H path         a page that uses testharness.js
//   R path other   two pages that must look the same; "R! path other": that must not. WebKit paints them into a picture, as for printing
//   W path other   the same, "W! path other", too, but photographed in the window: with what the compositor (QuartzCore) does to layers
// Lines on stdout: "TEST path", then "SUB state name<TAB>message" for each part (state 0 is a pass), or "SAME max pixels" or
// "DIFFERS max pixels", and "END ms" or "LOST why". Pictures of pages that differ go to OUT.
//
// The pages come over HTTP from a server in this program: many name their scripts by an absolute path. Under web-platform-tests the
// root is that directory, as for the server of that project; everything else is served from ROOT.
#import <AppKit/AppKit.h>
#import <WebKit/WebKit.h>
#include <arpa/inet.h>
#include <netinet/in.h>
#include <pthread.h>
#include <signal.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>

#define WPT "/imported/w3c/web-platform-tests"
static const char *root;
static int port;

// What a page reports with: the whole answer of testharness.js in one message.
static const char report[] =
	"setup({explicit_timeout: false, output: false});\n"
	"add_completion_callback(function (tests, status) {\n"
	"  window.webkit.messageHandlers.done.postMessage(JSON.stringify({status: status.status, message: String(status.message || ''),\n"
	"    tests: tests.map(t => [t.status, String(t.name), String(t.message || '')])}));\n"
	"});\n";

static const char *typeOf(const char *path) {
	static const char *const types[][2] = {{".html", "text/html"}, {".htm", "text/html"}, {".xhtml", "application/xhtml+xml"}, {".xht", "application/xhtml+xml"},
		{".js", "text/javascript"}, {".mjs", "text/javascript"}, {".css", "text/css"}, {".svg", "image/svg+xml"}, {".png", "image/png"}, {".jpg", "image/jpeg"},
		{".gif", "image/gif"}, {".webp", "image/webp"}, {".json", "application/json"}, {".wasm", "application/wasm"}, {".ttf", "font/ttf"}, {".otf", "font/otf"},
		{".woff", "font/woff"}, {".woff2", "font/woff2"}, {".txt", "text/plain"}, {".xml", "text/xml"}, {".mp4", "video/mp4"}, {".wav", "audio/wav"}, {".mp3", "audio/mpeg"}};
	size_t length = strlen(path);
	for (size_t i = 0; i < sizeof types / sizeof types[0]; i++) {
		size_t n = strlen(types[i][0]);
		if (length > n && strcasecmp(path + length - n, types[i][0]) == 0)
			return types[i][1];
	}
	return "application/octet-stream";
}

static void *serve(void *argument) {
	int s = (int) (intptr_t) argument;
	char request[16384];
	size_t have = 0;
	for (;;) {
		char *end = NULL;
		while (have == 0 || (request[have] = 0, end = strstr(request, "\r\n\r\n")) == NULL) {
			ssize_t n = have < sizeof request - 1 ? read(s, request + have, sizeof request - 1 - have) : 0;
			if (n <= 0) { close(s); return NULL; }
			have += n;
		}
		char path[2048] = "", file[4096];
		sscanf(request, "%*s %2047s", path);
		path[strcspn(path, "?#")] = 0;
		char *to = path;
		for (char *from = path; *from; from++) {
			unsigned value;
			if (*from == '%' && sscanf(from + 1, "%2x", &value) == 1) { *to++ = value; from += 2; } else *to++ = *from;
		}
		*to = 0;
		// a path from the root of LayoutTests first, then one from the root of web-platform-tests
		struct stat st;
		snprintf(file, sizeof file, "%s%s", root, path);
		BOOL harness = strcmp(path, "/resources/testharnessreport.js") == 0, wpt = strncmp(path, "/imported/", 10) != 0;
		if (wpt || stat(file, &st) != 0)
			snprintf(file, sizeof file, "%s%s%s", root, WPT, path);
		if (stat(file, &st) != 0)
			snprintf(file, sizeof file, "%s%s", root, path);
		int fd = strstr(path, "/../") ? -1 : open(file, O_RDONLY);
		BOOL found = harness || (fd >= 0 && fstat(fd, &st) == 0 && S_ISREG(st.st_mode));
		off_t size = harness ? (off_t) strlen(report) : found ? st.st_size : 0;
		char head[512], extra[128] = "";
		int n = snprintf(head, sizeof head, "HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %lld\r\nCache-Control: no-store\r\n%s\r\n",
		                 found ? "200 OK" : "404 Not Found", typeOf(path), (long long) size, extra);
		if (write(s, head, n) != n) size = 0;
		if (harness) write(s, report, size);
		else for (char buffer[65536]; size > 0;) {
			ssize_t got = read(fd, buffer, sizeof buffer);
			if (got <= 0 || write(s, buffer, got) != got) break;
			size -= got;
		}
		if (fd >= 0) close(fd);
		size_t used = end + 4 - request;
		memmove(request, request + used, have - used);
		have -= used;
	}
}

static void *listenForever(void *argument) {
	int l = (int) (intptr_t) argument;
	for (;;) {
		int s = accept(l, NULL, NULL);
		pthread_t t;
		if (s >= 0 && pthread_create(&t, NULL, serve, (void *) (intptr_t) s) == 0)
			pthread_detach(t);
	}
}

// In WebKit's WKPreferencesPrivate.h.
@interface WKPreferences (Features)
+ (NSArray *)_features;
- (void)_setEnabled:(BOOL)value forFeature:(id)feature;
@end
@interface NSObject (Feature)
- (NSString *)key;
@end

@interface Runner : NSObject <WKNavigationDelegate, WKScriptMessageHandler>
@end

@implementation Runner {
	NSWindow *_window;
	WKWebView *_view;
	NSArray<NSString *> *_lines;
	NSUInteger _next, _serial;
	NSArray<NSString *> *_words;
	NSBitmapImageRep *_first;
	NSString *_out;
	NSDate *_began;
	BOOL _second;
}

- (id)initWithList:(NSString *)list out:(NSString *)out {
	if ((self = [super init])) {
		NSString *text = [NSString stringWithContentsOfFile:list encoding:NSUTF8StringEncoding error:NULL];
		_lines = [[[text stringByTrimmingCharactersInSet:[NSCharacterSet newlineCharacterSet]] componentsSeparatedByString:@"\n"] retain];
		_out = [out copy];
		_window = [[NSWindow alloc] initWithContentRect:NSMakeRect(20, 20, 800, 600) styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO];
		[_window setTitle:@"web tests"];
		[_window makeKeyAndOrderFront:nil];
	}
	return self;
}

- (void)makeView {
	[_view setNavigationDelegate:nil];
	[_view removeFromSuperview];
	[_view release];
	WKWebViewConfiguration *configuration = [[[WKWebViewConfiguration alloc] init] autorelease];
	[configuration setWebsiteDataStore:[WKWebsiteDataStore nonPersistentDataStore]];
	// WebKit's own test program also switches on the features that it calls testable or better. In this version nine of them are off by
	// default, none about drawing, and with them no page answered here; so everything stays as an application gets it. One exception:
	// the property backdrop-filter is on in every WebKit that is built for macOS 15 or newer (PlatformHave.h); Darling's is built for 14.
	for (id feature in [WKPreferences _features])
		if ([[feature key] isEqual:@"CSSUnprefixedBackdropFilterEnabled"])
			[[configuration preferences] _setEnabled:YES forFeature:feature];
	[[configuration userContentController] addScriptMessageHandler:self name:@"done"];
	_view = [[WKWebView alloc] initWithFrame:[[_window contentView] bounds] configuration:configuration];
	[_view setNavigationDelegate:self];
	[[_window contentView] addSubview:_view];
}

- (void)open:(NSString *)path {
	NSUInteger serial = ++_serial;
	NSString *from = [path hasPrefix:@"imported/w3c/web-platform-tests/"] ? [path substringFromIndex:strlen(WPT)] : path;
	[_view loadRequest:[NSURLRequest requestWithURL:[NSURL URLWithString:[NSString stringWithFormat:@"http://localhost:%d/%@", port, from]]]];
	dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 12 * NSEC_PER_SEC), dispatch_get_main_queue(), ^{
		if (serial == _serial)
			[self lost:@"no answer after 12 s"];
	});
}

- (void)start {
	if (_next >= [_lines count] || [_lines[_next] length] == 0) {
		printf("ALL DONE\n");
		fflush(stdout);
		exit(0);
	}
	[_words release];
	_words = [[_lines[_next++] componentsSeparatedByString:@" "] retain];
	[_first release];
	_first = nil;
	_second = NO;
	printf("TEST %s\n", [_words[1] UTF8String]);
	fflush(stdout);
	[_began release];
	_began = [NSDate new];
	if (_view == nil)
		[self makeView];
	[self open:_words[1]];
}

- (void)finish:(NSString *)line {
	_serial++;
	printf("%s\n", [line UTF8String]);
	fflush(stdout);
	dispatch_async(dispatch_get_main_queue(), ^{ [self start]; });
}

- (void)end { [self finish:[NSString stringWithFormat:@"END %.0f", -[_began timeIntervalSinceNow] * 1000]]; }

// The page may be stuck: the next one gets a view, and a process, of its own.
- (void)lost:(NSString *)why {
	[self makeView];
	[self finish:[@"LOST " stringByAppendingString:why]];
}

- (void)userContentController:(WKUserContentController *)controller didReceiveScriptMessage:(WKScriptMessage *)message {
	if (![_words[0] isEqual:@"H"])
		return;
	NSDictionary *all = [NSJSONSerialization JSONObjectWithData:[[message body] dataUsingEncoding:NSUTF8StringEncoding] options:0 error:NULL];
	NSCharacterSet *breaks = [NSCharacterSet characterSetWithCharactersInString:@"\n\r\t"];
	NSString *(^flat)(NSString *) = ^(NSString *s) { return [[s componentsSeparatedByCharactersInSet:breaks] componentsJoinedByString:@" "]; };
	if ([all[@"status"] intValue] != 0)
		printf("HARNESS %d %s\n", [all[@"status"] intValue], [flat(all[@"message"]) UTF8String]);
	for (NSArray *t in all[@"tests"])
		printf("SUB %d %s\t%s\n", [t[0] intValue], [flat(t[1]) UTF8String], [flat(t[2]) UTF8String]);
	[self end];
}

- (void)webView:(WKWebView *)view didFinishNavigation:(WKNavigation *)navigation {
	if ([_words[0] isEqual:@"H"])
		return;
	[self waitForPicture:_serial];
}

- (void)waitForPicture:(NSUInteger)serial {
	NSString *ready = @"(function () { var e = document.documentElement; if (!e || e.classList && (e.classList.contains('reftest-wait') || e.classList.contains('ref-test-wait'))) return 0;"
	                   " if (document.fonts && document.fonts.status != 'loaded') return 0; if (!window.__asked) { window.__asked = 1; requestAnimationFrame(function () { requestAnimationFrame(function () { window.__asked = 2; }); }); }"
	                   " return window.__asked == 2 ? 1 : 0; })()";
	[_view evaluateJavaScript:ready completionHandler:^(id answer, NSError *error) {
		if (serial != _serial)
			return;
		if ([answer intValue] == 1)
			[self takePicture:serial];
		else
			dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 10 * NSEC_PER_MSEC), dispatch_get_main_queue(), ^{ if (serial == _serial) [self waitForPicture:serial]; });
	}];
}

// The window's pixels, taken from outside of Darling by web_run.py when they have come to rest.
- (void)takePhoto:(NSUInteger)serial {
	NSString *name = [NSString stringWithFormat:@"photo%lu", (unsigned long) serial], *at = [_out stringByAppendingPathComponent:name];
	[name writeToFile:[_out stringByAppendingPathComponent:@"wanted"] atomically:YES encoding:NSUTF8StringEncoding error:NULL];
	[self waitForPhoto:at of:serial];
}

- (void)waitForPhoto:(NSString *)at of:(NSUInteger)serial {
	NSData *data = [NSData dataWithContentsOfFile:at];
	if (data == nil) {
		dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 10 * NSEC_PER_MSEC), dispatch_get_main_queue(), ^{ if (serial == _serial) [self waitForPhoto:at of:serial]; });
		return;
	}
	unlink([at fileSystemRepresentation]);
	const uint32_t *size = [data bytes];
	if ([data length] < 8 || [data length] < 8 + (size_t) size[0] * size[1] * 3) {
		[self lost:@"no photo of the window"];
		return;
	}
	NSInteger w = size[0], h = size[1];
	const unsigned char *from = (const unsigned char *) (size + 2);
	NSBitmapImageRep *rep = [[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:w pixelsHigh:h bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:w * 4 bitsPerPixel:32] autorelease];
	unsigned char *to = [rep bitmapData];
	for (NSInteger i = 0; i < w * h; i++)
		memcpy(to + 4 * i, from + 3 * i, 3), to[4 * i + 3] = 255;
	[self gotPicture:rep];
}

- (void)takePicture:(NSUInteger)serial {
	if ([_words[0] hasPrefix:@"W"]) {
		dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 60 * NSEC_PER_MSEC), dispatch_get_main_queue(), ^{ if (serial == _serial) [self takePhoto:serial]; });
		return;
	}
	[_view takeSnapshotWithConfiguration:nil completionHandler:^(NSImage *image, NSError *error) {
		if (serial != _serial)
			return;
		CGImageRef picture = [image CGImageForProposedRect:NULL context:nil hints:nil];
		if (picture == NULL) {
			[self lost:[NSString stringWithFormat:@"no picture: %@", [error localizedDescription]]];
			return;
		}
		size_t w = CGImageGetWidth(picture), h = CGImageGetHeight(picture);
		NSBitmapImageRep *rep = [[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:w pixelsHigh:h bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:w * 4 bitsPerPixel:32] autorelease];
		CGContextRef context = [[NSGraphicsContext graphicsContextWithBitmapImageRep:rep] CGContext];
		CGContextDrawImage(context, CGRectMake(0, 0, w, h), picture);
		[self gotPicture:rep];
	}];
}

- (void)gotPicture:(NSBitmapImageRep *)rep {
	if (!_second) {
		_first = [rep retain];
		_second = YES;
		[self open:_words[2]];
		return;
	}
	int most = 0;
	long pixels = 0;
	const unsigned char *a = [_first bitmapData], *b = [rep bitmapData];
	long count = [rep pixelsWide] * [rep pixelsHigh], one = [_first pixelsWide] * [_first pixelsHigh];
	// a page without anything on it proves little
	BOOL plain = YES;
	for (long i = 0; i < one && plain; i++)
		plain = memcmp(a, a + i * 4, 4) == 0;
	for (long i = 0; i < MIN(count, one); i++) {
		int here = 0;
		for (int c = 0; c < 4; c++)
			here = MAX(here, abs(a[i * 4 + c] - b[i * 4 + c]));
		most = MAX(most, here);
		pixels += here != 0;
	}
	if (count != one)
		most = 255, pixels = labs(count - one);
	printf("%s %d %ld%s\n", pixels ? "DIFFERS" : "SAME", most, pixels, plain ? " plain" : "");
	if (_out && (pixels != 0) != [_words[0] hasSuffix:@"!"]) {
		NSString *name = [[_words[1] stringByReplacingOccurrencesOfString:@"/" withString:@"+"] stringByDeletingPathExtension];
		[[_first representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:[_out stringByAppendingFormat:@"/%@.png", name] atomically:NO];
		[[rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:[_out stringByAppendingFormat:@"/%@-ref.png", name] atomically:NO];
	}
	[self end];
}

- (void)webView:(WKWebView *)view didFailProvisionalNavigation:(WKNavigation *)navigation withError:(NSError *)error {
	[self lost:[@"not loaded: " stringByAppendingString:[error localizedDescription]]];
}

- (void)webViewWebContentProcessDidTerminate:(WKWebView *)view { [self lost:@"the page's process ended"]; }
@end

int main(int argc, char **argv) {
	@autoreleasepool {
		if (argc < 3)
			return 2;
		signal(SIGPIPE, SIG_IGN);
		root = argv[1];
		int l = socket(AF_INET, SOCK_STREAM, 0);
		struct sockaddr_in address = {.sin_family = AF_INET, .sin_addr.s_addr = htonl(INADDR_LOOPBACK)};
		socklen_t length = sizeof address;
		if (bind(l, (struct sockaddr *) &address, sizeof address) != 0 || listen(l, 64) != 0 || getsockname(l, (struct sockaddr *) &address, &length) != 0) {
			perror("server");
			return 1;
		}
		port = ntohs(address.sin_port);
		pthread_t t;
		pthread_create(&t, NULL, listenForever, (void *) (intptr_t) l);
		[NSApplication sharedApplication];
		[NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
		Runner *runner = [[Runner alloc] initWithList:@(argv[2]) out:argc > 3 ? @(argv[3]) : nil];
		[NSApp activateIgnoringOtherApps:YES];
		dispatch_async(dispatch_get_main_queue(), ^{ [runner start]; });
		[NSApp run];
	}
	return 0;
}
