from flask import Blueprint, render_template

features = Blueprint('features', __name__)


@features.route('/privacy-policy', methods=['GET'])
def privacy_policy():
    return render_template('features/privacy_policy.html')
