class Session:

    def __init__(self):
        self.id = None
        self.username = None
        self.role =  None
        self.fullname = None

    def login(self, id, username, first_name, last_name, role):
        self.id = id
        self.fullname = f"{first_name} {last_name}"
        self.username = username
        self.role = role

    def logout(self):
        self.id = None
        self.fullname = None
        self.username = None
        self.role = None