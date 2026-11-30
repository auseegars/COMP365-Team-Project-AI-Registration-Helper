"""Streamlit authentication lifecycle. Private widget state is session-local."""
SESSION_KEY = "_aggies_session"


def clear_session(state):
    for key in list(state):
        del state[key]


def sign_in(database, state, username, password):
    sign_out(database, state)
    token = database.login(username, password)
    if token:
        state[SESSION_KEY] = token
    return bool(token)


def sign_out(database, state):
    token = state.get(SESSION_KEY)
    try:
        if token:
            database.logout(token)
    finally:
        clear_session(state)


def authenticated_identity(database, state):
    token = state.get(SESSION_KEY)
    if token is None:
        return None
    identity = database.current_identity(token, touch=True)
    if identity is None:
        sign_out(database, state)
    return identity
