#!/bin/bash

set -euo pipefail

temp_dir="$(mktemp -d)"

bazelisk build //:main_wheel
wheel_file="$(bazelisk cquery --output=files :main_wheel)"
cp "${wheel_file}" "${temp_dir}"

(
  cd "${temp_dir}"

  python3 -m venv venv/
  cd venv
  source bin/activate

  python3 -m pip install ../*.whl

  main
)

rm -Rf "${temp_dir}"
