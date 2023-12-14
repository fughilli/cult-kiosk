FROM ubuntu:22.04

ARG SERVER_WHEEL_FILE

RUN apt-get update && apt-get install -y python3 python3-pip && rm -Rf /var/lib/apt/lists/*

COPY $SERVER_WHEEL_FILE /app/

RUN pip install /app/*.whl

EXPOSE 5010

ENTRYPOINT ["server"]
