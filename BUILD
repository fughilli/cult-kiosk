load(
    "@pypi//:requirements.bzl",
    "requirement",
)
load("@rules_python//python:defs.bzl", "py_binary")
load("@rules_python//python:packaging.bzl", "py_package", "py_wheel")

py_library(
    name = "main",
    srcs = ["main.py"],
    data = [
        ":PixelOperator8.ttf",
        ":wifi_small.gif",
    ],
    deps = [
        ":backend",
        "@rules_python//python/runfiles",
    ],
)

py_package(
    name = "main_pkg",
    deps = [":main"],
)

py_wheel(
    name = "main_wheel",
    distribution = "main_wheel",
    entry_points = {"console_scripts": ["main = main:main"]},
    python_tag = "py3",
    requires = [
        "pygame",
        "qrcode[PIL]",
        "requests",
    ],
    version = "0.0.4",
    deps = [":main_pkg"],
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
