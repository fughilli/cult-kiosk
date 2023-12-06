import argparse
import logging
from flask import Flask, render_template, request, jsonify, make_response
import dataclasses
import json
import uuid

import applicant

logger = logging.getLogger()

passed_test_queue = {"123": applicant.Applicant(name="stanley", uuid="123")}
accepted_applicants = {}

# EB looks for an 'application' callable by default.
application = Flask(__name__)

@application.route('/')
@application.route('/<username>')
def index(username="Cult Prospect"):
    return render_template('index.html', username=username)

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
