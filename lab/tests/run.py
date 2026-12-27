#!/usr/bin/env python3
"""Regression tests for our Darling patches: small Mac programs, built here and run in the test Mac folder.

    tests/run.py [NAME...]            all of them, or the ones named; --list says what each is for
    ARCH=x86_64 tests/run.py          the Intel versions, on an Apple Silicon Mac too (default: this machine's own kind)

Start desktop.sh first: some of them draw. What they build stays in $DEVDIR/tests. Exit code 0 when all pass.
"""
import os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SDK = "Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk"
ARCH = os.environ.get("ARCH") or {"aarch64": "arm64"}.get(os.uname().machine, "x86_64")
VIDEO = ("h264", "h264-1080", "hevc-1080")

# name: (the patches it covers, frameworks, what its output must contain)
TESTS = {
    "nullpaths": ("missing-path", "", r"all right"),
    "forkpid": ("spawned-child-pid", "", r"; right"),
    "spawnpid": ("spawned-child-pid", "", r"was given 1 times"),
    "pages": ("intel-page-size, server-page-size (tells on a Mac with ARCH=x86_64)", "", r"^GOOD"),
    "mime": ("file-type-table", "Foundation CoreFoundation", r"html=text/html .*mp4=video/mp4 .*nosuch=- "),
    "scale": ("(official build: Retina sizes)", "CoreFoundation Foundation AppKit CoreGraphics", r"scale 2 backing 3456x2234"),
    "layers": ("layer-threads", "Foundation CoreFoundation CoreGraphics QuartzCore", r"without a crash"),
    "layout": ("speaker-layout", "AudioToolbox CoreAudio CoreFoundation", r"status 0 size 52 tag 0 descriptions 2"),
    "afs": ("audio-file-stream", "AudioToolbox CoreFoundation", None),
    "aacconv": ("audio-file-stream", "AudioToolbox CoreAudio CoreFoundation", r"\d{6} samples"),
    "vt": ("video-decoding", "VideoToolbox CoreMedia CoreVideo CoreFoundation", None),
    "vtglobal": ("video-decoding", "VideoToolbox CoreMedia CoreVideo IOSurface CoreFoundation", None),
    "videolayer": ("video-layers", "QuartzCore OpenGL IOSurface CoreFoundation CoreGraphics Foundation", r"^0 of 120 wrong; GL error 0"),
    "displaylayer": ("video-display-layer", "AVFoundation QuartzCore OpenGL IOSurface CoreMedia CoreVideo CoreFoundation CoreGraphics Foundation",
                     r"^0 of 64 wrong"),
    "fallbackfont": ("named-font-traits", "CoreText CoreGraphics Foundation CoreFoundation", r"^0 wrong"),
    "script": ("library-thread-reads", "JavaScriptCore CoreFoundation", r"^5 of 5 right"),
    "volume": ("output-volume", "AudioToolbox AudioUnit CoreAudio CoreFoundation", None),
    "glsurf": ("(package: LLVM 21 for Metal)", "OpenGL Metal IOSurface CoreFoundation", None),
    "contextturns": ("context-turns", "OpenGL Foundation CoreFoundation", r"^GOOD"),
    "layercontexts": ("layer-contexts", "AppKit QuartzCore OpenGL Foundation CoreFoundation CoreGraphics", r"^GOOD"),
    "sharedview": ("surface-size-limit, shared-drawing", "Foundation Metal IOSurface CoreFoundation", r"^0 wrong"),
}


def shell(script, **options):
    """Runs with the folders and tools of env.sh."""
    return subprocess.run(["bash", "-c", f'. "{HERE.parent}/env.sh"; {script}', "sh", *options.pop("arguments", [])],
                          text=True, capture_output=True, **options)


def settings():
    lines = shell('printf "%s\\n" "$DARLING_SRC" "$DEVDIR" "$MACDIR" "$DARLING" "$PATH"').stdout.splitlines()
    names = ("DARLING_SRC", "DEVDIR", "MACDIR", "DARLING")
    os.environ["PATH"] = lines[4]
    return {n: Path(v) for n, v in zip(names, lines)}


def build(name, at, out):
    source = next(HERE.glob(f"{name}.[cm]"))
    src, sdk = at["DARLING_SRC"], at["DARLING_SRC"] / SDK
    program, system = out / f"{name}.{ARCH}", at["DARLING"] / "opt/libexec/darling"
    private = [sdk / "usr/include", src / "src/frameworks/IOSurface/include-private", src / "src/frameworks/CoreServices/include",
               src / "src/external/cocotron/QuartzCore/include", src / "src/frameworks/OpenGL/include"]
    frameworks = [sdk / "System/Library/Frameworks", sdk / "System/Library/Frameworks/CoreServices.framework/Frameworks"]
    subprocess.run(["clang", "-target", f"{ARCH}-apple-macos11", "-isysroot", str(sdk), *(f"-I{p}" for p in private),
                    *(f"-F{p}" for p in frameworks), "-iframework", str(sdk / "System/Library/PrivateFrameworks"),
                    "-Wno-everything", "-g", "-O1", "-c", str(source), "-o", f"{program}.o"], check=True)

    def library(path):  # the part we changed, where there is one
        real = os.path.realpath(system / path)
        changed = at["MACDIR"] / os.path.relpath(real, os.path.realpath(system))
        return str(changed if changed.is_file() else real)
    needed = ["usr/lib/libSystem.B.dylib", "usr/lib/libobjc.A.dylib",
              *(f"System/Library/Frameworks/{f}.framework/{f}" for f in TESTS[name][1].split())]
    subprocess.run(["lld", "-flavor", "darwin", "-arch", ARCH, "-platform_version", "macos", "11.0", "11.0", "-syslibroot", str(system),
                    "-w", "-o", str(program), f"{program}.o", *map(library, needed)], check=True)
    program.chmod(0o755)
    return program


def run(program, *arguments, seconds=120):
    try:
        done = shell('exec "$DARLING/bin/darling" shell "$@"', arguments=[f"/Volumes/SystemRoot{program}", *arguments], timeout=seconds)
        return done.returncode, done.stdout + done.stderr
    except subprocess.TimeoutExpired:
        return -1, f"took longer than {seconds} s"


def samples(out):
    if not (out / f"{VIDEO[-1]}.want").is_file():
        subprocess.run([sys.executable, str(HERE / "video_samples.py"), str(out)], check=True, stdout=subprocess.DEVNULL)
    if not (out / "tone.aac").is_file():
        tone = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=5", "-ac", "2"]
        subprocess.run([*tone, "-c:a", "libmp3lame", str(out / "tone.mp3")], check=True)
        subprocess.run([*tone, "-c:a", "aac", "-f", "adts", str(out / "tone.aac")], check=True)


def packets(file):
    """What AudioFileStream should find: FFmpeg's packets, without the header an ADTS packet starts with."""
    listing = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "packet=pos,size", "-of", "csv=p=0", str(file)],
                             capture_output=True, text=True, check=True).stdout.split()
    data, count, size, total = file.read_bytes(), 0, 0, 0
    for line in listing:
        length, at = (int(v) for v in line.split(",")[:2])
        header = (7 if data[at + 1] & 1 else 9) if file.suffix == ".aac" and data[at] == 255 and data[at + 1] & 0xf6 == 0xf0 else 0
        packet = data[at + header:at + length]
        count, size = count + 1, size + len(packet)
        for byte in packet:
            total = (total * 31 + byte) & (2 ** 64 - 1)
    return f"packets {count} bytes {size} sum {total:x}"


def verdict(name, program, out):
    inside = lambda file: f"/Volumes/SystemRoot{out / file}"  # noqa: E731
    if name == "vt":  # every picture the same as FFmpeg's, in the right order, in all four ways to ask
        wrong = []
        for film in VIDEO:
            for ways in ([], ["a"], ["t"], ["t", "a"]):
                text = run(program, inside(f"{film}.pk"), *ways)[1]
                got = sorted((line for line in text.splitlines() if re.fullmatch(r"\d+ [0-9a-f]{8}", line)), key=lambda x: int(x.split()[0]))
                if got != (out / f"{film}.want").read_text().splitlines():
                    wrong.append(" ".join([film, *ways]))
        return not wrong, f"{12 - len(wrong)} of 12 right" + (f"; wrong: {', '.join(wrong)}" if wrong else "")
    if name == "afs":
        wrong = []
        for file in ("tone.mp3", "tone.aac"):
            for piece in ("100000", "1000", "7"):
                if packets(out / file) not in run(program, inside(file), piece)[1]:
                    wrong.append(f"{file} by {piece}")
        return not wrong, f"{6 - len(wrong)} of 6 right" + (f"; wrong: {', '.join(wrong)}" if wrong else "")
    if name == "vtglobal":  # a private picture stays private, a shared one is the same picture elsewhere
        private, shared = run(program, inside("h264.pk"))[1], run(program, inside("h264.pk"), "global")[1]
        sums = re.findall(r"sum ([0-9a-f]{8})", shared)
        return "other process: not found" in private and len(sums) == 2 and sums[0] == sums[1], shared.strip()[-300:]
    if name == "volume":  # what the speaker got, a second each: loud, silent, half, loud
        import numpy
        with (out / "volume.raw").open("wb") as heard:
            recording = subprocess.Popen(["parec", "--format=float32le", "--rate=48000", "--channels=1", "--raw", "--latency-msec=50",
                                          "--device=@DEFAULT_MONITOR@"], stdout=heard)
            ready = time.monotonic() + 10
            while not (out / "volume.raw").stat().st_size and time.monotonic() < ready:
                time.sleep(0.05)
            size = (out / "volume.raw").stat().st_size
            code, text = run(program)
            time.sleep(0.5)
            recording.terminate()
            recording.wait()
        data = (out / "volume.raw").read_bytes()
        sound = numpy.frombuffer(data[:len(data) // 4 * 4], "<f4")
        tenths = [float((sound[i:i + 4800] ** 2).mean() ** .5) for i in range(0, len(sound) - 4800, 4800)]
        begin = next((i for i, t in enumerate(tenths) if t > 0.05), len(tenths))
        levels, got = {"loud": 0.1768, "half": 0.0884, "silent": 0}, []  # a sine of a quarter of full strength
        for t in tenths[begin:]:
            level = next((n for n, v in levels.items() if abs(t - v) < 0.01), None)
            if level and (not got or got[-1][0] != level):
                got.append([level, 0])
            if level:
                got[-1][1] += 1
        got = [n for n, tenth in got if tenth >= 4][:4]
        return code == 0 and got == ["loud", "silent", "half", "loud"], f"heard {', '.join(got)}, first sound {begin / 10 - size / 192000:.1f} s after the start; {text.strip()[-200:]}"
    arguments = {"aacconv": [inside("tone.aac"), inside("tone.raw")]}.get(name, [])
    code, text = run(program, *arguments)
    text = "\n".join(line for line in text.splitlines() if not re.search("ontconfig|MESA|Setting up a new", line))
    if name == "glsurf":  # drawn into a surface, the colour is in the surface
        pairs = re.findall(r"surface now ([0-9a-f]{8}) \(want ([0-9a-f]{8})\)", text)
        good = bool(pairs) and all(got == want for got, want in pairs) and "NONE" not in text
        return good, f"{len(pairs)} ways to draw, all right" if good else text[-1500:]
    want = TESTS[name][2]
    good = code == 0 and (want is None or re.search(want, text, re.M))
    return bool(good), (text.strip().splitlines() or ["said nothing"])[-1][:200] if good else f"exit {code}\n{text[-1500:]}"


def main():
    wanted = sys.argv[1:]
    if wanted == ["--list"]:
        for name, (covers, _, _) in TESTS.items():
            print(f"{name:11} {covers}")
        return 0
    at = settings()
    out, bad = at["DEVDIR"] / "tests", 0
    out.mkdir(parents=True, exist_ok=True)
    samples(out)
    for name in wanted or TESTS:
        try:
            good, words = verdict(name, build(name, at, out), out)
        except subprocess.CalledProcessError as error:
            good, words = False, f"doesn't build: {error}"
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} {name}: {words}", flush=True)
    print(f"{bad} failed" if bad else "All right.")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
