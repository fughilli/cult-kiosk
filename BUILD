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
        ":backend",
        "@rules_python//python/runfiles",
    ],
)

filegroup(
  name = "main_zip",
  srcs = [":main"],
  output_group = "python_zip_file",
)


py_binary(
    name = "generate_wifi_gif",
    srcs = [":generate_wifi_gif.py"],
    deps = [
        requirement("pillow"),
    ],
)

py_binary(
    name = "server",
    srcs = ["server.py"],
    deps = [
        requirement("flask"),
        ":applicant",
    ],
)

py_library(
    name = "backend",
    srcs = ["backend.py"],
    deps = [
        requirement("requests"),
        ":applicant",
    ],
)

py_library(
    name = "applicant",
    srcs = ["applicant.py"],
)
