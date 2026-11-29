
from functools import wraps

from flask import abort
from flask_login import current_user


def admin_required(func):
    @wraps(func)
    def decorated_view(*args, **kwargs):

        # Only Admin can access this page
        if not current_user.is_authenticated:
            abort(403)

        if not current_user.is_admin():
            abort(403)

        return func(*args, **kwargs)

    return decorated_view
