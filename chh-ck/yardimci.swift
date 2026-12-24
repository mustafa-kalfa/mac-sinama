// Ekran yardımcısı: pencereleri listeler, gerçek fare tıklaması yollar, ekran görüntüsündeki yazıyı okur.
// swiftc -O yardimci.swift -o yardimci;  yardimci liste | tikla <x> <y> | oku <png> | guven
import Cocoa
import Vision
func yaz(_ v: Any) { print(String(data: try! JSONSerialization.data(withJSONObject: v), encoding: .utf8)!) }
let a = CommandLine.arguments
switch a.count > 1 ? a[1] : "" {
case "liste":
  let l = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID) as? [[String: Any]] ?? []
  yaz(l.map { w -> [String: Any] in
    let b = w["kCGWindowBounds"] as? [String: Any] ?? [:]
    return ["id": w["kCGWindowNumber"] ?? 0, "pid": w["kCGWindowOwnerPID"] ?? 0, "sahip": w["kCGWindowOwnerName"] ?? "", "ad": w["kCGWindowName"] ?? "", "kat": w["kCGWindowLayer"] ?? 0,
            "x": b["X"] ?? 0, "y": b["Y"] ?? 0, "w": b["Width"] ?? 0, "h": b["Height"] ?? 0]
  })
case "tikla":
  let p = CGPoint(x: Double(a[2])!, y: Double(a[3])!)
  for (t, ms) in [(CGEventType.mouseMoved, 120), (.leftMouseDown, 90), (.leftMouseUp, 60)] {
    CGEvent(mouseEventSource: nil, mouseType: t, mouseCursorPosition: p, mouseButton: .left)!.post(tap: .cghidEventTap); usleep(UInt32(ms * 1000))
  }
case "oku":
  let g = NSImage(contentsOfFile: a[2])!.cgImage(forProposedRect: nil, context: nil, hints: nil)!
  let r = VNRecognizeTextRequest(); r.recognitionLevel = .accurate; r.usesLanguageCorrection = false; r.recognitionLanguages = a.count > 3 ? [a[3]] : ["tr-TR", "en-US"]
  do { try VNImageRequestHandler(cgImage: g).perform([r]) }
  catch { r.usesCPUOnly = true; try? VNImageRequestHandler(cgImage: g).perform([r]) }      // Apple işlemcili sanal Mac'te ekran kartı yoktur
  yaz((r.results ?? []).compactMap { $0.topCandidates(1).first?.string })
case "guven": yaz(["erisilebilirlik": AXIsProcessTrusted(), "ekran": CGPreflightScreenCaptureAccess()])
default: exit(2)
}
