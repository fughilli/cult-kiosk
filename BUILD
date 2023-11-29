load(
    "@pypi//:requirements.bzl",
    "requirement",
)
load("@rules_python//python:defs.bzl", "py_binary")

py_binary(
    name = "main",
    srcs = ["main.py"],
    data = [
        ":PixelOperator8.ttf",
        ":wifi_small.gif",
    ],
    deps = [
        requirement("pygame"),
        requirement("qrcode"),
        "@rules_python//python/runfiles",
    ],
)

py_binary(
    name = "generate_wifi_gif",
    srcs = [":generate_wifi_gif.py"],
    deps = [
        requirement("pillow"),
    ],
)
