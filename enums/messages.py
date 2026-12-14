from enum import IntEnum, StrEnum

class CardType(IntEnum):
    Trainer = 5814783
    Battle = 15925312
    Box = 16767542
    Explorer = 7844437
    Pending = 2067276
    Profession = 15414476
    Error = 15548997

class ReturnField(StrEnum):
    Message = "message"
    Components = "components"
    Embeds = "embeds"
    Modal = "modal"
    File = "file"
    OtherPlayerMessages = "playerMessages"
    AdminMessages = "adminMessages"
    LeaderMessages = "leaderMessages"
    BreakAdminMessages = "breakAdminMessages"
    PreserveLastMessage = "preserveLastMessage"
    Announcement = "announcement"
    LabAssistantMessages = "labAssistantMessages"
    Internal = "internal"
