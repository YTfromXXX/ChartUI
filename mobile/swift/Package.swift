// swift-tools-version:5.9
import PackageDescription

// On Apple platforms CryptoKit is used; on Linux (CI, Codespaces) the open-source swift-crypto provides the same API.
let package = Package(
    name: "Core",
    platforms: [.iOS(.v15), .macOS(.v12)],
    products: [.library(name: "Core", targets: ["Core"])],
    dependencies: [.package(url: "https://github.com/apple/swift-crypto.git", from: "3.0.0")],
    targets: [
        .target(name: "Core", dependencies: [.product(name: "Crypto", package: "swift-crypto", condition: .when(platforms: [.linux]))]),
        .testTarget(name: "CoreTests", dependencies: ["Core"]),
    ]
)
