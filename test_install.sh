#!/bin/bash

set -euo pipefail

temp_dir="$(mktemp -d)"

wheel_file="$(bazelisk build //:main_wheel)"

(
  cd "${temp_dir}"

  python3 -m venv venv/
  cd venv
  source bin/activate

  python3 -m pip install "${wheel_file}"

  main
)
