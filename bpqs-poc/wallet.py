import winternitz.signatures
from hashlib import sha256
WOTS = winternitz.signatures.WOTS


class Wallet(object):
    def __init__(self, privkey0=None, privkey1=None,
                 privkey2=None, privkey3=None):
        self.wots = [WOTS(privkey=privkey0), WOTS(privkey=privkey1), WOTS(privkey=privkey2), WOTS(privkey=privkey3)]
        self.pubkeys = []

        for i in range(4):
            sha = sha256()

            for x in self.wots[i].pubkey:
                sha.update(x)

            self.pubkeys += [sha.digest()]

        self.curpos = 0
        sha = sha256((int.from_bytes(self.pubkeys[2], "big") ^
                      int.from_bytes(self.pubkeys[3], "big")).to_bytes(32, "big"))
        lastroot = sha.digest()
        sha = sha256((int.from_bytes(lastroot, "big") ^
                      int.from_bytes(self.pubkeys[1], "big")).to_bytes(32, "big"))
        secondlast = sha.digest()
        sha = sha256((int.from_bytes(secondlast, "big") ^
                      int.from_bytes(self.pubkeys[0], "big")).to_bytes(32, "big"))
        pubkey = sha.digest()
        self.roots = [pubkey, secondlast, lastroot]

    @property
    def pubkey(self):
        return self.roots[0]

    def transact(self, fromm: bytes, to: bytes, value: int, newadr: bytes):
        result = {
            "from": fromm,
            "to": to,
            "value": value,
            "pubkey": newadr,
            "proof": []
        }

        if self.curpos == 0:
            result["proof"] += [self.roots[1]]
            sig = self.wots[0].sign(str(result).encode("utf-8"))
        elif self.curpos == 1:
            result["proof"] += [self.roots[2], self.pubkeys[0]]
            sig = self.wots[1].sign(str(result).encode("utf-8"))
        elif self.curpos == 2:
            result["proof"] += [self.pubkeys[3], self.pubkeys[1], self.pubkeys[0]]
            sig = self.wots[2].sign(str(result).encode("utf-8"))
        else:
            # technically a OTS key could be used multiple times here
            result["proof"] += [self.pubkeys[2], self.pubkeys[1], self.pubkeys[0]]
            sig = self.wots[3].sign(str(result).encode("utf-8"))

        result["signature"] = sig["signature"]
        self.curpos += 1 if self.curpos < 3 else 0
        return result
