from flask import current_app


def get_supabase_client():
    url=current_app.config.get("SUPABASE_URL")
    key=current_app.config.get("SUPABASE_PUBLISHABLE_KEY") or current_app.config.get("SUPABASE_ANON_KEY")
    if not url or not key: raise RuntimeError("Set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY.")
    from supabase import create_client
    return create_client(url,key)


def request_email_otp(email,should_create_user=False):
    return get_supabase_client().auth.sign_in_with_otp({"email":email,"options":{"should_create_user":bool(should_create_user)}})


def verify_email_otp(email,token):
    if not isinstance(token,str) or len(token)!=6 or not token.isdigit(): raise ValueError("Enter the six-digit code from your email.")
    response=get_supabase_client().auth.verify_otp({"email":email,"token":token,"type":"email"})
    user=getattr(response,"user",None)
    if user is None:
        auth_session=getattr(response,"session",None); user=getattr(auth_session,"user",None) if auth_session else None
    if user is None or not getattr(user,"id",None): raise ValueError("The code could not be verified. Request a new code.")
    if (getattr(user,"email",None) or email).strip().lower()!=email.strip().lower(): raise ValueError("Verified email does not match this account.")
    return user
