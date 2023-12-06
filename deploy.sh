#!/bin/bash

set -euo pipefail

bazelisk build :main_wheel

ssh kiosk@kiosk-controller 'bash -c "rm -f /home/kiosk/main_wheel*.whl"'
scp bazel-bin/main_wheel-0.0.1-py3-none-any.whl kiosk@kiosk-controller:~/
ssh kiosk@kiosk-controller 'bash -c "cd app/venv; source bin/activate && python3 -m pip uninstall -y main_wheel && python3 -m pip install ../../main_wheel*.whl"'
