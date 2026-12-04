import blockchain
import privkeys
import traceback

from multiprocessing import Pipe
from wallet import Wallet
from transaction import verify as verify_tx
from time import sleep
from typing import List
from bc_msg_types import Msg
from random import randint
from math import ceil
from os import urandom


def main(mp: Pipe, nps: List[Pipe], privkeys, id):
    statedb = {}
    wallet = Wallet(privkey0=privkeys[0], privkey1=privkeys[1],
                    privkey2=privkeys[2], privkey3=privkeys[3])
    address = wallet.pubkey
    next_wallet = Wallet()
    bchain = [*blockchain.blockchain]
    balance = 0
    ackcount = 0  # ack that last transaction is ok
    rejected = False
    lasttx = None

    for block in bchain:
        for tx in block:
            if tx["to"] in [*statedb]:
                statedb[tx["to"]]["balance"] += tx["value"]
            else:
                statedb[tx["to"]] = {}
                statedb[tx["to"]]["balance"] = tx["value"]

            statedb[tx["to"]]["pubkey"] = tx["pubkey"]

    balance = statedb[address]["balance"]

    while True:
        try:
            # Receive TXs
            for pipe in nps:
                while pipe.poll():
                    msg = pipe.recv()

                    if msg["type"] == Msg.TX:
                        if verify_tx(msg["data"], statedb):
                            pipe.send({"type": Msg.ACP, "data": ""})
                            statedb[msg["data"]["from"]]["pubkey"] = msg["data"]["pubkey"]
                        else:
                            # print("[Node #{}] ERROR: Invalid TX received".format(id))
                            pipe.send({"type": Msg.DNY, "data": ""})
                    elif msg["type"] == Msg.ACP:
                        ackcount -= 1

                        if ackcount == 0:
                            wallet = next_wallet
                            next_wallet = Wallet()
                            balance -= lasttx["value"]
                            statedb[address]["pubkey"] = lasttx["pubkey"]
                    elif msg["type"] == Msg.DNY:
                        ackcount -= 1
                        if rejected:
                            print("[Node #{}] ERROR: My Transaction got rejected, using fallback key {}".format(id, wallet.curpos))
                            rejected = False

            # Receive TXs / Blocks
            while mp.poll():
                msg = mp.recv()

                if msg["type"] == Msg.TX:
                    if verify_tx(msg["data"], statedb):
                        mp.send({"type": Msg.ACP, "data": ""})
                        statedb[msg["data"]["from"]]["pubkey"] = msg["data"]["pubkey"]
                    else:
                        # print("[Node #{}] ERROR: Invalid TX received".format(id))
                        mp.send({"type": Msg.DNY, "data": ""})
                elif msg["type"] == Msg.ACP:
                    ackcount -= 1

                    if ackcount == 0:
                        wallet = next_wallet
                        next_wallet = Wallet()
                        balance -= lasttx["value"]
                        statedb[address]["pubkey"] = lasttx["pubkey"]
                elif msg["type"] == Msg.DNY:
                    ackcount -= 1
                    if rejected:
                        print("[Node #{}] ERROR: My Transaction got rejected, using fallback key {}".format(id, wallet.curpos))
                        rejected = False
                elif msg["type"] == Msg.BLK:
                    print("[Node #{}] Received a block, updating statedb".format(id))
                    block = msg["data"]
                    # This is just a simulation, so we don't verify the block.
                    # Every transaction has been verified by all members and
                    # no one will ever join this network.
                    bchain += block
                    for tx in block:
                        statedb[tx["from"]]["balance"] -= tx["value"]
                        statedb[tx["to"]]["balance"] += tx["value"]
                        # statedb[tx["from"]]["pubkey"] = tx["pubkey"]

                    balance = statedb[address]["balance"]

            if ackcount <= 0 and balance > 0 and int.from_bytes(urandom(1), "big") % 4 == 1:
                receiver = [*statedb][int.from_bytes(urandom(1), "big") % len(statedb)]
                if int.from_bytes(urandom(1), "big") % 4 == 1:
                    # Invalid tx
                    value = statedb[address]["balance"] + 1
                    rejected = True
                else:
                    value = int.from_bytes(urandom(4), "big") % int(ceil(balance/4))

                tx = wallet.transact(address, receiver, value, next_wallet.pubkey)

                for pipe in nps:
                    pipe.send({"type": Msg.TX, "data": tx})

                mp.send({"type": Msg.TX, "data": tx})
                lasttx = tx
                ackcount = 3
                print("[Node #{}] Sent TX with value {} to {}".format(id, value, hex(int.from_bytes(receiver, "big"))))

            sleep(1)
        except Exception as e:
            print(traceback.format_exc())


if __name__ == "__main__":
    a = Pipe()
    b = Pipe()
    c = Pipe()
    d = Pipe()
    main(a[0], [b[0], c[0], d[0]], privkeys.node0, 0)
