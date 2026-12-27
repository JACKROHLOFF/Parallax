#!/usr/bin/env python3
"""mkpatches.py [NAME...]: write our new Darling patches from src/darling-work (compared with src/darling-patched) into src/work, and list them.
With names, only those: while src/darling-work has parts of upstream's newer Darling, the patches that would take them in must stay as they are.

NEWEST are pieces of one difference. The patches of LATER lie on top of them and of each other, each as large as it needs to be. src/stages/NAME
keeps the files as patch NAME leaves them where a later one changes them further ("first": as all of NEWEST leave them).
mkpatches.py --close NAME     the next patch begins: keep NAME's files as they are now (first: made from the patches in src/work)"""
import json, re, shutil, subprocess, sys
from pathlib import Path
LAB = Path(__file__).resolve().parent
OLD, NEW, REPO = LAB / "src/darling-patched", LAB / "src/darling-work", LAB / "src/work/desktop-config"
STAGES = LAB / "src/stages"
FW = "libexec/darling/System/Library/Frameworks"
COCOTRON, ONYX, APPKIT = "src/external/cocotron", "src/external/cocotron/Onyx2D/Onyx2D", "src/external/cocotron/AppKit/AppKit"
ONYX_AT, APPKIT_AT = "libexec/darling/System/Library/PrivateFrameworks/Onyx2D.framework/Versions/A/Onyx2D", f"{FW}/AppKit.framework/Versions/C/AppKit"
def after_first(module, f):
    """The file as NEWEST leaves it."""
    kept = STAGES / "first" / module / f
    return kept if kept.exists() else NEW / module / f
def renamed(module, word):
    """The files of the module in which word is now _word."""
    found = subprocess.run(["grep", "-rlE", rf"\b_{word}\b", str(NEW / module), "--include=*.m", "--include=*.h"], capture_output=True, text=True).stdout.split()
    files = sorted(str(Path(f).relative_to(NEW / module)) for f in found)
    return [f for f in files if (OLD / module / f).exists() and (OLD / module / f).read_bytes() != after_first(module, f).read_bytes()]
def changed(module, folder):
    """The files under the module's folder that are new, different or gone."""
    old, new = ({str(p.relative_to(t / module)): p for p in (t / module / folder).rglob("*") if p.is_file()} for t in (OLD, NEW))
    return sorted(f for f in old.keys() | new.keys() if f not in old or f not in new or old[f].read_bytes() != new[f].read_bytes())
NEWEST = [
    ("video-display-layer", ".", "MP4 videos in Firefox move instead of staying at their first picture: a video layer shows the decoder's own colour format.",
     {"src/frameworks/AVFoundation/AVFoundation": f"{FW}/AVFoundation.framework/Versions/A/AVFoundation"}, ["src/frameworks/AVFoundation/src/AVSampleBufferDisplayLayer.m"]),
    ("intel-vulkan", ".", "Intel apps can draw with Metal on an Apple Silicon Mac; they stopped at the first call to the graphics chip.",
     {"src/startup/mldr/mldr": "libexec/darling/usr/libexec/darling/mldr"}, ["src/startup/mldr/emu/emu_elfcalls.c"]),
    ("library-thread-reads", "src/external/dyld", "Apple Silicon apps whose own libraries, or Darling's WebKit, ask the processor which thread they are no longer crash (Sublime Text's plug-ins, web views).",
     {"src/external/dyld/dyld": "libexec/darling/usr/lib/dyld"},
     ["dyld3/shared-cache/dyld_tsd_rewrite.h", "src/ImageLoaderMachO.cpp", "src/ImageLoaderMachO.h", "tests/tsd-rewrite.c"]),
    ("named-font-traits", "src/external/cocotron", "Asked for the weight or slant of a font by its name, Darling answers from the font. VLC stopped at films with an accent or Japanese in their name.",
     {"src/external/cocotron/CoreText/CoreText": f"{FW}/CoreText.framework/Versions/A/CoreText"},
     ["CoreText/CTFont.m", "CoreText/CTFontDescriptor.m", "CoreText/KTFontDescriptor.h"]),
    ("output-volume", ".", "Mac apps can mute themselves and change their own volume (VLC).",
     {"src/CoreAudio/CoreAudioComponent/CoreAudio": "libexec/darling/System/Library/Components/CoreAudio.component/Contents/MacOS/CoreAudio"},
     ["src/CoreAudio/CoreAudioComponent/AUHAL.cpp", "src/CoreAudio/CoreAudioComponent/AUHAL.h"]),
    ("compiled-shaders", "src/external/metal", "3D and windows drawn by apps with ready-made Metal shaders (Steam, everything built on Chrome): a shader may choose the detail level by gradients or a bias, and ask how many samples the picture has.",
     {"src/external/metal/deps/indium/libiridium.dylib": "libexec/darling/usr/lib/darling/libiridium.dylib",
      "src/external/metal/deps/indium/libindium.dylib": "libexec/darling/usr/lib/darling/libindium.dylib"},
     ["deps/indium/include/iridium/iridium.hpp", "deps/indium/private-include/iridium/spirv.hpp", "deps/indium/src/iridium/air.cpp",
      "deps/indium/src/indium/device.cpp", "deps/indium/src/indium/translation-record.cpp",
      "deps/indium/test/CMakeLists.txt", "deps/indium/test/sample-options/sample-options.cpp", "deps/indium/test/translation-record/translation-record.cpp"]),
    ("closed-channel", "src/external/darlingserver", "A Mac program that ended at the wrong moment could make Darling's server take all of the computer's memory.",
     {"src/external/darlingserver/darlingserver": "bin/darlingserver"},
     ["src/message.cpp", "tests/CMakeLists.txt", "tests/host/message_recv_closed_test.cpp", "tests/incoming-messages.md"]),
    ("context-turns", ".", "Two threads of a Mac app that draw with the same OpenGL context no longer crash it or lose a picture where they first meet (VLC, about one start in four on a busy graphics chip).",
     {"src/frameworks/OpenGL/OpenGL": f"{FW}/OpenGL.framework/Versions/A/OpenGL"},
     ["src/frameworks/OpenGL/OpenGL.c", "tests/cgl-context-two-threads.m"]),
    ("layer-contexts", "src/external/cocotron", "A window made of many layers takes one of the graphics chip's few work queues instead of one for each; VLC's film stayed black when they ran out.",
     {"src/external/cocotron/QuartzCore/QuartzCore": f"{FW}/QuartzCore.framework/Versions/A/QuartzCore"},
     ["QuartzCore/CALayerContext.m", "QuartzCore/include/QuartzCore/CALayerContext.h", "QuartzCore/CALayer.m", "QuartzCore/CALayerHost.m", "QuartzCore/CALayerInternal.h", "QuartzCore/CARenderer.m", "QuartzCore/CAContext.m", "tests/quartzcore-shared-layer-context.m"]),
    # A file two patches change is named with the words that tell this patch's pieces from the other's.
    ("standard-families", COCOTRON, "Programs that insist on a font every Mac has (Menlo), or ask which fonts help out for other scripts, get an answer (Alacritty).",
     {"src/external/cocotron/CoreText/CoreText": f"{FW}/CoreText.framework/Versions/A/CoreText", ONYX: ONYX_AT},
     [("CoreText/CTFont.m", "O2FontCopyFallbackFaces"), ("CoreText/CTFontDescriptor.m", "standsIn"), "Onyx2D/O2Font_freetype.m", "Onyx2D/include/Onyx2D/O2Font_freetype.h",
      "tests/coretext-default-cascade-list.c", "tests/coretext-mandatory-standard-family.c"]),
    ("picture-formats", COCOTRON, "Asked which picture formats it can write, Darling answers with the ones it can (every app made with Qt 5 asks).", {ONYX: ONYX_AT},
     ["Onyx2D/O2ImageDestination.m", "tests/imageio-destination-types.c"]),
    ("display-online", COCOTRON, "Apps can ask whether a screen is connected (Audacity, KeePassXC).", {"src/external/cocotron/CoreGraphics/CoreGraphics": f"{FW}/CoreGraphics.framework/Versions/A/CoreGraphics"},
     ["CoreGraphics/CGDirectDisplay.m", "CoreGraphics/include/CoreGraphics/CGDirectDisplay.h", "tests/coregraphics-display-active.m"]),
    ("framework-identities", ".", "The system's own parts can be found by their identifier, which is how many programs look for OpenGL (Alacritty, games).", {},
     ["cmake/darling_framework.cmake", "cmake/framework-Info.plist.in", "tests/framework-bundle-identifiers.c"]),
    ("register-in-one-go", ".", "The first app opened in a new Mac folder no longer waits five seconds while the list of system parts is written.",
     {"src/frameworks/CoreServices/src/LaunchServices/launchservicesd/launchservicesd": "libexec/darling/System/Library/CoreServices/launchservicesd"},
     ["src/frameworks/CoreServices/src/LaunchServices/launchservicesd/LSBundle.m"]),
    ("context-and-view", COCOTRON, "Programs that draw with OpenGL stay connected when they choose the view after the context (Alacritty), and can ask a context for its format (Qt 5).", {APPKIT: APPKIT_AT},
     ["AppKit/NSOpenGL/NSOpenGLContext.m", "AppKit/NSOpenGL/NSOpenGLPixelFormat.m", "AppKit/include/AppKit/NSOpenGLContext.h", "AppKit/include/AppKit/NSOpenGLPixelFormat.h",
      "tests/nsopenglcontext-format-and-view.m"]),
    ("surface-order", ".", "The order of an OpenGL surface can be set and asked (Qt 5).", {"src/frameworks/OpenGL/OpenGL": f"{FW}/OpenGL.framework/Versions/A/OpenGL"},
     [("src/frameworks/OpenGL/OpenGL.c", "surface_order", "describeHostRenderer", "cgl_renderer", "RendererID", "VertexProcessing", "HasDrawable"), "src/frameworks/OpenGL/include/OpenGL/CGLTypes.h"]),
    ("lasting-system-colours", COCOTRON, "The system's colours live as long as the app, as on a Mac; apps made with Qt 5 crashed at the start.", {APPKIT: APPKIT_AT},
     ["AppKit/NSColor.subproj/NSColor_catalog.m", "tests/appkit-color-named-constants-persist.m"]),
    ("own-window-names", COCOTRON, "Darling no longer trips over an app's own window method that has the same name as one of its inner ones (every app made with Qt 5).",
     {APPKIT: APPKIT_AT, **{f"src/external/cocotron/AppKit/{b}": f"{FW}/AppKit.framework/Versions/C/Resources/Backends/{b}.backend/Contents/MacOS/{b}" for b in ("Wayland", "X11")}},
     ["tests/appkit-window-subclass-platform-window.m", *renamed("src/external/cocotron", "platformWindow")]),
    ("own-window-names-video", ".", "The same for the part that times pictures to the screen.", {"src/frameworks/CoreVideo/CoreVideo": f"{FW}/CoreVideo.framework/Versions/A/CoreVideo"},
     ["src/frameworks/CoreVideo/src/CVDisplayLink.mm"]),
    ("view-in-context", COCOTRON, "A control can be drawn into a picture or another window's drawing (the frames and tabs of Qt 5 apps).", {APPKIT: APPKIT_AT},
     ["AppKit/NSView.m", "tests/appkit-view-display-in-context.m"]),
    ("view-displays-layer", COCOTRON, "A view that draws its own layer is asked to do so (the whole window of a Qt 5 app).", {APPKIT: APPKIT_AT},
     [("AppKit/NSView.m", "displaysOwnLayer"), "tests/appkit-view-display-layer.m", "tests/appkit-view-backing-layer-delegate.m"]),
    ("scale-from-the-start", COCOTRON, "A window has its screen's sharpness before it is shown, not a moment after.",
     {f"src/external/cocotron/AppKit/Wayland": f"{FW}/AppKit.framework/Versions/C/Resources/Backends/Wayland.backend/Contents/MacOS/Wayland"},
     [("AppKit/Wayland.backend/WaylandWindow.m", "takeScaleOfScreen", "has not said where yet"), "tests/appkit-window-scale-before-shown.m"]),
    ("plain-colours", COCOTRON, "A plain colour no longer pretends to be a pattern; lists and text fields in Qt 5 apps had no background.", {APPKIT: APPKIT_AT},
     ["AppKit/NSColor.subproj/NSColor_CGColor.m", "tests/appkit-color-to-pattern.m"]),
    ("copy-an-event", COCOTRON, "A key press or click can be copied (Qt 5 does with every click in a table).", {APPKIT: APPKIT_AT},
     ["AppKit/include/AppKit/NSEvent.h", "AppKit/NSEvent.subproj/NSEvent.m", "tests/appkit-event-copy.m"]),
    ("alert-signs", ".", "The yellow triangle, the red stop sign and the blue i of messages are drawn instead of a blank page (Qt 5 apps, installers).",
     {"src/frameworks/ApplicationServices/HIServices/HIServices": f"{FW}/ApplicationServices.framework/Versions/A/Frameworks/HIServices.framework/Versions/A/HIServices"},
     ["src/frameworks/ApplicationServices/HIServices/src/IconRefs.c"]),
    ("alert-sign-pictures", COCOTRON, "The same signs for programs that ask for them by name or as a file type.", {APPKIT: APPKIT_AT},
     ["AppKit/include/AppKit/NSImage.h", "AppKit/NSImage.m", "AppKit/MacWorkspace.m", "tests/appkit-image-alert-icons.m"]),
    ("text-keys", COCOTRON, "The keys that edit text do what they do on a Mac: Option and Command with the arrows and Delete, Control-A, E, K and the others; Option with a letter types.",
     {APPKIT: APPKIT_AT, "src/external/cocotron/AppKit/NSKeyboardBinding/StandardKeyBindings.keybindings": f"{FW}/AppKit.framework/Versions/C/Resources/StandardKeyBindings.keyBindings"},
     ["AppKit/NSKeyboardBinding/StandardKeyBindings.keybindings", "AppKit/include/AppKit/NSResponder.h", "AppKit/NSResponder.m", "AppKit/NSTextInput.m", "AppKit/NSAttributedString.m",
      "AppKit/NSTextView.subproj/NSTextView.m", "tests/appkit-text-key-bindings.m"]),
    ("delete-keys", COCOTRON, "Apps get the Mac's own character for the Delete key, and are told which keys are function keys.",
     {"src/external/cocotron/CoreGraphics/CoreGraphics": f"{FW}/CoreGraphics.framework/Versions/A/CoreGraphics",
      **{f"src/external/cocotron/CoreGraphics/{b}.backend/{b}": f"{FW}/CoreGraphics.framework/Versions/A/Resources/Backends/{b}.backend/Contents/MacOS/{b}" for b in ("Wayland", "X11")}},
     ["CoreGraphics/include/CoreGraphics/CoreGraphicsPrivate.h", "CoreGraphics/CGEventKeyboardCharacters.m", "CoreGraphics/Wayland.backend/CGSWaylandKeyboard.m",
      "CoreGraphics/X11.backend/CGSX11Keyboard.m", "tests/appkit-keyboard-delete-keys.m", "tests/appkit-keyboard-delete-keys-wayland.sh"]),
    ("vector-maths", ".", "Programs that calculate with several numbers at once find the functions for it (SuperTuxKart).", {"src/libm/libsystem_m.dylib": "libexec/darling/usr/lib/system/libsystem_m.dylib"},
     ["src/libm/CMakeLists.txt", "src/libm/Source/math.h", "src/libm/Source/simd_math.c", "src/libm/Source/sincos.c", "tests/src/simd_vector_math.c"]),
    ("video-names", ".", "Asked what a video encoder can do, Darling answers like a Mac instead of leaving rubbish behind, and knows the names for subtitles (HandBrake).",
     {"src/frameworks/VideoToolbox/VideoToolbox": f"{FW}/VideoToolbox.framework/Versions/A/VideoToolbox", "src/frameworks/AVFoundation/AVFoundation": f"{FW}/AVFoundation.framework/Versions/A/AVFoundation"},
     ["src/frameworks/VideoToolbox/include/VideoToolbox/VTCompressionProperties.h", "src/frameworks/VideoToolbox/include/VideoToolbox/VTVideoEncoderList.h",
      "src/frameworks/VideoToolbox/include/VideoToolbox/VideoToolbox.h", "src/frameworks/VideoToolbox/src/VTCompressionSession.c", "src/frameworks/VideoToolbox/src/VideoToolbox.m",
      "src/frameworks/AVFoundation/include/AVFoundation/AVMediaFormat.h", "src/frameworks/AVFoundation/constants.m", "tests/src/videotoolbox_encoder_properties.c"]),
    ("sign-in-names", ".", "The names of the kinds of request for signing in with Apple exist (VSCodium).",
     {"src/frameworks/AuthenticationServices/AuthenticationServices": f"{FW}/AuthenticationServices.framework/Versions/A/AuthenticationServices"},
     ["src/frameworks/AuthenticationServices/include/AuthenticationServices/ASAuthorizationOpenIDRequest.h", "src/frameworks/AuthenticationServices/src/ASAuthorizationOpenIDRequest.m"]),
    ("folders-left-out", ".", "A program that watches a folder for changes can leave out parts of it (VSCodium).",
     {"src/frameworks/CoreServices/src/FSEvents/FSEvents": f"{FW}/CoreServices.framework/Versions/A/Frameworks/FSEvents.framework/Versions/A/FSEvents"},
     ["src/frameworks/CoreServices/include/FSEvents/FSEvents.h", *(f"src/frameworks/CoreServices/src/FSEvents/{f}" for f in ("FSEvents.m", "FSEventsImpl.h", "FSEventsImpl.m")), "tests/src/fsevents_exclusion_paths.c"]),
    ("stage-input", "src/external/metal", "A compute step on the graphics chip can say how its input lies in memory (everything made with Qt 6: Audacity, KeePassXC).",
     {"src/external/metal/Metal": f"{FW}/Metal.framework/Versions/A/Metal"},
     ["CMakeLists.txt", *(f"include/Metal/{f}" for f in ("Metal.h", "MTLAccelerationStructureGeometryDescriptor.h", "MTLStageInputOutputDescriptor.h")), "private-include/Metal/MTLStageInputOutputDescriptorInternal.h",
      *(f"src/Metal/{f}" for f in ("MTLComputePipeline.mm", "MTLDevice.mm", "MTLStageInputOutputDescriptor.mm")), ("test/guest/build.sh", "stage_input_output_descriptor"), "test/guest/stage_input_output_descriptor.m"]),
    ("needs-display", COCOTRON, "A layer's two ways of asking to be drawn no longer call each other for ever (Qt 6).", {"src/external/cocotron/QuartzCore/QuartzCore": f"{FW}/QuartzCore.framework/Versions/A/QuartzCore"},
     [("QuartzCore/CALayer.m", "needDisplay"), "tests/quartzcore-needs-display-overrides.m"]),
    ("lasting-colour-spaces", COCOTRON, "The standard colour spaces live as long as the app, as on a Mac (Qt 6: KeePassXC crashed at its first letter).", {ONYX: ONYX_AT},
     ["Onyx2D/O2ColorSpace.m", "tests/coregraphics-colorspace-shared.c"]),
    ("menu-strip-name", COCOTRON, "A menu bar in a window begins with the app's name, also when the app makes its menus itself (Alacritty, SuperTuxKart).",
     {APPKIT: APPKIT_AT, **{f"src/external/cocotron/AppKit/{b}": f"{FW}/AppKit.framework/Versions/C/Resources/Backends/{b}.backend/Contents/MacOS/{b}" for b in ("Wayland", "X11")}},
     ["AppKit/NSMainMenuView.h", "AppKit/NSMenu.subproj/NSMainMenuView.m", ("AppKit/NSWindow.m", "nameOfApplication"), ("AppKit/NSApplication.m", "setAppleMenu"),
      "AppKit/Wayland.backend/WaylandAppMenu.m", "AppKit/X11.backend/X11AppMenu.m", "tests/appkit-window-menu-strip-name.m"]),
    ("see-through-layers", COCOTRON, "Where a window's pictures are made of layers, what the layers leave empty shows the window instead of black (the tool bars of AppCleaner and HandBrake, all of KeePassXC).",
     {"src/external/cocotron/QuartzCore/QuartzCore": f"{FW}/QuartzCore.framework/Versions/A/QuartzCore"}, [("QuartzCore/CALayerContext.m", "kCGLCPSurfaceOpacity")]),
    ("presented-controllers", COCOTRON, "Parts of a window can show others as a sheet, a dialog or a pop-over, and a pop-over closes at a click elsewhere or Escape and takes typing. The part that manages a view lets go of it when it ends.", {APPKIT: APPKIT_AT},
     ["AppKit/NSPopover.m", "AppKit/NSViewController.m", *(f"AppKit/include/AppKit/{h}.h" for h in ("NSAppearance", "NSPopover", "NSViewController")),
      "tests/appkit-popover-behavior.m", "tests/appkit-view-controller-presentation.m", "tests/appkit-view-controller-lifetime.m"]),
    ("control-factories", COCOTRON, "Buttons in a row, groups in a tool bar, a menu's least width, what a key types with other modifiers, and a few settings more (HandBrake, Audacity, KeePassXC and VSCodium stopped at them).", {APPKIT: APPKIT_AT},
     [("AppKit/NSControl.m", "_trackFillColor"), ("AppKit/NSEvent.subproj/NSEvent.m", "charactersByApplyingModifiers"), ("AppKit/include/AppKit/NSEvent.h", "charactersByApplyingModifiers"), "AppKit/NSGroupTouchBarItem.m", ("AppKit/NSMenu.subproj/NSMenu.m", "minimumWidth"), "AppKit/NSMenu.subproj/NSSubmenuView.m",
      "AppKit/NSPopoverTouchBarItem.m", ("AppKit/NSScreen.m", "screensHaveSeparateSpaces"), "AppKit/NSSegmentedControl/NSSegmentedControl.m", "AppKit/NSSlider.m", "AppKit/NSSliderCell.m", "AppKit/NSToolbar.subproj/NSToolbarItemGroup.m",
      "AppKit/NSTouchBar.m", ("AppKit/NSWindow.m", "sharingType"), ("AppKit/include/AppKit/NSWindow.h", "_sharingTypeFromReadOnly"), ("AppKit/include/AppKit/NSControl.h", "_trackFillColor"),
      *(f"AppKit/include/AppKit/{h}.h" for h in ("NSGroupTouchBarItem", "NSMenu", "NSPopoverTouchBarItem", "NSScreen", "NSSegmentedControl", "NSSlider", "NSToolbarItemGroup", "NSTouchBar")), "tests/appkit-control-factories.m"]),
    ("tree-editing", COCOTRON, "The list behind an outline can take, give up and move entries (HandBrake's presets).", {APPKIT: APPKIT_AT},
     ["AppKit/NSController/NSTreeController.m", "AppKit/include/AppKit/NSTreeController.h", "tests/appkit-tree-controller-editing.m"]),
    ("variation-axes", COCOTRON, "Typing in an editor built on Chrome (VSCodium) no longer ends the page: a font is asked what can be varied about it.",
     {"src/external/cocotron/CoreText/CoreText": f"{FW}/CoreText.framework/Versions/A/CoreText"},
     [("CoreText/CTFont.m", "CTFontCopyVariationAxesInternal"), "CoreText/CTNotImplemented.c", "tests/coretext-variation-axes-internal.c"]),
    ("array-all-objects", "src/external/corefoundation", "Apps built on Chrome can ask where to save a file (VSCodium).",
     {"src/external/corefoundation/CoreFoundation": f"{FW}/CoreFoundation.framework/Versions/A/CoreFoundation"}, ["NSArray.m", "tests/nsarray-all-objects.m"]),
    ("generated-shaders", "src/external/metal", "Shaders as Chrome's and other generators write them are understood: arrays inside a structure, all resources in one structure, pointers to a variable.",
     {"src/external/metal/libmslc.dylib": "libexec/darling/usr/lib/darling/libmslc.dylib"}, changed("src/external/metal", "deps/mslc")),
    ("intel-crash-signals", "src/external/darlingserver", "An Intel app that crashes ends, as on a Mac, instead of repeating its crash for ever, and its crash reporter can ask for it (Intel VLC and Steam; every Intel program's own test of a crash).",
     {"src/external/darlingserver/darlingserver": "bin/darlingserver"},
     [*changed("src/external/darlingserver", "duct-tape/internal-include"), "duct-tape/src/misc.c", "duct-tape/src/thread.c",
      *(f"duct-tape/xnu/osfmk/kern/{f}.c" for f in ("exception", "ipc_host", "ipc_tt")),
      "tests/crash-signals.c", "tests/run-exception-codes.sh", "tests/host/exception-codes-inc.sh", "tests/host/exception_codes_test.c"]),
    ("intel-codec-callbacks", ".", "Intel apps can take a video decoder's pictures into memory of their own; the first one crashed them.",
     {"src/startup/mldr/mldr": "libexec/darling/usr/libexec/darling/mldr"}, [("src/startup/mldr/emu/emu_elfcalls.c", "malloc.h", "opens_codec", "is_callback_thunk")]),
    ("frames-in-order", ".", "Video decoding uses several of the processor's cores and still hands the pictures over in the order a Mac does; the first picture after a jump in an HEVC film is no longer blank.",
     {"src/frameworks/VideoToolbox/VideoToolbox": f"{FW}/VideoToolbox.framework/Versions/A/VideoToolbox"},
     ["src/frameworks/VideoToolbox/src/VTSessions.c", ("src/frameworks/VideoToolbox/src/VTCompressionSession.c", "ContentLightLevelInfo"), "tests/src/videotoolbox_decode_threads.c"]),
    ("disk-image-folders", "src/external/darling-dmg", "Opening a disk image or installing from one no longer stops at random: the program that shows its files crashed at some folders (IINA, HandBrake, Obsidian, Audacity, DB Browser and Intel VLC can all set it off).",
     {"src/external/darling-dmg/libdarling-dmg.dylib": "libexec/darling/usr/lib/darling/libdarling-dmg.dylib"},
     ["src/HFSCatalogBTree.cpp", "src/HFSCatalogBTree.h", "CMakeLists.txt", "test/test-hfs-catalog-entry.cpp"]),
    ("own-header-windows", COCOTRON, "Apps that draw their own window header (most built on Electron: Obsidian, VSCodium) take clicks where the pointer is, not 22 points beside it, and show their red, yellow and green buttons in it.",
     {APPKIT: APPKIT_AT},
     [("AppKit/NSWindow.m", "CoversTitlebar", "_initialized", "subclass that says so"), ("AppKit/include/AppKit/NSWindow.h", "CoversTitlebar"), "AppKit/NSThemeFrame.m", "AppKit/NSThemeFrame.h",
      "AppKit/NSTitlebarAccessoryViewController.m", "tests/appkit-window-menu-strip-covered.m", "tests/appkit-window-standard-buttons.m"]),
    ("swift-halves", ".", "Swift apps find the Swift half of Foundation, AppKit, CoreGraphics and CoreText; our own copies of these had stopped handing it on, which kept nearly every modern app from starting.", {}, ["CMakeLists.txt"]),
    ("swift-halves-foundation", "src/external/foundation", "The same for Foundation.", {"src/external/foundation/Foundation": f"{FW}/Foundation.framework/Versions/C/Foundation"}, [("CMakeLists.txt", "DARLING_REEXPORT_SWIFT_OVERLAYS")]),
    ("swift-halves-cocotron", COCOTRON, "The same for AppKit, CoreGraphics and CoreText.", {APPKIT: APPKIT_AT, "src/external/cocotron/CoreGraphics/CoreGraphics": f"{FW}/CoreGraphics.framework/Versions/A/CoreGraphics", "src/external/cocotron/CoreText/CoreText": f"{FW}/CoreText.framework/Versions/A/CoreText"},
     [(f"{n}/CMakeLists.txt", "DARLING_REEXPORT_SWIFT_OVERLAYS") for n in ("AppKit", "CoreGraphics", "CoreText")]),
    ("swiftui", "src/external/OpenSwiftUI", "Apps made with SwiftUI get their real windows, titles, settings, menus, menu-bar items, shortcuts and button styles; before, one fixed window without a menu was all they had.",
     {"src/external/swift/SwiftUI.framework/Versions/A/SwiftUI": f"{FW}/SwiftUI.framework/Versions/A/SwiftUI"}, changed("src/external/OpenSwiftUI", "Sources")),
    ("clipping-views", COCOTRON, "What scrolls stays inside its frame in windows made of layers; rows showed above and below the list.", {APPKIT: APPKIT_AT},
     [("AppKit/NSView.m", "configureLayerClipping", "setMasksToBounds"), "AppKit/NSClipView.m", "tests/appkit-clips-to-bounds-layer.m"]),
    ("scroller-directions", COCOTRON, "Scroll bars of windows that are laid out by rules (nearly every modern app) run along their edge; they were drawn as if they lay across it.", {APPKIT: APPKIT_AT},
     ["AppKit/NSScroller.m", "AppKit/NSScrollView.m", "tests/appkit-scroll-view-scroller-directions.m"]),
    ("many-views", COCOTRON, "A window with a thousand parts takes a tenth of a second to fill or change instead of many seconds.",
     {APPKIT: APPKIT_AT, "src/external/cocotron/QuartzCore/QuartzCore": f"{FW}/QuartzCore.framework/Versions/A/QuartzCore"},
     [("AppKit/NSView.m", "ofSubviews"), ("QuartzCore/CALayer.m", "CFSetContainsValue", "_changeSublayersRemovingIndex"), "tests/quartzcore-sublayer-changes.m"]),
    ("version-sets", "src/external/dyld", "SwiftUI knows when an app was made for macOS 14.4 or newer, and behaves as it expects.",
     {"src/external/dyld/libdyld.dylib": "libexec/darling/usr/lib/system/libdyld.dylib"}, ["dyld3/APIs.cpp", "tests/version-sets-guest.c"]),
    ("text-attribute-walk", "src/external/foundation", "Going through a text's attributes from its end gives the attribute asked for; before, an app got a table instead and could crash.",
     {"src/external/foundation/Foundation": f"{FW}/Foundation.framework/Versions/C/Foundation"}, ["src/NSAttributedString.m", "tests/attributed-string-enumeration.m"]),
    ("date-formatter-settings", "src/external/foundation", "A date formatter gives back the language, calendar and time zone that it was given.",
     {"src/external/foundation/Foundation": f"{FW}/Foundation.framework/Versions/C/Foundation"}, ["src/NSDateFormatter.m", "tests/dateformatter-keeps-settings.m"]),
    ("window-lifetime", COCOTRON, "A closed window that nobody holds any more is gone, with all that it showed; before, every window an app ever opened stayed in memory.", {APPKIT: APPKIT_AT},
     [("AppKit/NSWindow.m", "does not keep a window alive", "had left the list"), "AppKit/NSApplication.m", ("AppKit/NSWindow-Private.h", "_setListed"), ("AppKit/include/AppKit/NSWindow.h", "_isListed"),
      "AppKit/include/AppKit/NSApplication.h", "tests/appkit-window-lifetime.m", "tests/appkit-toolbar-item-relayout.m"]),
    ("layer-contents-end", COCOTRON, "A layer's old picture is let go of as soon as another takes its place.", {"src/external/cocotron/QuartzCore/QuartzCore": f"{FW}/QuartzCore.framework/Versions/A/QuartzCore"},
     [("QuartzCore/CALayer.m", "copyShared", "(CALayer, layer)->_contents, __ATOMIC_ACQUIRE")]),
    ("layer-scale", COCOTRON, "Text, shapes, pictures and Metal in layers are sharp on a double-resolution screen; they were drawn at half resolution and enlarged.",
     {APPKIT: APPKIT_AT, "src/external/cocotron/QuartzCore/QuartzCore": f"{FW}/QuartzCore.framework/Versions/A/QuartzCore"},
     [("AppKit/NSView.m", "inheritScale"), "AppKit/include/AppKit/NSView.h", ("QuartzCore/CALayer.m", "kLargestTexture", "_drawnScale"), ("QuartzCore/CARenderer.m", "_contentsPixelScale", "pixelsPerPoint", "_setShownScaleHint"),
      ("QuartzCore/CALayerContext.m", "setBounds: rect"), ("QuartzCore/CALayerInternal.h", "_setShownScaleHint"), "QuartzCore/include/QuartzCore/CALayer.h", "QuartzCore/CAMetalLayer.mm",
      "tests/appkit-layer-inherits-scale.m", "tests/quartzcore-layer-drawing-scale.m", "tests/quartzcore-metal-layer-default-size.m"]),
    ("graphics-type-ids", COCOTRON, "Asked what kind of thing a path, a picture source or a PDF page is, Darling answers; eleven of these questions had no answer.",
     {"src/external/cocotron/CoreGraphics/CoreGraphics": f"{FW}/CoreGraphics.framework/Versions/A/CoreGraphics"},
     ["CoreGraphics/CGTypeID.m", ("CoreGraphics/CMakeLists.txt", "CGTypeID"), *((f"CoreGraphics/include/CoreGraphics/{f}.h", "GetTypeID(void)") for f in
      ("CGContext", "CGDataConsumer", "CGDataProvider", "CGDirectDisplay", "CGFunction", "CGLayer", "CGPath", "CGPattern", "CGPDFDocument", "CGPDFPage", "CGShading")), "tests/coregraphics-type-ids.m"]),
    ("metal-view-scale", "src/external/metal", "Apps that draw with Metal in a ready-made view (MTKView) do so in the screen's own pixels.", {"src/external/metal/MetalKit": f"{FW}/MetalKit.framework/Versions/A/MetalKit"},
     ["src/MetalKit/MTKView.m", "test/guest/metalkit_view_resize.m"]),
    ("opengl-layer-neighbours", COCOTRON, "What a window draws after an OpenGL picture (its border, buttons over it, everything beside it) no longer stays black.",
     {"src/external/cocotron/QuartzCore/QuartzCore": f"{FW}/QuartzCore.framework/Versions/A/QuartzCore"}, ["QuartzCore/CAOpenGLLayer.m", "tests/quartzcore-opengl-layer-neighbours.m"]),
    ("forked-queues", "src/external/libkqueue", "Helper programs start reliably: when an app started one at the moment another of its threads was changing an event queue, the helper crashed before it began (Firefox's sound and video helper).",
     {"src/external/xnu/darling/src/libsystem_kernel/libsystem_kernel.dylib": "libexec/darling/usr/lib/system/libsystem_kernel.dylib"},
     ["src/common/debug.h", "src/common/kqueue.c", "test/duplicate-close.c", "test/fork-while-busy.c"]),
]
QUARTZ_PARTS = {"src/external/cocotron/QuartzCore/QuartzCore": f"{FW}/QuartzCore.framework/Versions/A/QuartzCore"}
LATER = [  # in order; whole files
    ("layer-animations", COCOTRON, "Animations are complete: every property of a layer moves, also in groups, along paths, with springs, one after another and over and over, and apps can ask where something is right now.",
     {**QUARTZ_PARTS, APPKIT: APPKIT_AT},
     ["AppKit/NSView.m", *("QuartzCore/" + f for f in ("CAAnimation.m", "CAAnimationGroup.m", "CAAnimationInternal.h", "CABasicAnimation.m", "CADynamicProperties.m", "CAGradientLayer.m",
      "CAKeyframeAnimation.m", "CALayer.m", "CALayerAnimations.m", "CALayerContext.m", "CALayerInternal.h", "CAPresentation.h", "CAPresentation.m", "CAPropertyAnimation.m", "CARenderer.m",
      "CAShapeLayer.m", "CASpringAnimation.m", "CATextLayer.m", "CATransaction.m", "CATransition.m", "CMakeLists.txt", "include/QuartzCore/CALayer.h", "include/QuartzCore/CARenderer.h")),
      "tests/quartzcore-animation-delegate-completion.m", "tests/quartzcore-animation-values.m", "tests/quartzcore-keyframe-animation-render.m", "tests/quartzcore-layer-host-frames.m"]),
    ("layer-drawing", COCOTRON, "Layers are drawn as on a Mac: masks cut, shadows fall, a see-through view is see-through as a whole, contents fade into each other, round and turned edges are smooth, and things that turn in space are whole and cover each other rightly.",
     {**QUARTZ_PARTS, APPKIT: APPKIT_AT},
     ["AppKit/NSApplication.m", "AppKit/NSView.m", *("QuartzCore/" + f for f in ("CALayer.m", "CALayerGeometry.m", "CALayerInternal.h", "CARenderer.m", "CARendererDrawing.m", "CARendererInternal.h", "CARendererShadow.m",
                               "CARendererTools.m", "CMakeLists.txt", "include/QuartzCore/CALayer.h", "include/QuartzCore/CARenderer.h")),
      "tests/quartzcore-layer-3d-render.m", "tests/quartzcore-layer-groups-render.m", "tests/quartzcore-layer-shadow-render.m",
      "tests/appkit-view-shadow-layer.m"]),
]
ORDER = ["first", *(n[0] for n in LATER)]
listing = REPO / "nixos/darling-upstream.json"
data = json.loads(listing.read_text())

def close(name):
    to = STAGES / name; assert not to.exists(), f"{to} exists: it has what {name} was closed with"
    if name != "first":
        _, module, _, _, files = next(n for n in LATER if n[0] == name)
        for f in files: (to / module / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(NEW / module / f, to / module / f)
        return
    wanted = {(m, f) for _, m, _, _, files in LATER for f in files}
    for module in {m for m, _ in wanted}:
        names = {n[0] for n in NEWEST if n[1] == module}; place = LAB / "scratch/stage"; shutil.rmtree(place, ignore_errors=True); place.mkdir()
        texts = [(p["file"], (REPO / "nixos/darling/patches" / p["file"]).read_text()) for p in data["patches"] if p["file"][:-6] in names]
        touched = {f for _, t in texts for f in re.findall(r"^--- a/(.+?)(?:\t.*)?$", t, re.M)}
        for f in touched: (place / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(OLD / module / f, place / f); (place / f).chmod(0o644)
        for f, _ in texts: subprocess.run(["patch", "-p1", "--no-backup-if-mismatch", "-s", "-i", str(REPO / "nixos/darling/patches" / f)], cwd=place, check=True)
        for f in sorted(f for m, f in wanted if m == module and f in touched):
            (to / module / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(place / f, to / module / f); print("kept", f)
        shutil.rmtree(place)

if sys.argv[1:2] == ["--close"]: sys.exit(close(sys.argv[2]))
only = sys.argv[1:]
assert not (unknown := set(only) - {n[0] for n in NEWEST + LATER}), f"no such patch: {unknown}"

def versions(name, module, f):
    """The file before and after the patch."""
    at = ORDER.index(name) if name in ORDER else 0
    kept = [p for s in reversed(ORDER[:at]) if (p := STAGES / s / module / f).exists()]
    before = kept[0] if kept else OLD / module / f
    if not any(m == module and f in files for _, m, _, _, files in LATER[at:]): return before, NEW / module / f
    after = STAGES / ORDER[at] / module / f
    assert after.exists() or name not in ORDER, f"{f}: a later patch changes it too; mkpatches.py --close {name} first"
    return before, after if after.exists() else OLD / module / f

listed = {p["file"][:-6]: p for p in data["patches"]}
data["patches"] = [p for p in data["patches"] if p["file"][:-6] not in {n[0] for n in NEWEST + LATER}]
on_top = [p for p in data["patches"] if p.get("on_top")]  # tools/cut.py made them to lie on all others
data["patches"] = [p for p in data["patches"] if not p.get("on_top")]
claimed = [(module, *f) for _, module, _, _, files in NEWEST for f in files if isinstance(f, tuple)]
plain = [(module, f) for _, module, _, _, files in NEWEST for f in files if isinstance(f, str)]
assert len(plain) == len(set(plain)), f"in two patches: {sorted({f for f in plain if plain.count(f) > 1})}"
for name, module, why, parts, files in NEWEST + LATER:
    if only and name not in only:
        if name in listed: data["patches"].append(listed[name])
        continue
    text = ""
    for f in files:
        words = f[1:] if isinstance(f, tuple) else ()
        f = f if isinstance(f, str) else f[0]
        others = [w for m, g, *ws in claimed if (m, g) == (module, f) for w in ws if w not in words] if name not in ORDER else []
        a, b = versions(name, module, f)
        new, gone = not a.exists(), not b.exists()
        d = subprocess.run(["git", "diff", "--no-index", "--no-color", "--no-ext-diff", "/dev/null" if new else str(a), "/dev/null" if gone else str(b)], capture_output=True, text=True).stdout
        assert d, f"{f} is unchanged"
        if words or others:
            head, *hunks = re.split(r"^(?=@@ )", d, flags=re.M)
            hunks = [h for h in hunks if (any(w in h for w in words) if words else not any(w in h for w in others))]
            assert hunks, f"{name}: nothing of {f} is its own"
            d = head + "".join(hunks)
        d = re.sub(r"^diff --git .*$", f"diff --git a/{f} b/{f}", d, count=1, flags=re.M)
        d = re.sub(r"^--- .*$", "--- /dev/null" if new else f"--- a/{f}", d, count=1, flags=re.M)
        text += re.sub(r"^\+\+\+ .*$", "+++ /dev/null" if gone else f"+++ b/{f}", d, count=1, flags=re.M)
    (REPO / f"nixos/darling/patches/{name}.patch").write_text(text)
    entry = {"file": f"{name}.patch", "module": module, "why": why, "parts": {b: at for b, at in parts.items() if not (NEW / b).is_file()}}
    if files := {b: at for b, at in parts.items() if (NEW / b).is_file()}:  # used as they lie in the source
        entry["files"] = files
    data["patches"].append(entry)
    print(name, text.count("\n"), "lines")
data["patches"] += on_top
listing.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
