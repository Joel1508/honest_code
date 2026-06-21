def get_user_role(roles, user_id):
    """Return the role of user_id, or 'guest' if the user is not in roles."""
    return roles.get(user_id, "guest")
