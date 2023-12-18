#!/bin/bash

docker run -e "OPENAI_API_KEY=$(cat API_KEY)" -p 5010:5010 -it cult_server
