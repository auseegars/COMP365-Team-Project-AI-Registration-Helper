"""Isolated fictional accounts for service and Streamlit tests."""
from secrets import token_urlsafe

from advisor_hub.academic import profile_ids
from advisor_hub.store import Store


def provision_test_accounts(path):
    students = profile_ids()
    mappings = (
        ("student_demo", "student", "SYN-CS-01"),
        ("student_demo_2", "student", "SYN-CS-02"),
        ("advisor_demo", "advisor", None),
        ("limited_advisor", "advisor", None),
    )
    passwords = {username: token_urlsafe(24) for username, _, _ in mappings}
    store = Store(path)
    store.initialize()
    store.provision(students, [(*row, passwords[row[0]]) for row in mappings],
                    [("advisor_demo", student) for student in students] + [("limited_advisor", "SYN-CS-01")])
    return store, passwords


def click(app, label):
    next(button for button in app.button if button.label == label).click().run()
    assert not app.exception


def login(app, username, password):
    app.text_input[0].input(username)
    app.text_input[1].input(password)
    click(app, "Sign in")


def go(app, page):
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception
