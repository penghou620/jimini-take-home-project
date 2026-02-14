from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any, cast

from flask import Request, current_app, g, request

from jimini_api.core.errors import AuthenticationError
from jimini_api.repositories.interfaces import UserRepository


def require_api_key(view_fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(view_fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        user_repo = _user_repo_from_request(request)
        api_key = request.headers.get("x-api-key")
        if not api_key:
            raise AuthenticationError()

        user = user_repo.get_by_api_key(api_key)
        if user is None:
            raise AuthenticationError()

        g.actor_id = str(user.id)
        return view_fn(*args, **kwargs)

    return wrapper


def _user_repo_from_request(req: Request) -> UserRepository:
    _ = req
    user_repo = current_app.extensions.get("user_repo")
    if user_repo is None:
        msg = "user_repo not initialized"
        raise RuntimeError(msg)
    return cast(UserRepository, user_repo)
