// clang -fno-objc-arc -framework Foundation -framework AVFoundation -framework CoreMedia media-loading.m -o /tmp/m && /tmp/m > media-loading.macos
// What AVFoundation says about files it can't read and about the tags of a plain sound file. Darling's codes (AVURLAsset.m) and key spaces (AVMetadataItem.m) are guesses until this has run.
// It only writes into the temporary folder and makes no sound.
#import <AVFoundation/AVFoundation.h>
#import <Foundation/Foundation.h>

static void put(NSMutableData *d, const char *tag, NSData *body) {
	uint32_t n = (uint32_t) body.length;
	[d appendBytes: tag length: 4]; [d appendBytes: &n length: 4]; [d appendData: body]; if (n & 1) [d appendBytes: "" length: 1];
}

static NSData *sound(void) { // a quarter of a second of silence, 8000 Hz, 16 bits, one channel, with a title and an artist
	struct __attribute__((packed)) { uint16_t kind, channels; uint32_t rate, bytes; uint16_t block, bits; } format = {1, 1, 8000, 16000, 2, 16};
	NSMutableData *in = [NSMutableData dataWithBytes: "WAVE" length: 4], *list = [NSMutableData dataWithBytes: "INFO" length: 4], *out = [NSMutableData data];
	put(list, "INAM", [NSData dataWithBytes: "A title" length: 8]); put(list, "IART", [NSData dataWithBytes: "An artist" length: 10]);
	put(in, "fmt ", [NSData dataWithBytes: &format length: sizeof(format)]); put(in, "LIST", list); put(in, "data", [NSMutableData dataWithLength: 4000]);
	put(out, "RIFF", in); return out;
}

static void ask(NSString *what, NSURL *url) {
	AVURLAsset *asset = [AVURLAsset URLAssetWithURL: url options: nil];
	NSArray *keys = @[ @"tracks", @"duration", @"playable", @"readable", @"exportable", @"hasProtectedContent", @"commonMetadata", @"metadata", @"availableMetadataFormats" ];
	dispatch_semaphore_t done = dispatch_semaphore_create(0);
	[asset loadValuesAsynchronouslyForKeys: keys completionHandler: ^{ dispatch_semaphore_signal(done); }];
	if (dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 20 * NSEC_PER_SEC))) printf("%s: no answer within 20 seconds\n", what.UTF8String);
	for (NSString *key in keys) {
		NSError *e = nil; AVKeyValueStatus s = [asset statusOfValueForKey: key error: &e]; NSError *under = e.userInfo[NSUnderlyingErrorKey];
		printf("%s: %s: status %ld, error %s %ld, under it %s %ld, keys %s\n", what.UTF8String, key.UTF8String, (long) s, e.domain.UTF8String ?: "-", (long) e.code, under.domain.UTF8String ?: "-", (long) under.code,
				[[[e.userInfo.allKeys sortedArrayUsingSelector: @selector(compare:)] componentsJoinedByString: @","] UTF8String] ?: "-");
	}
	printf("%s: duration %lld/%d flags %u, tracks %lu, playable %d, readable %d\n", what.UTF8String, asset.duration.value, asset.duration.timescale, asset.duration.flags, (unsigned long) asset.tracks.count, asset.playable, asset.readable);
	for (AVMetadataItem *i in asset.commonMetadata)
		printf("%s: common: identifier %s, commonKey %s, key %s (%s), keySpace %s, value %s (%s), stringValue %s, language %s\n", what.UTF8String, i.identifier.UTF8String ?: "-", i.commonKey.UTF8String ?: "-", [[(id) i.key description] UTF8String] ?: "-",
				object_getClassName((id) i.key), i.keySpace.UTF8String ?: "-", [[(id) i.value description] UTF8String] ?: "-", object_getClassName((id) i.value), i.stringValue.UTF8String ?: "-", i.extendedLanguageTag.UTF8String ?: "-");
	for (NSString *f in asset.availableMetadataFormats) printf("%s: format %s: %lu items\n", what.UTF8String, f.UTF8String, (unsigned long) [asset metadataForFormat: f].count);
}

int main(void) {
	@autoreleasepool {
		NSString *folder = [NSTemporaryDirectory() stringByAppendingPathComponent: [[NSUUID UUID] UUIDString]];
		[NSFileManager.defaultManager createDirectoryAtPath: folder withIntermediateDirectories: YES attributes: nil error: NULL];
		NSURL *(^at)(NSString *) = ^(NSString *n) { return [NSURL fileURLWithPath: [folder stringByAppendingPathComponent: n]]; };
		[sound() writeToURL: at(@"sound.wav") atomically: YES];
		[[@"no media at all" dataUsingEncoding: NSUTF8StringEncoding] writeToURL: at(@"text.mp4") atomically: YES];
		[[@"no media at all" dataUsingEncoding: NSUTF8StringEncoding] writeToURL: at(@"text.txt") atomically: YES];
		[[NSData data] writeToURL: at(@"empty.mp4") atomically: YES];
		[[sound() subdataWithRange: NSMakeRange(0, 30)] writeToURL: at(@"cut.wav") atomically: YES];
		for (NSString *n in @[ @"sound.wav", @"text.mp4", @"text.txt", @"empty.mp4", @"cut.wav", @"missing.mp4" ]) ask(n, at(n));
		[NSFileManager.defaultManager removeItemAtPath: folder error: NULL];
	}
	return 0;
}
