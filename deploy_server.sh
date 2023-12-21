#!/bin/bash

./build_server_image.sh

docker tag cult_server registry.heroku.com/blood-cult-server/web
docker push registry.heroku.com/blood-cult-server/web

heroku git:remote -a blood-cult-server
heroku login
heroku container:login
docker login --username=_ --password=$(heroku auth:token) registry.heroku.com

heroku container:release web
