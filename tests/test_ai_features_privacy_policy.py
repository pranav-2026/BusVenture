from app import create_app


def test_privacy_policy_is_public_and_contains_required_information():
    app = create_app()
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    with app.test_client() as client:
        response = client.get('/privacy-policy')
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert 'Privacy Policy' in page
    assert 'email address' in page
    assert 'verification codes' in page
    assert 'ticket documents' in page
    assert 'Mailjet' in page
