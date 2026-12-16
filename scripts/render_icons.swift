// Run from the repository root with swift scripts/render_icons.swift (macOS).
// Vector artwork uses a 100 x 100 grid. The catalogue reads the actual profile.
import AppKit

typealias Point = NSPoint
typealias Path = NSBezierPath
let white = 0xffffff

func color(_ hex: Int) -> NSColor {
  NSColor(
    srgbRed: CGFloat(hex >> 16) / 255, green: CGFloat((hex >> 8) & 255) / 255,
    blue: CGFloat(hex & 255) / 255, alpha: 1)
}

func render(_ width: Int, _ height: Int, to file: String, draw: () throws -> Void) throws {
  let bitmap = NSBitmapImageRep(
    bitmapDataPlanes: nil, pixelsWide: width, pixelsHigh: height,
    bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
    colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
  NSGraphicsContext.saveGraphicsState()
  defer { NSGraphicsContext.restoreGraphicsState() }
  let ctx = NSGraphicsContext(bitmapImageRep: bitmap)!.cgContext
  NSGraphicsContext.current = NSGraphicsContext(cgContext: ctx, flipped: true)
  ctx.translateBy(x: 0, y: CGFloat(height))
  ctx.scaleBy(x: 1, y: -1)
  ctx.interpolationQuality = .high
  try draw()
  let url = URL(fileURLWithPath: file)
  let data = bitmap.representation(using: .png, properties: [:])!
  if (try? Data(contentsOf: url)) != data { try data.write(to: url, options: .atomic) }
}

func fill(_ path: Path, _ hex: Int) {
  color(hex).setFill()
  path.fill()
}

func stroke(_ path: Path, _ hex: Int, _ width: CGFloat, round: Bool = true) {
  color(hex).setStroke()
  path.lineWidth = width
  path.lineJoinStyle = .round
  path.lineCapStyle = round ? .round : .butt
  path.stroke()
}

func line(_ coords: CGFloat...) -> Path {
  let path = Path()
  path.move(to: Point(x: coords[0], y: coords[1]))
  for i in stride(from: 2, to: coords.count, by: 2) {
    path.line(to: Point(x: coords[i], y: coords[i + 1]))
  }
  return path
}

func dot(_ x: CGFloat, _ y: CGFloat, _ r: CGFloat) -> Path {
  Path(ovalIn: NSRect(x: x - r, y: y - r, width: r * 2, height: r * 2))
}

func repeatAroundCenter(_ count: Int, draw: () -> Void) {
  let ctx = NSGraphicsContext.current!.cgContext
  ctx.saveGState()
  ctx.translateBy(x: 50, y: 50)
  for _ in 0..<count {
    draw()
    ctx.rotate(by: 2 * .pi / CGFloat(count))
  }
  ctx.restoreGState()
}

func icon(_ name: String, _ start: Int, _ end: Int, draw: () -> Void) throws {
  try render(144, 144, to: "icons/\(name).png") {
    NSGraphicsContext.current!.cgContext.scaleBy(x: 1.44, y: 1.44)
    let tile = Path(
      roundedRect: NSRect(x: 0, y: 0, width: 100, height: 100), xRadius: 25, yRadius: 25)
    NSGradient(starting: color(start), ending: color(end))!.draw(in: tile, angle: 60)
    draw()
  }
}

try icon("openai", 0x13b897, 0x007866) {
  repeatAroundCenter(6) {
    let arm = line(0, -12, 10.392, -6, 10.392, 18, 0, 24)
    arm.curve(
      to: Point(x: -25, y: 8.5), controlPoint1: Point(x: -11, y: 30.35),
      controlPoint2: Point(x: -25, y: 22))
    stroke(arm, white, 4.9)
  }
}

try icon("gemini", 0x283a81, 0x101931) {
  let star = Path()
  star.move(to: Point(x: 50, y: 10))
  for (x, y, a, b, c, d): (CGFloat, CGFloat, CGFloat, CGFloat, CGFloat, CGFloat) in [
    (90, 50, 54, 36, 64, 46), (50, 90, 64, 54, 54, 64),
    (10, 50, 46, 64, 36, 54), (50, 10, 36, 46, 46, 36),
  ] {
    star.curve(
      to: Point(x: x, y: y), controlPoint1: Point(x: a, y: b), controlPoint2: Point(x: c, y: d))
  }
  NSGradient(colors: [0x51e1ff, 0x94aaff, 0xff99dc].map(color))!.draw(in: star, angle: 30)
}

try icon("claude", 0xe88960, 0xc55432) {
  repeatAroundCenter(12) {
    fill(line(-4, 0, -2, -32, 3, -35, 4, 0), white)
  }
}

try icon("copilot", 0x233655, 0x11182b) {
  func ribbon(_ points: [(CGFloat, CGFloat)], _ colors: [Int]) {
    let p = Path()
    p.move(to: Point(x: points[0].0, y: points[0].1))
    for (x, y) in points.dropFirst() { p.line(to: Point(x: x, y: y)) }
    p.lineWidth = 18
    p.lineJoinStyle = .round
    let c = NSGraphicsContext.current!.cgContext
    c.saveGState()
    p.addClipIfStroked(in: c)
    NSGradient(colors: colors.map(color))!.draw(in: p.bounds.insetBy(dx: -12, dy: -12), angle: 70)
    c.restoreGState()
  }
  ribbon([(32, 29), (54, 29), (68, 71)], [0x38ebbf, 0x38a3ff, 0x7852fa])
  ribbon([(25, 61), (35, 29)], [0x35e6ce, 0x2386ff])
  ribbon([(25, 61), (47, 61), (54, 39), (75, 39)], [0x2d8bfb, 0xb861ff, 0xff5ba3])
  ribbon([(75, 39), (65, 71), (43, 71)], [0xff5992, 0xff9a47, 0xffd749])
}

extension NSBezierPath {
  func addClipIfStroked(in ctx: CGContext) {
    ctx.addPath(
      cgPath.copy(strokingWithWidth: lineWidth, lineCap: .round, lineJoin: .round, miterLimit: 1))
    ctx.clip()
  }
}

try icon("meta-ai", 0x378cff, 0x1245d6) {
  let loop = line(50, 50)
  for (x, y, a, b, c, d): (CGFloat, CGFloat, CGFloat, CGFloat, CGFloat, CGFloat) in [
    (30, 31, 42, 38, 38, 31), (24, 69, 16, 31, 6, 69), (50, 50, 35, 69, 43, 60),
    (70, 31, 58, 38, 62, 31), (76, 69, 84, 31, 94, 69), (50, 50, 65, 69, 57, 60),
  ] {
    loop.curve(
      to: Point(x: x, y: y), controlPoint1: Point(x: a, y: b), controlPoint2: Point(x: c, y: d))
  }
  stroke(loop, white, 9.5)
}

try icon("perplexity", 0x204449, 0x091f26) {
  let mint = 0x93f2eb
  for p in [
    line(50, 13, 50, 87), line(27, 37, 27, 17, 50, 37, 73, 17, 73, 37),
    line(27, 66, 17, 66, 17, 37, 83, 37, 83, 66, 73, 66),
    line(50, 37, 27, 58, 27, 81, 50, 61, 73, 81, 73, 58, 50, 37),
  ] {
    stroke(p, mint, 4.4)
  }
}

try icon("mistral", 0x34251f, 0x18120f) {
  let rows = ["#...#", "##.##", "#####", "#.#.#", "#...#"]
  let inks = [0xffde57, 0xffb232, 0xff8729, 0xff5d26, 0xfa382c]
  for (row, cells) in rows.enumerated() {
    for (col, pixel) in cells.enumerated() where pixel == "#" {
      fill(Path(rect: NSRect(x: 15 + 14 * col, y: 15 + 14 * row, width: 14, height: 14)), inks[row])
    }
  }
}

try icon("grok", 0x34363d, 0x08090d) {
  let arc = Path()
  arc.appendArc(withCenter: Point(x: 50, y: 50), radius: 27, startAngle: -23, endAngle: 293)
  stroke(arc, white, 7.5, round: false)
  fill(line(15, 85, 44, 47, 85, 15, 54, 54), white)
}

try icon("poe", 0x9863ff, 0x5525ca) {
  fill(
    Path(roundedRect: NSRect(x: 16, y: 22, width: 68, height: 50), xRadius: 22, yRadius: 22), white)
  fill(line(30, 62, 27, 84, 55, 67), white)
  for x: CGFloat in [34, 50, 66] { fill(dot(x, 47, 5), 0x6b3bdf) }
}

try icon("apple-intelligence", 0x25244c, 0x0c1227) {
  let ring = Path()
  for i in 0..<192 {
    let angle = CGFloat(i) * .pi / 96
    let radius = 32 + 3.8 * cos(8 * angle)
    let point = Point(x: 50 + radius * cos(angle), y: 50 + radius * sin(angle))
    if i == 0 { ring.move(to: point) } else { ring.line(to: point) }
  }
  ring.close()
  ring.lineWidth = 8.5
  let ctx = NSGraphicsContext.current!.cgContext
  ctx.saveGState()
  ring.addClipIfStroked(in: ctx)
  NSGradient(colors: [0x50e7ff, 0x858eff, 0xe47bff, 0xff739d, 0xffbd62].map(color))!
    .draw(in: ring.bounds, angle: -36)
  ctx.restoreGState()
  repeatAroundCenter(4) {
    let ray = line(0, 0, 0, -19)
    ray.curve(
      to: Point(x: 19, y: 0), controlPoint1: Point(x: 2.5, y: -6),
      controlPoint2: Point(x: 6, y: -2.5))
    fill(ray, white)
  }
}

try icon("github", 0x373e4b, 0x11151e) {
  let cat = line(22, 39, 23, 21, 40, 28)
  cat.curve(
    to: Point(x: 60, y: 28), controlPoint1: Point(x: 46, y: 26), controlPoint2: Point(x: 54, y: 26))
  cat.line(to: Point(x: 77, y: 21))
  cat.line(to: Point(x: 78, y: 39))
  cat.curve(
    to: Point(x: 60, y: 68), controlPoint1: Point(x: 86, y: 55), controlPoint2: Point(x: 77, y: 66))
  cat.curve(
    to: Point(x: 40, y: 68), controlPoint1: Point(x: 64, y: 88), controlPoint2: Point(x: 36, y: 88))
  cat.curve(
    to: Point(x: 22, y: 39), controlPoint1: Point(x: 23, y: 66), controlPoint2: Point(x: 14, y: 55))
  fill(cat, white)
  let tail = line(44, 75)
  tail.curve(
    to: Point(x: 17, y: 65), controlPoint1: Point(x: 24, y: 80), controlPoint2: Point(x: 29, y: 67))
  stroke(tail, white, 5)
}

try icon("google", 0xffffff, 0xe2edff) {
  for (a, b, ink): (CGFloat, CGFloat, Int) in [
    (40, 146, 0x16a655), (145, 215, 0xfab800),
    (214, 316, 0xe94235), (-1, 41, 0x377df4),
  ] {
    let arc = Path()
    arc.appendArc(withCenter: Point(x: 50, y: 50), radius: 27, startAngle: a, endAngle: b)
    stroke(arc, ink, 13.5, round: false)
  }
  fill(Path(rect: NSRect(x: 50, y: 44, width: 33.7, height: 12.7)), 0x377df4)
}

try icon("dev-global", 0x377fe4, 0x1640a6) {
  stroke(line(30, 34, 14, 50, 30, 66), white, 7)
  stroke(line(70, 34, 86, 50, 70, 66), white, 7)
  stroke(line(57, 23, 43, 77), 0x9afafe, 7)
}

try icon("social-global", 0x1eadd2, 0x244ab5) {
  fill(dot(63, 57, 23), 0xa2eaff)
  fill(line(76, 65, 82, 84, 60, 75), 0xa2eaff)
  fill(dot(41, 41, 27), white)
  fill(line(22, 52, 17, 74, 43, 64), white)
  stroke(line(30, 41, 52, 41), 0x207bc1, 5.5)
}

// Show the same icon URLs, names and menu order as the profile.
let profile = try String(contentsOfFile: "Surge.conf", encoding: .utf8)
var groups = [String: [(String, String)]]()
for line in profile.components(separatedBy: "\n") where line.contains(", category=") {
  let fields = line.components(separatedBy: ", ")
  let name = fields[0].components(separatedBy: " = ")[0]
  let category = fields.first { $0.hasPrefix("category=") }!.dropFirst(9)
  let file = fields.first { $0.hasPrefix("icon-url=") }!.split(separator: "/").last!
  groups[String(category), default: []].append((name, "icons/" + file))
}

func label(_ text: String, _ x: CGFloat, _ y: CGFloat, heading: Bool = false) {
  let attributes: [NSAttributedString.Key: Any] = [
    .font: NSFont.systemFont(ofSize: heading ? 32 : 26, weight: heading ? .semibold : .medium),
    .foregroundColor: color(0x222e40),
  ]
  let width = (text as NSString).size(withAttributes: attributes).width
  (text as NSString).draw(
    at: Point(x: heading ? x : x - width / 2, y: y), withAttributes: attributes)
}

func section(_ name: String, _ x: CGFloat, _ y: CGFloat, _ width: CGFloat) {
  let entries = groups.removeValue(forKey: name)!
  let step = width / CGFloat(entries.count)
  label(name, x + 10, y, heading: true)
  for (i, entry) in entries.enumerated() {
    let cx = x + (CGFloat(i) + 0.5) * step
    let image = NSImage(contentsOfFile: entry.1)!
    image.draw(
      in: NSRect(x: cx - 58, y: y + 68, width: 116, height: 116), from: .zero,
      operation: .sourceOver, fraction: 1, respectFlipped: true, hints: nil)
    label(entry.0, cx, y + 199)
  }
}

try render(2160, 1140, to: "docs/policy-icons.png") {
  fill(Path(rect: NSRect(x: 0, y: 0, width: 2160, height: 1140)), 0xf7f8fa)
  section("General", 45, 32, 2070)
  section("AI Providers", 45, 312, 2070)
  section("Media", 45, 592, 1380)
  section("Social & Payments", 1425, 592, 690)
  section("Dev & Platforms", 45, 872, 2070)
  for y: CGFloat in [290, 570, 850] { stroke(line(55, y, 2105, y), 0xd9dfe7, 2) }
  stroke(line(1409, 604, 1409, 816), 0xd9dfe7, 2)
  precondition(groups.isEmpty, "有未收录的分类")
}
