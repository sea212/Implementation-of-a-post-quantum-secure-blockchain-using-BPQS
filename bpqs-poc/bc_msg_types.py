from enum import Enum

class Msg(Enum):
    TX = 0   # Transaction
    BLK = 1  # Block
    ACP = 2  # Accept
    DNY = 3  # Deny
