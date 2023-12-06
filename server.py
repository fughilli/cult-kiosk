from flask import Flask, request, jsonify, make_response
import dataclasses
import json
import uuid

import applicant

passed_test_queue = {"123": applicant.Applicant(name="stanley", uuid="123")}
accepted_applicants = {}

# EB looks for an 'application' callable by default.
application = Flask(__name__)


@application.route('/')
def index():
    return "foo"


@application.route('/passed')
def passed():
    return json.dumps(passed_test_queue, cls=applicant.Encoder)


@application.route('/accepted')
def accepted():
    return json.dumps(accepted_applicants, cls=applicant.Encoder)


@application.route('/accepted_count')
def accepted_count():
    return jsonify({'count': len(accepted_applicants), 'success': True})


@application.route('/accept')
def accept():
    try:
        uuid = request.args.get('uuid')
        applicant = passed_test_queue.pop(uuid)
        accepted_applicants[uuid] = applicant
        return jsonify(success=True)
    except:
        return jsonify(success=False)


@application.route('/queue_passed')
def queue_passed():
    try:
        applicant = applicant.Applicant(name=request.args.get('name'),
                                        uuid=str(uuid.uuid4()))
        passed_test_queue[applicant.uuid] = applicant
        return jsonify(success=True)
    except:
        return jsonify(success=False)


# run the app.
if __name__ == "__main__":
    # Setting debug to True enables debug output. This line should be
    # removed before deploying a production app.
    application.debug = True
    application.run(host='0.0.0.0', port=5000)
