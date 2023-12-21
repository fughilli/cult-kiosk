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

We use Docker images to deploy to Heroku:

1. add heroku remote

```bash
heroku git:remote -a blood-cult-server
```

1. log into heroku and heroku container registry:

```bash
heroku login
heroku container:login
docker login --username=_ --password=$(heroku auth:token) registry.heroku.com
```

2. build, tag, and push the image:

```bash
./build_server_image.sh
docker tag cult_server registry.heroku.com/blood-cult-server/web
docker push registry.heroku.com/blood-cult-server/web
```

3. Set environment variables (only need to do this once for a new heroku app):

```bash
heroku config:set ENV=prod
heroku config:set OPENAI_API_KEY=<OPENAI_API_KEY>
```

4. release the image:

```bash
heroku container:release web
```

5. check the app logs to see if the deployment was successful:

```bash
heroku logs --tail
```
