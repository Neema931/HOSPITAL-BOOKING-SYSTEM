from models import User

def get_user_by_username(username):
    """
    Fetch a user by name. Returns a dictionary with name, password, role.
    """
    user_obj = User.query.filter_by(name=username).first()
    if user_obj:
        return {
            "name": user_obj.name,
            "password": user_obj.password,
            "role": user_obj.role
        }
    return None