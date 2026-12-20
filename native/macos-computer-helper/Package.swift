// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "KoreCodeComputerHelper",
    platforms: [.macOS(.v13)],
    products: [
        .library(name: "KoreCodeComputerCore", targets: ["KoreCodeComputerCore"]),
        .executable(name: "korecode-computer-helper", targets: ["KoreCodeComputerHelper"]),
    ],
    targets: [
        .target(name: "KoreCodeComputerCore"),
        .executableTarget(name: "KoreCodeComputerHelper", dependencies: ["KoreCodeComputerCore"]),
        .testTarget(name: "KoreCodeComputerCoreTests", dependencies: ["KoreCodeComputerCore"]),
    ]
)

