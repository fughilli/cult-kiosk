# Cult Kiosk

A kiosk for joining the cult!

## Development

### Getting started

Install `bazelisk` and run `./test_install.sh` in terminal. Then install python dependencies with:

> bazel run //third_party:requirements_lock.update

### How to run the server

The server runs on port `5010` on localhost so you can run it via:

> bazelisk run :server

Then open your browser and go to: http://127.0.0.1:5010/ to start a new chat thread.
NOTE: Once you open the window, the URL changes to include `/<thread_id>`. Please just refresh with the thread id in the URL every time you need to check your changes, so we don't create too many new threads.

### Deploy to Heroku

We use Docker images to deploy to Heroku. You need to build the image first by running `./build_server_image.sh` script and then you need to:

1. log into heroku and heroku container registry:

> heroku container:login

> docker login --username=_ --password=$(heroku auth:token) registry.heroku.com

1. tag and push the image:

> docker tag cult_server registry.heroku.com/cult-kiosk/web

> docker push registry.heroku.com/cult-kiosk/web

1. release the image:

> heroku container:release web
