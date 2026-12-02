
from functools import wraps

from flask import abort
from flask_login import current_user


def admin_required(func):
    @wraps(func)
    def decorated_view(*args, **kwargs):

        if not current_user.is_authenticated:
            abort(403)

        if not current_user.is_admin():
            abort(403)

        return func(*args, **kwargs)

    return decorated_view


def permission_required(permission_name):
    """
    Admin has full access.

    Operators must have the requested permission
    assigned by Admin.
    """

    def decorator(func):

        @wraps(func)
        def decorated_view(*args, **kwargs):

            if not current_user.is_authenticated:
                abort(403)

            if current_user.is_admin():
                return func(*args, **kwargs)

            if not current_user.is_operator():
                abort(403)

            if not current_user.has_permission(permission_name):
                abort(403)

            return func(*args, **kwargs)

        return decorated_view

    return decorator
