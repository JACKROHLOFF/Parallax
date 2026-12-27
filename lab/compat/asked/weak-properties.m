// Which properties that macOS's headers declare weak answer nil once their object is gone. Written by compat/shape/weak.py's program over the SDK's headers. clang -framework Foundation
#import <Foundation/Foundation.h>
// survive.h: a question program that outlives its questions. Each question has a number; one that crashes, hangs or raises where nobody catches is told as such, and the program starts itself again behind it. (Forking for each question
// doesn't do once AppKit runs.) Use: int main(int argc, char **argv) { SURVIVE(argc, argv, 5 /* seconds for each */); ... once per question: if (ASK("its name")) { printf(...); } ... }
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static int survive_from, survive_now, survive_seconds; static char survive_name[300], *survive_program;
static void survive_next(int s)
{
    char line[400], from[20]; int n = snprintf(line, sizeof line, "%s: %s\n", survive_name, s == SIGALRM ? "HANGS" : s == SIGABRT ? "ABORTS" : "CRASHES"); write(1, line, n);
    snprintf(from, sizeof from, "%d", survive_now); sigset_t none; sigemptyset(&none); sigprocmask(SIG_SETMASK, &none, NULL); alarm(0);
    for (int i = 1; i < 32; i++) signal(i, SIG_DFL);
    for (int i = 3; i < 256; i++) close(i);
    execl(survive_program, survive_program, "--from", from, NULL); _exit(99);
}
static int survive_ask(const char *name) { if (survive_now++ < survive_from) return 0; snprintf(survive_name, sizeof survive_name, "%s", name); fflush(stdout); alarm(survive_seconds); return 1; }
static void survive_begin(int argc, char **argv, int seconds)
{
    char path[1024]; survive_program = strdup(realpath(argv[0], path) ?: argv[0]); survive_seconds = seconds; setvbuf(stdout, NULL, _IOLBF, 0);
    if (argc > 2 && !strcmp(argv[1], "--from")) survive_from = atoi(argv[2]);
    int all[] = {SIGSEGV, SIGBUS, SIGABRT, SIGILL, SIGTRAP, SIGFPE, SIGSYS, SIGALRM};
    for (int i = 0; i < 8; i++) { struct sigaction a = {0}; a.sa_handler = survive_next; a.sa_flags = SA_NODEFER; sigaction(all[i], &a, NULL); }
}
#define SURVIVE(argc, argv, seconds) survive_begin(argc, argv, seconds)
#define ASK(name) survive_ask(name)
#define SURVIVED() (survive_from > 0)
#include <dlfcn.h>
#include <objc/message.h>
#include <objc/runtime.h>
#include <stdio.h>

static int gone;
@interface WeakProbeObject : NSObject
@end
@implementation WeakProbeObject
- (void)dealloc { gone = 1; [super dealloc]; }
- (NSMethodSignature *)methodSignatureForSelector:(SEL)s { return [super methodSignatureForSelector:s] ?: [NSMethodSignature signatureWithObjCTypes:"@@:"]; }
- (void)forwardInvocation:(NSInvocation *)i { void *none = 0; if ([[i methodSignature] methodReturnLength] == sizeof none) [i setReturnValue:&none]; }
@end

static const char *look(Class c, SEL set, SEL get) {
    if (!c) return "no class";
    if (!class_getInstanceMethod(c, set) || !class_getInstanceMethod(c, get)) return "no setter";
    id it = nil;
    @try { it = [[c alloc] init]; } @catch (id e) { return "not made"; }
    if (!it) return "not made";
    const char *said = "weak";
    void *address = NULL, *after = NULL;
    gone = 0;
    @try {
        @autoreleasepool {
            WeakProbeObject *o = [WeakProbeObject new];
            address = o;
            ((void (*)(id, SEL, id))objc_msgSend)(it, set, o);
            if ((void *)((id (*)(id, SEL))objc_msgSend)(it, get) != address) said = "forgets";
            [o release];
        }
        if (!gone) return "KEEPS";
        after = (void *)((id (*)(id, SEL))objc_msgSend)(it, get);
    } @catch (id e) { return "raises"; }
    return after == address ? "DANGLING" : said;
}

static const struct { const char *c, *set, *get; } all[] = {
    {"AVAudioPlayer", "setDelegate:", "delegate"},
    {"AVAudioRecorder", "setDelegate:", "delegate"},
    {"AVSpeechSynthesizer", "setDelegate:", "delegate"},
    {"AVAssetReaderOutputCaptionAdaptor", "setValidationDelegate:", "validationDelegate"},
    {"AVCapturePhotoOutputReadinessCoordinator", "setDelegate:", "delegate"},
    {"AVPlayerInterstitialEvent", "setPrimaryItem:", "primaryItem"},
    {"AVPlayerPlaybackCoordinator", "setDelegate:", "delegate"},
    {"AVCaptureView", "setDelegate:", "delegate"},
    {"AVLegibleMediaOptionsMenuController", "setDelegate:", "delegate"},
    {"AVPictureInPictureController", "setDelegate:", "delegate"},
    {"AVPlayerView", "setDelegate:", "delegate"},
    {"AVPlayerView", "setPictureInPictureDelegate:", "pictureInPictureDelegate"},
    {"AVRoutePickerView", "setDelegate:", "delegate"},
    {"NSAccessibilityCustomAction", "setTarget:", "target"},
    {"NSAccessibilityCustomRotor", "setItemLoadingDelegate:", "itemLoadingDelegate"},
    {"NSAccessibilityCustomRotor", "setItemSearchDelegate:", "itemSearchDelegate"},
    {"NSActionCell", "setTarget:", "target"},
    {"NSAlert", "setDelegate:", "delegate"},
    {"NSAnimation", "setDelegate:", "delegate"},
    {"NSApplication", "setDelegate:", "delegate"},
    {"NSBrowser", "setDelegate:", "delegate"},
    {"NSButtonTouchBarItem", "setTarget:", "target"},
    {"NSCandidateListTouchBarItem", "setClient:", "client"},
    {"NSCandidateListTouchBarItem", "setDelegate:", "delegate"},
    {"NSCell", "setTarget:", "target"},
    {"NSCollectionView", "setDataSource:", "dataSource"},
    {"NSCollectionView", "setDelegate:", "delegate"},
    {"NSCollectionView", "setPrefetchDataSource:", "prefetchDataSource"},
    {"NSCollectionViewItem", "setImageView:", "imageView"},
    {"NSCollectionViewItem", "setTextField:", "textField"},
    {"NSColorPickerTouchBarItem", "setTarget:", "target"},
    {"NSColorWell", "setPulldownTarget:", "pulldownTarget"},
    {"NSComboBox", "setDelegate:", "delegate"},
    {"NSControl", "setTarget:", "target"},
    {"NSDatePicker", "setDelegate:", "delegate"},
    {"NSDatePickerCell", "setDelegate:", "delegate"},
    {"NSFilePromiseProvider", "setDelegate:", "delegate"},
    {"NSFontManager", "setTarget:", "target"},
    {"NSGestureRecognizer", "setDelegate:", "delegate"},
    {"NSGestureRecognizer", "setTarget:", "target"},
    {"NSImage", "setDelegate:", "delegate"},
    {"NSLayoutGuide", "setOwningView:", "owningView"},
    {"NSLayoutManager", "setDelegate:", "delegate"},
    {"NSMatrix", "setDelegate:", "delegate"},
    {"NSMenu", "setDelegate:", "delegate"},
    {"NSMenuItem", "setTarget:", "target"},
    {"NSNibConnector", "setDestination:", "destination"},
    {"NSNibConnector", "setSource:", "source"},
    {"NSOpenGLContext", "setView:", "view"},
    {"NSOpenGLLayer", "setView:", "view"},
    {"NSOutlineView", "setDataSource:", "dataSource"},
    {"NSOutlineView", "setDelegate:", "delegate"},
    {"NSPageController", "setDelegate:", "delegate"},
    {"NSPathCell", "setDelegate:", "delegate"},
    {"NSPathControl", "setDelegate:", "delegate"},
    {"NSPickerTouchBarItem", "setTarget:", "target"},
    {"NSPopover", "setDelegate:", "delegate"},
    {"NSRefreshController", "setTarget:", "target"},
    {"NSRuleEditor", "setDelegate:", "delegate"},
    {"NSRulerView", "setClientView:", "clientView"},
    {"NSRulerView", "setScrollView:", "scrollView"},
    {"NSSavePanel", "setDelegate:", "delegate"},
    {"NSScrubber", "setDataSource:", "dataSource"},
    {"NSScrubber", "setDelegate:", "delegate"},
    {"NSSearchField", "setDelegate:", "delegate"},
    {"NSSharingService", "setDelegate:", "delegate"},
    {"NSSharingServicePicker", "setDelegate:", "delegate"},
    {"NSSharingServicePickerToolbarItem", "setDelegate:", "delegate"},
    {"NSSharingServicePickerTouchBarItem", "setDelegate:", "delegate"},
    {"NSSliderTouchBarItem", "setTarget:", "target"},
    {"NSSound", "setDelegate:", "delegate"},
    {"NSSpeechRecognizer", "setDelegate:", "delegate"},
    {"NSSpeechSynthesizer", "setDelegate:", "delegate"},
    {"NSSplitView", "setDelegate:", "delegate"},
    {"NSStackView", "setDelegate:", "delegate"},
    {"NSStatusItem", "setExpandedInterfaceDelegate:", "expandedInterfaceDelegate"},
    {"NSStatusItem", "setTarget:", "target"},
    {"NSStepperTouchBarItem", "setTarget:", "target"},
    {"NSTabView", "setDelegate:", "delegate"},
    {"NSTabViewItem", "setInitialFirstResponder:", "initialFirstResponder"},
    {"NSTableColumn", "setTableView:", "tableView"},
    {"NSTableHeaderView", "setTableView:", "tableView"},
    {"NSTableView", "setDataSource:", "dataSource"},
    {"NSTableView", "setDelegate:", "delegate"},
    {"NSTableView", "setHighlightedTableColumn:", "highlightedTableColumn"},
    {"NSTextContainer", "setTextView:", "textView"},
    {"NSTextContentManager", "setDelegate:", "delegate"},
    {"NSTextContentStorage", "setDelegate:", "delegate"},
    {"NSTextElement", "setTextContentManager:", "textContentManager"},
    {"NSTextField", "setDelegate:", "delegate"},
    {"NSTextLayoutManager", "setDelegate:", "delegate"},
    {"NSTextSelectionManager", "setDelegate:", "delegate"},
    {"NSTextSelectionManager", "setTextSelectionDataSource:", "textSelectionDataSource"},
    {"NSTextStorage", "setDelegate:", "delegate"},
    {"NSTextView", "setDelegate:", "delegate"},
    {"NSTextViewportLayoutController", "setDelegate:", "delegate"},
    {"NSTokenField", "setDelegate:", "delegate"},
    {"NSTokenFieldCell", "setDelegate:", "delegate"},
    {"NSToolbar", "setDelegate:", "delegate"},
    {"NSToolbarItem", "setTarget:", "target"},
    {"NSTouchBar", "setDelegate:", "delegate"},
    {"NSWindow", "setAppearanceSource:", "appearanceSource"},
    {"NSWindow", "setDelegate:", "delegate"},
    {"NSWindow", "setInitialFirstResponder:", "initialFirstResponder"},
    {"NSWindow", "setParentWindow:", "parentWindow"},
    {"NSWindow", "setWindowController:", "windowController"},
    {"NSWindowTabGroup", "setSelectedWindow:", "selectedWindow"},
    {"NSWritingToolsCoordinator", "setDecorationContainerView:", "decorationContainerView"},
    {"NSWritingToolsCoordinator", "setEffectContainerView:", "effectContainerView"},
    {"AVB17221Entity", "setEntityDiscovery:", "entityDiscovery"},
    {"AVB17221EntityDiscovery", "setDiscoveryDelegate:", "discoveryDelegate"},
    {"ASAccountAuthenticationModificationController", "setDelegate:", "delegate"},
    {"ASAccountAuthenticationModificationController", "setPresentationContextProvider:", "presentationContextProvider"},
    {"ASAuthorizationController", "setDelegate:", "delegate"},
    {"ASAuthorizationController", "setPresentationContextProvider:", "presentationContextProvider"},
    {"ASWebAuthenticationSessionRequest", "setDelegate:", "delegate"},
    {"AEAssessmentSession", "setDelegate:", "delegate"},
    {"AMWorkflowController", "setDelegate:", "delegate"},
    {"AMWorkflowView", "setWorkflowController:", "workflowController"},
    {"BAAssetPackManager", "setDelegate:", "delegate"},
    {"BEAccessibilityRemoteHostElement", "setAccessibilityContainer:", "accessibilityContainer"},
    {"BEScrollView", "setDelegate:", "delegate"},
    {"BETextInteraction", "setContextMenuInteractionDelegate:", "contextMenuInteractionDelegate"},
    {"BETextInteraction", "setDelegate:", "delegate"},
    {"CXCallDirectoryExtensionContext", "setDelegate:", "delegate"},
    {"CLSDataStore", "setDelegate:", "delegate"},
    {"CKSyncEngineConfiguration", "setDelegate:", "delegate"},
    {"CNContactPicker", "setDelegate:", "delegate"},
    {"CBCentralManager", "setDelegate:", "delegate"},
    {"CBPeripheral", "setDelegate:", "delegate"},
    {"CBPeripheralManager", "setDelegate:", "delegate"},
    {"CLLocationManager", "setDelegate:", "delegate"},
    {"CMFallDetectionManager", "setDelegate:", "delegate"},
    {"CMHeadphoneMotionManager", "setDelegate:", "delegate"},
    {"CMWaterSubmersionManager", "setDelegate:", "delegate"},
    {"CSSearchableIndex", "setIndexDelegate:", "indexDelegate"},
    {"CTQuickSwitchManager", "setDelegate:", "delegate"},
    {"CWWiFiClient", "setDelegate:", "delegate"},
    {"TKSmartCardUserInteraction", "setDelegate:", "delegate"},
    {"TKToken", "setDelegate:", "delegate"},
    {"TKTokenDriver", "setDelegate:", "delegate"},
    {"TKTokenSession", "setDelegate:", "delegate"},
    {"EXHostViewController", "setDelegate:", "delegate"},
    {"EAWiFiUnconfiguredAccessoryBrowser", "setDelegate:", "delegate"},
    {"NSUserActivity", "setDelegate:", "delegate"},
    {"NSXPCListener", "setDelegate:", "delegate"},
    {"GKAccessPoint", "setParentWindow:", "parentWindow"},
    {"GKAchievementViewController", "setAchievementDelegate:", "achievementDelegate"},
    {"GKChallengesViewController", "setChallengeDelegate:", "challengeDelegate"},
    {"GKDialogController", "setParentWindow:", "parentWindow"},
    {"GKGameCenterViewController", "setGameCenterDelegate:", "gameCenterDelegate"},
    {"GKGameSessionSharingViewController", "setDelegate:", "delegate"},
    {"GKLeaderboardViewController", "setLeaderboardDelegate:", "leaderboardDelegate"},
    {"GKMatch", "setDelegate:", "delegate"},
    {"GKMatchmakerViewController", "setMatchmakerDelegate:", "matchmakerDelegate"},
    {"GKTurnBasedMatchmakerViewController", "setTurnBasedMatchmakerDelegate:", "turnBasedMatchmakerDelegate"},
    {"GKAgent", "setDelegate:", "delegate"},
    {"SCNNode", "setEntity:", "entity"},
    {"SKNode", "setEntity:", "entity"},
    {"HKLiveWorkoutBuilder", "setDelegate:", "delegate"},
    {"HKWorkoutSession", "setDelegate:", "delegate"},
    {"IOBluetoothDevicePair", "setDelegate:", "delegate"},
    {"IOBluetoothHostController", "setDelegate:", "delegate"},
    {"INUIAddVoiceShortcutButton", "setDelegate:", "delegate"},
    {"INUIAddVoiceShortcutViewController", "setDelegate:", "delegate"},
    {"INUIEditVoiceShortcutViewController", "setDelegate:", "delegate"},
    {"MKCompassButton", "setMapView:", "mapView"},
    {"MKLocalSearchCompleter", "setDelegate:", "delegate"},
    {"MKLookAroundViewController", "setDelegate:", "delegate"},
    {"MKMapItemDetailViewController", "setDelegate:", "delegate"},
    {"MKMapView", "setDelegate:", "delegate"},
    {"MKPitchControl", "setMapView:", "mapView"},
    {"MKZoomControl", "setMapView:", "mapView"},
    {"MPMediaPickerController", "setDelegate:", "delegate"},
    {"MPNowPlayingSession", "setDelegate:", "delegate"},
    {"MPPlayableContentManager", "setDataSource:", "dataSource"},
    {"MPPlayableContentManager", "setDelegate:", "delegate"},
    {"MTKView", "setDelegate:", "delegate"},
    {"MDLObject", "setParent:", "parent"},
    {"MDLRelativeAssetResolver", "setAsset:", "asset"},
    {"MCAdvertiserAssistant", "setDelegate:", "delegate"},
    {"MCBrowserViewController", "setDelegate:", "delegate"},
    {"MCNearbyServiceAdvertiser", "setDelegate:", "delegate"},
    {"MCNearbyServiceBrowser", "setDelegate:", "delegate"},
    {"MCSession", "setDelegate:", "delegate"},
    {"NISession", "setDelegate:", "delegate"},
    {"NEAppPushManager", "setDelegate:", "delegate"},
    {"NCWidgetListViewController", "setDelegate:", "delegate"},
    {"NCWidgetSearchViewController", "setDelegate:", "delegate"},
    {"PDFAnnotation", "setPage:", "page"},
    {"PDFDocument", "setDelegate:", "delegate"},
    {"PDFThumbnailView", "setPDFView:", "PDFView"},
    {"PDFView", "set16_0:", "16_0"},
    {"PDFView", "setDelegate:", "delegate"},
    {"PHASEGeneratorNodeDefinition", "setGroup:", "group"},
    {"PKAddPassesViewController", "setDelegate:", "delegate"},
    {"PKAddPaymentPassViewController", "setDelegate:", "delegate"},
    {"PKAddSecureElementPassViewController", "setDelegate:", "delegate"},
    {"PKPaymentAuthorizationController", "setDelegate:", "delegate"},
    {"PKPaymentAuthorizationViewController", "setDelegate:", "delegate"},
    {"PKShareSecureElementPassViewController", "setDelegate:", "delegate"},
    {"PHLivePhotoView", "setDelegate:", "delegate"},
    {"PHPickerViewController", "setDelegate:", "delegate"},
    {"PHSharedAlbumCreationViewController", "setDelegate:", "delegate"},
    {"PHSharedAlbumCustomizationViewController", "setDelegate:", "delegate"},
    {"PHSharedAlbumPostingViewController", "setDelegate:", "delegate"},
    {"PKPushRegistry", "setDelegate:", "delegate"},
    {"CALayer", "setDelegate:", "delegate"},
    {"CAMetalDisplayLink", "setDelegate:", "delegate"},
    {"RPBroadcastActivityController", "setDelegate:", "delegate"},
    {"RPBroadcastActivityViewController", "setDelegate:", "delegate"},
    {"RPBroadcastController", "setDelegate:", "delegate"},
    {"RPPreviewViewController", "setPreviewControllerDelegate:", "previewControllerDelegate"},
    {"RPScreenRecorder", "setDelegate:", "delegate"},
    {"SACrashDetectionManager", "setDelegate:", "delegate"},
    {"SAEmergencyResponseManager", "setDelegate:", "delegate"},
    {"SCNParticlePropertyController", "setInputOrigin:", "inputOrigin"},
    {"SCNPhysicsWorld", "setContactDelegate:", "contactDelegate"},
    {"SCNSkinner", "setSkeleton:", "skeleton"},
    {"SCRecordingEditor", "setDelegate:", "delegate"},
    {"SRSensorReader", "setDelegate:", "delegate"},
    {"SWCollaborationBarButtonItem", "setCloudSharingControllerDelegate:", "cloudSharingControllerDelegate"},
    {"SWCollaborationView", "setCloudSharingControllerDelegate:", "cloudSharingControllerDelegate"},
    {"SWCollaborationView", "setCloudSharingDelegate:", "cloudSharingDelegate"},
    {"SWCollaborationView", "setCloudSharingServiceDelegate:", "cloudSharingServiceDelegate"},
    {"SWCollaborationView", "setDelegate:", "delegate"},
    {"SWHighlightCenter", "setDelegate:", "delegate"},
    {"SWCollaborationCoordinator", "setActionHandler:", "actionHandler"},
    {"SHSession", "setDelegate:", "delegate"},
    {"SFSpeechRecognizer", "setDelegate:", "delegate"},
    {"SKEmitterNode", "setTargetNode:", "targetNode"},
    {"SKNode", "setAccessibilityParent:", "accessibilityParent"},
    {"SKScene", "setCamera:", "camera"},
    {"SKScene", "setDelegate:", "delegate"},
    {"SKScene", "setListener:", "listener"},
    {"SKView", "setDelegate:", "delegate"},
    {"SKCloudServiceSetupViewController", "setDelegate:", "delegate"},
    {"SKOverlay", "setDelegate:", "delegate"},
    {"SKPaymentQueue", "setDelegate:", "delegate"},
    {"SKProductsRequest", "setDelegate:", "delegate"},
    {"SKRequest", "setDelegate:", "delegate"},
    {"UNUserNotificationCenter", "setDelegate:", "delegate"},
    {"VSAccountManager", "setDelegate:", "delegate"},
    {"VZCustomVirtioDevice", "setDelegate:", "delegate"},
    {"VZNetworkBlockDeviceStorageDeviceAttachment", "setDelegate:", "delegate"},
    {"VZUSBController", "setDelegate:", "delegate"},
    {"VZVirtioConsoleDevice", "setDelegate:", "delegate"},
    {"VZVirtioSocketListener", "setDelegate:", "delegate"},
    {"VZVirtualMachine", "setDelegate:", "delegate"},
    {"WKDownload", "setDelegate:", "delegate"},
    {"WKWebExtensionController", "setDelegate:", "delegate"},
    {"WKWebView", "setImmersiveEnvironmentDelegate:", "immersiveEnvironmentDelegate"},
    {"WKWebView", "setNavigationDelegate:", "navigationDelegate"},
    {"WKWebView", "setUIDelegate:", "UIDelegate"},
};

#define FRAMEWORKS 58
static const char *frameworks[] = {"AVFAudio", "AVFoundation", "AVKit", "AppKit", "AudioVideoBridging", "AuthenticationServices", "AutomaticAssessmentConfiguration", "Automator", "BackgroundAssets", "BrowserEngineKit", "CallKit", "ClassKit", "CloudKit", "ContactsUI", "CoreBluetooth", "CoreLocation", "CoreMotion", "CoreSpotlight", "CoreTelephony", "CoreWLAN", "CryptoTokenKit", "ExtensionKit", "ExternalAccessory", "Foundation", "GameKit", "GameplayKit", "HealthKit", "IOBluetooth", "IntentsUI", "MapKit", "MediaPlayer", "MetalKit", "ModelIO", "MultipeerConnectivity", "NearbyInteraction", "NetworkExtension", "NotificationCenter", "PDFKit", "PHASE", "PassKit", "PhotosUI", "PushKit", "QuartzCore", "ReplayKit", "SafetyKit", "SceneKit", "ScreenCaptureKit", "SensorKit", "SharedWithYou", "SharedWithYouCore", "ShazamKit", "Speech", "SpriteKit", "StoreKit", "UserNotifications", "VideoSubscriberAccount", "Virtualization", "WebKit"};

int main(int argc, char **argv) {
    SURVIVE(argc, argv, 5);
    for (int i = 0; i < FRAMEWORKS; i++) dlopen([[NSString stringWithFormat:@"/System/Library/Frameworks/%s.framework/%s", frameworks[i], frameworks[i]] fileSystemRepresentation], RTLD_NOW);
    @autoreleasepool {
        Class app = NSClassFromString(@"NSApplication");
        [app performSelector:@selector(sharedApplication)];
        int bad = 0;
        for (size_t i = 0; i < sizeof all / sizeof *all; i++) {
            char name[200]; snprintf(name, sizeof name, "%s %s", all[i].c, all[i].get); if (!ASK(name)) continue;
            const char *said = look(objc_getClass(all[i].c), sel_getUid(all[i].set), sel_getUid(all[i].get));
            bad += !strcmp(said, "DANGLING");
            printf("%s: %s\n", name, said);
            fflush(stdout);
        }
        return 0;
    }
}

