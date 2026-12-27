// What asset.load(...) and asset.status(of:) give for a sound file, a track, a picture-less file and a file that isn't there, and how these properties describe themselves.
// Build: swiftc loading-media.swift
import AVFoundation
setvbuf(stdout, nil, _IOLBF, 0)
func little(_ v: UInt32, _ n: Int) -> [UInt8] { (0..<n).map { UInt8((v >> (8 * $0)) & 255) } }
let folder = NSTemporaryDirectory() + "loading-\(getpid())"; try! FileManager.default.createDirectory(atPath: folder, withIntermediateDirectories: true)
let samples = (0..<22050).flatMap { little(UInt32(bitPattern: Int32(8000 * sin(Double($0) / 20))), 2) }
var wav = [UInt8]("RIFF".utf8) + little(UInt32(36 + samples.count), 4); wav += Array("WAVEfmt ".utf8) + little(16, 4) + little(1, 2) + little(1, 2); wav += little(44100, 4) + little(88200, 4) + little(2, 2) + little(16, 2) + Array("data".utf8) + little(UInt32(samples.count), 4) + samples
try! Data(wav).write(to: URL(fileURLWithPath: folder + "/tone.wav")); try! Data("no media".utf8).write(to: URL(fileURLWithPath: folder + "/text.wav"))
func time(_ t: CMTime) -> String { "\(t.value)/\(t.timescale) \(t.flags.rawValue)" }
func err(_ e: Error) -> String { let e = e as NSError; return "\(e.domain) \(e.code)" }
func state<R, T>(_ s: AVAsyncProperty<R, T>.Status) -> String { switch s { case .notYetLoaded: "not yet"; case .loading: "loading"; case .loaded: "loaded"; case .failed(let e): "failed " + err(e); @unknown default: "other" } }
print("properties:", AVAsyncProperty<AVAsset, CMTime>.duration, "|", AVAsyncProperty<AVAsset, Bool>.isPlayable, "|", AVAsyncProperty<AVAssetTrack, CGSize>.naturalSize)
Task {
  for name in ["tone.wav", "text.wav", "missing.wav"] {
    print(name); let asset = AVURLAsset(url: URL(fileURLWithPath: folder + "/" + name))
    print(" before:", state(asset.status(of: .duration)), "|", asset.status(of: .duration))
    do { print(" duration", time(try await asset.load(.duration))) } catch { print(" duration:", err(error)) }
    print(" after:", state(asset.status(of: .duration)), state(asset.status(of: .isPlayable)), state(asset.status(of: .tracks)))
    do { let (a, b, c) = try await asset.load(.isPlayable, .preferredTransform, .preferredRate); print(" playable \(a) identity \(b.isIdentity) rate \(c)") } catch { print(" three:", err(error)) }
    do { print(" readable \(try await asset.load(.isReadable)) exportable \(try await asset.load(.isExportable)) protected \(try await asset.load(.hasProtectedContent)) metadata \(try await asset.load(.commonMetadata).count)") } catch { print(" more:", err(error)) }
    do {
      let tracks = try await asset.load(.tracks); print(" tracks", tracks.map { "\($0.mediaType.rawValue) \($0.trackID)" })
      for t in tracks {
        let (size, range, rate, scale) = try await t.load(.naturalSize, .timeRange, .nominalFrameRate, .naturalTimeScale); let (on, kinds, volume) = try await t.load(.isEnabled, .formatDescriptions, .preferredVolume)
        print("  size \(size.width)x\(size.height) from \(time(range.start)) for \(time(range.duration)) rate \(rate) scale \(scale) on \(on) formats \(kinds.count) volume \(volume) data rate \(try await t.load(.estimatedDataRate))")
      }
      print(" of kind", try await asset.loadTracks(withMediaType: .audio).count, try await asset.loadTracks(withMediaType: .video).count)
    } catch { print(" tracks:", err(error)) }
  }
  try? FileManager.default.removeItem(atPath: folder); exit(0)
}
RunLoop.main.run()
