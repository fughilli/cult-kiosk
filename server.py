import argparse
import logging
from flask import Flask, render_template, request, jsonify, make_response
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import json
import uuid
import os

import applicant
import openai_assistant

heroku_host="https://blood-cult-server-e99def8e832c.herokuapp.com"

logger = logging.getLogger()
limiter_logger = logging.getLogger("flask-limiter")
limiter_logger.setLevel(logging.DEBUG)

bot = openai_assistant.OpenAIAssistant()

passed_test_queue = {}
accepted_applicants = {}
host = "0.0.0.0"
port = os.environ.get("PORT", "5010")
env = os.environ.get("ENV", "local")

# EB looks for an 'application' callable by default.
application = Flask(__name__)
CORS(application)
limiter = Limiter(
    get_remote_address,
    enabled=True,
    app=application,
    # https://flask-limiter.readthedocs.io/en/stable/strategies.html#rate-limiting-strategies
    strategy="fixed-window",
    application_limits=["100000 per day",
                        "10000 per hour"],  # shared by all endpoints
    application_limits_per_method=True,
    # https://flask-limiter.readthedocs.io/en/stable/recipes.html#meta-limits
    default_limits=["5 per second", "20 per minute", "200 per hour"],
    default_limits_per_method=True,
    storage_uri="memory://",
)


def parse_json(jsonb: bytes):
    json_string = jsonb.decode('utf-8')
    return json.loads(json_string)


# start a chat and fetch the thread
@application.route('/')
@application.route('/<thread_id>', methods=['GET'])
@limiter.limit("5/minute;20/hour")
def load_chat(thread_id=None):
    if thread_id is None:
        thread_id = bot.create_thread()
        logger.info(f"created new thread with id: {thread_id}")
    server_url = f"http://{host}:{port}"
    if env == "prod":
        server_url = heroku_host
    return render_template('index.html',
                           thread_id=thread_id,
                           server_url=server_url)


# send message to a thread
@application.route('/threads/<thread_id>/messages', methods=['POST'])
def send_message(thread_id: str):
    message = request.json.get('message', None)
    if message is None:
        return jsonify({'error': 'message is required'})

    return jsonify({'message': bot.send_message(thread_id, message)})


# get messages on the thread
@application.route('/threads/<thread_id>/messages', methods=['GET'])
def get_messages(thread_id: str):
    return jsonify({'messages': bot.retrieve_thread_messages(thread_id)})


# run a thread
@application.route('/threads/<thread_id>/runs', methods=['POST'])
def run_thread(thread_id: str):
    return jsonify({'run': bot.run_thread(thread_id)})


# check run status
@application.route('/threads/<thread_id>/runs/<run_id>', methods=['GET'])
@limiter.limit("4/second;100/minute;1000/hour;2000/day", override_defaults=True)
def get_thread_run(thread_id: str, run_id: str):
    run = bot.get_run(thread_id, run_id)
    check_for_action_required(thread_id, run)
    return jsonify({'run': bot.encode_run(run)})


# cancel run status
@application.route('/threads/<thread_id>/runs/<run_id>', methods=['DELETE'])
def cancel_thread_run(thread_id: str, run_id: str):
    return jsonify({'run': bot.cancel_run(thread_id, run_id)})


@application.route('/passed')
def passed():
    logger.info(f"/passed invoked, returning: {passed_test_queue}")
    return json.dumps(passed_test_queue, cls=applicant.Encoder)


@application.route('/accepted')
def accepted():
    logger.info(f"/accepted invoked, returning: {accepted_applicants}")
    return json.dumps(accepted_applicants, cls=applicant.Encoder)


@application.route('/accepted_count')
def accepted_count():
    return jsonify({'count': len(accepted_applicants), 'success': True})


@application.route('/accept')
def accept():
    try:
        uuid = request.args.get('uuid')
        logger.info(f"/accept invoked for applicant with uuid {uuid}")
        app = passed_test_queue.pop(uuid)
        logger.info(f"Accepting applicant: {app}")
        accepted_applicants[uuid] = app
        return jsonify(success=True)
    except Exception as e:
        logger.info(f"Failed to accept: {e}")
        return jsonify(success=False)


@application.errorhandler(429)
def ratelimit_handler(e):
    return make_response(
        jsonify(error=f"slow down! rate-limit exceeded: {e.description}"), 429)


@application.errorhandler(Exception)
def handle_exception(e):
    logger.error(e)
    return make_response(jsonify(error=str(e)), 500)


def check_for_action_required(thread_id, run):
    if run.status == "requires_action":
        try:
            tool_call = run.required_action.submit_tool_outputs.tool_calls[0]
            args = json.loads(tool_call.function.arguments)
            if tool_call.function.name == "passed":
                name = args.get("name", None)
                if name is None:
                    raise Exception("name is required")
                queue_applicant(name)
                success = True
        except Exception as ex:
            logger.error(f"failed to take action: {ex}")
            success = False
        finally:
            bot.respond_to_action(thread_id, run.id, tool_call.id, success)


def queue_applicant(name):
    logger.info(f"queue passed for name: {name}")
    app = applicant.Applicant(name=name, uuid=str(uuid.uuid4()))
    logger.info(f"queueing applicant: {app}")
    passed_test_queue[app.uuid] = app


# run the app.
def main():
    global host
    global port

    logging.basicConfig()
    logger.setLevel(logging.INFO)

    parser = argparse.ArgumentParser()
    parser.add_argument("--host",
                        type=str,
                        default=host,
                        help="Where to host the server.")
    parser.add_argument("--port",
                        type=int,
                        default=int(port),
                        help="TCP port to open for the server.")

    args = parser.parse_args()

    # Setting debug to True enables debug output. This line should be
    # removed before deploying a production app.
    application.debug = True
    host = args.host
    port = args.port

    allowed_origins = [
        heroku_host,
        f"http://{host}:{port}",
    ]
    CORS(application, origins=allowed_origins)

    application.run(host=host, port=port)


if __name__ == "__main__":
    main()
