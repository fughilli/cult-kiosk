#!/bin/bash

set -euo pipefail

bazelisk build //:server_wheel
wheel_file="$(bazelisk cquery --output=files :server_wheel)"
wheel_basename="$(basename "${wheel_file}")"

mkdir -p docker_build
cp Dockerfile docker_build
cp "${wheel_file}" docker_build
chmod a+w "docker_build/${wheel_basename}"

cd docker_build

export DOCKER_DEFAULT_PLATFORM=linux/amd64
docker build -t cult_server --build-arg="SERVER_WHEEL_FILE=${wheel_basename}" .
