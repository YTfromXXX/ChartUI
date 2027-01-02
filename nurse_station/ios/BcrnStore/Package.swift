// swift-tools-version:5.9
// BcrnStore: stores AWS shot results carefully on the device and checks them. No network, no keys, no third-party packages.
import PackageDescription

let package = Package(
    name: "BcrnStore",
    platforms: [.iOS(.v15), .macOS(.v12)],
    products: [.library(name: "BcrnStore", targets: ["BcrnStore"])],
    targets: [
        .target(name: "BcrnStore"),
        .testTarget(name: "BcrnStoreTests", dependencies: ["BcrnStore"]),
    ]
)
