load(
    "@pypi//:requirements.bzl",
    "requirement",
)
load("@rules_python//python:defs.bzl", "py_binary")

py_binary(
    name = "main",
    srcs = ["main.py"],
    data = [":PixelOperator8.ttf"],
    deps = [
        requirement("pygame"),
        requirement("qrcode"),
        "@rules_python//python/runfiles",
    ],
)
