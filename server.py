import argparse
import logging
from flask import Flask, render_template, request, jsonify, make_response
import dataclasses
import json
import uuid

import applicant
import openai_assistant

logger = logging.getLogger()
bot = openai_assistant.OpenAIAssistant()

passed_test_queue = {"123": applicant.Applicant(name="stanley", uuid="123")}
accepted_applicants = {}

# EB looks for an 'application' callable by default.
application = Flask(__name__)

def parse_json(jsonb: bytes):
    json_string = jsonb.decode('utf-8')
    return json.loads(json_string)

# start a chat and fetch the thread
@application.route('/')
@application.route('/threads/<thread_id>', methods=['GET'])
def load_chat(thread_id=None):
    if thread_id is None:
        thread_id = bot.create_thread().id
        logger.info(f"created new thread with id: {thread_id}")
    return render_template('index.html', thread_id=thread_id)

# send message to a thread
@application.route('/threads/<thread_id>/messages', methods=['POST'])
def send_message(thread_id: str):
    # logger.info("request.headers:", request.headers)
    # logger.info(request.get_json().get('message', "no message"))
    message = request.json.get('message', None)
    if message is None:
        return jsonify({'error': 'message is required'})

    return jsonify({'message': bot.send_message(thread_id, message)})

# get messages on the thread
@application.route('/threads/<thread_id>/messages', methods=['GET'])
def get_messages(thread_id: str):
    return jsonify({'messages': bot.retrieve_thread_messages(thread_id)})

# run a thread
@application.route('/threads/<thread_id>/run', methods=['POST'])
def run_thread(thread_id: str):
    return jsonify({'run': bot.run_thread(thread_id)})

# check run status
@application.route('/threads/<thread_id>/runs/<run_id>')
def get_thread_run(thread_id:str, run_id: str):
    return jsonify({'run': bot.get_run(thread_id, run_id)})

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

@application.errorhandler(Exception)
def handle_exception(e):
    return jsonify(error=str(e)), 500

# run the app.
if __name__ == "__main__":
    logging.basicConfig()
    logger.setLevel(logging.INFO)

    parser = argparse.ArgumentParser()
    parser.add_argument("--host",
                        type=str,
                        default="0.0.0.0",
                        help="Where to host the server.")
    parser.add_argument("--port",
                        type=int,
                        default=5000,
                        help="TCP port to open for the server.")

    args = parser.parse_args()

    # Setting debug to True enables debug output. This line should be
    # removed before deploying a production app.
    application.debug = True
    application.run(host=args.host, port=args.port)
