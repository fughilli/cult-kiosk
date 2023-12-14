load("@rules_python//python:defs.bzl", "py_binary")
load("@rules_python//python:packaging.bzl", "py_package", "py_wheel")
load("//:defs.bzl", "requirements")

py_library(
    name = "main",
    srcs = ["main.py"],
    data = [
        ":PixelOperator8.ttf",
        ":scan_thumb.gif",
        ":wifi_small.gif",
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
    deps = requirements(["pillow"]),
)

py_library(
    name = "server_lib",
    srcs = ["server.py"],
    data = [
        ":static_files",
        ":template_files",
    ],
    deps = requirements([
        "flask",
        "flask_cors",
        "flask_limiter",
    ]) + [
        ":applicant",
        ":openai_assistant",
    ],
)

py_binary(
    name = "server",
    srcs = [":server_stub.py"],
    main = ":server_stub.py",
    deps = [":server_lib"],
)

py_package(
    name = "server_pkg",
    deps = [":server_lib"],
)

py_wheel(
    name = "server_wheel",
    distribution = "server_wheel",
    entry_points = {"console_scripts": ["server = server:main"]},
    python_tag = "py3",
    requires = [
        "flask",
        "flask_cors",
        "flask_limiter",
        "openai",
    ],
    version = "0.0.1",
    deps = [":server_pkg"],
)

py_library(
    name = "backend",
    srcs = ["backend.py"],
    deps =
        requirements(["requests"]) + [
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
    deps = requirements(["openai"]),
)

py_library(
    name = "wheel_resources",
    srcs = [":wheel_resources.py"],
    deps = [
        "@rules_python//python/runfiles",
    ],
)

config_setting(
    name = "wheel_build",
    values = {
        "define": "wheel_build=true",
    },
)
