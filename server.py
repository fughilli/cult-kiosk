import argparse
import logging
from flask import Flask, render_template, request, jsonify, make_response
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import json
import uuid

import applicant
import openai_assistant

logger = logging.getLogger()
limiter_logger = logging.getLogger("flask-limiter")
limiter_logger.setLevel(logging.DEBUG) # restrict to only error level

bot = openai_assistant.OpenAIAssistant()

passed_test_queue = {"123": applicant.Applicant(name="stanley", uuid="123")}
accepted_applicants = {}
host = "0.0.0.0"
port = 5000

# EB looks for an 'application' callable by default.
application = Flask(__name__)
CORS(application)
limiter = Limiter(
    get_remote_address,
    enabled=True,
    app=application,
    # https://flask-limiter.readthedocs.io/en/stable/strategies.html#rate-limiting-strategies
    strategy="fixed-window",
    application_limits=["100000 per day", "10000 per hour"], # shared by all endpoints
    application_limits_per_method=True,
    # https://flask-limiter.readthedocs.io/en/stable/recipes.html#meta-limits
    default_limits=["3 per second", "10 per minute", "100 per hour"],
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
    return render_template('index.html', thread_id=thread_id, server_url=server_url)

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
@limiter.limit("2/second;60/minute;1000/hour;2000/day", override_defaults=True)
def get_thread_run(thread_id:str, run_id: str):
    return jsonify({'run': bot.get_run(thread_id, run_id)})

# cancel run status
@application.route('/threads/<thread_id>/runs/<run_id>', methods=['DELETE'])
def cancel_thread_run(thread_id:str, run_id: str):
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
        applicant = passed_test_queue.pop(uuid)
        logger.info(f"Accepting applicant: {applicant}")
        accepted_applicants[uuid] = applicant
        return jsonify(success=True)
    except Exception as e:
        logger.info(f"Failed to accept: {e}")
        return jsonify(success=False)


@application.route('/queue_passed')
def queue_passed():
    try:
        logger.info(f"/queue_passed with args {request.args}")
        applicant = applicant.Applicant(name=request.args.get('name'),
                                        uuid=str(uuid.uuid4()))
        logger.info(f"Queueing applicant: {applicant}")
        passed_test_queue[applicant.uuid] = applicant
        return jsonify(success=True)
    except:
        return jsonify(success=False)

@application.errorhandler(429)
def ratelimit_handler(e):
    return make_response(jsonify(error=f"slow down! rate-limit exceeded: {e.description}"), 429)

@application.errorhandler(Exception)
def handle_exception(e):
    logger.error(e)
    return make_response(jsonify(error=str(e)), 500)

# run the app.
if __name__ == "__main__":
    logging.basicConfig()
    logger.setLevel(logging.INFO)

    parser = argparse.ArgumentParser()
    parser.add_argument("--host",
                        type=str,
                        default=host,
                        help="Where to host the server.")
    parser.add_argument("--port",
                        type=int,
                        default=port,
                        help="TCP port to open for the server.")

    args = parser.parse_args()

    # Setting debug to True enables debug output. This line should be
    # removed before deploying a production app.
    application.debug = True
    host = args.host
    port = args.port

    allowed_origins = [
        # "https://subdomain.example.com"
        f"http://{host}:{port}",
    ]
    CORS(application, origins=allowed_origins)
    
    application.run(host=host, port=port)
