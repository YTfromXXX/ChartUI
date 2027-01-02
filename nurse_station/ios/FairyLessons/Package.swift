// swift-tools-version:5.9
// FairyLessons: the clef arithmetic of the alto-clef lesson as a plain Swift library (no UI, no network, no keys, no third-party packages).
import PackageDescription

let package = Package(
    name: "FairyLessons",
    platforms: [.iOS(.v15), .macOS(.v12)],
    products: [.library(name: "FairyLessons", targets: ["FairyLessons"])],
    targets: [
        .target(name: "FairyLessons"),
        .testTarget(name: "FairyLessonsTests", dependencies: ["FairyLessons"]),
    ]
)
