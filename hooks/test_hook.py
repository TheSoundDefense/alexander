from enums.messages import ReturnField
from utils.hooks import Hook

class TestHook(Hook):
    def check(self, userid) -> bool:
        return True

    def respond(self, userid):
        message = ("This is a test hook! It will execute before and after "
                   "every command you execute, until you push the button "
                   "below. Try it!")
        button = self.createHookButton("Dismiss")
        return {
            ReturnField.Message: message,
            ReturnField.Components: [button]
        }

    def callback(self, userid, *args):
        self.dismiss(userid)
        message = "And now you won't see this again!"
        return {ReturnField.Message: message}
