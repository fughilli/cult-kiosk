load(
    "@pypi//:requirements.bzl",
    "requirement",
)
load("@rules_python//python:defs.bzl", "py_binary")
load("@rules_python//python:packaging.bzl", "py_package", "py_wheel")
load("@io_bazel_rules_docker//container:container.bzl", "container_image")

py_library(
    name = "main",
    srcs = ["main.py"],
    data = [
        ":PixelOperator8.ttf",
        ":wifi_small.gif",
        ":scan_thumb.gif",
    ],
    deps = [
        ":backend",
        ":wheel_resources",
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
    version = "0.0.1",
    deps = [":main_pkg"],
)

filegroup(
    name = "main_zip",
    srcs = [":main"],
    output_group = "python_zip_file",
)

filegroup(
    name = "template_files",
    srcs = glob(["templates/**/*"]),
    visibility = ["//visibility:public"],
)

filegroup(
    name = "static_files",
    srcs = glob(["static/**/*"]),
    visibility = ["//visibility:public"],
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
        requirement("flask_cors"),
        requirement("flask_limiter"),
        ":applicant",
        ":openai_assistant",
    ],
    data = [
        ":template_files",
        ":static_files",
    ],
)

container_image(
    name = "server_image",
    base = "@alpine_linux_amd64//image",
    entrypoint = ["/server"],
    files = [":server"],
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

py_library(
    name = "openai_assistant",
    srcs = ["openai_assistant.py"],
    deps = [
        requirement("openai"),
    ],
)

py_library(
    name = "wheel_resources",
    srcs = [":wheel_resources.py"],
    deps = [
        "@rules_python//python/runfiles",
    ],
)
