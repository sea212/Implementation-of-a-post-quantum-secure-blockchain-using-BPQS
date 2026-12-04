import blockchain

from privkeys import miner
from wallet import Wallet
from transaction import verify as verify_tx
from time import sleep
from typing import List
from multiprocessing import Pipe
from bc_msg_types import Msg
from random import randint
from os import urandom
from math import ceil


def main(mp: List[Pipe]):
    statedb = {}
    txs = []
    bchain = [*blockchain.blockchain]
    balance = 0
    wallet = Wallet(privkey0=miner[0], privkey1=miner[1],
                    privkey2=miner[2], privkey3=miner[3])
    address = wallet.pubkey
    next_wallet = Wallet()
    treshhold = 10
    # init statedb from genesis block
    for block in bchain:
        for tx in block:
            if tx["to"] in [*statedb]:
                statedb[tx["to"]]["balance"] += tx["value"]
            else:
                statedb[tx["to"]] = {}
                statedb[tx["to"]]["balance"] = tx["value"]

            statedb[tx["to"]]["pubkey"] = tx["pubkey"]

    # print("Statedb initialized:\n" + str(statedb))
    balance = statedb[address]["balance"]

    while True:
        # Receive TXs
        for pipe in mp:
            while pipe.poll():
                msg = pipe.recv()

                if msg["type"] == Msg.TX:
                    if verify_tx(msg["data"], statedb):
                        txs += [msg["data"]]
                        pipe.send({"type": Msg.ACP, "data": ""})
                        statedb[msg["data"]["from"]]["pubkey"] = msg["data"]["pubkey"]
                    else:
                        # print("[MINER] ERROR: Invalid TX received")
                        pipe.send({"type": Msg.DNY, "data": ""})

        # Send tx

        if balance > 0 and int.from_bytes(urandom(1), "big") % 4 == 1:
            receiver = [*statedb][randint(0, len(statedb)-1)]
            value = int.from_bytes(urandom(4), "big") % int(ceil(balance/4))
            tx = wallet.transact(address, receiver, value, next_wallet.pubkey)
            wallet = next_wallet
            next_wallet = Wallet()

            for pipe in mp:
                pipe.send({"type": Msg.TX, "data": tx})

            txs += [tx]
            balance -= value
            print("[MINER] Sent TX with value {} to {}".format(value, hex(int.from_bytes(receiver, "big"))))

        # "Mine" a block
        if len(txs) >= treshhold:
            block = txs[:treshhold]
            bchain += [block]
            txs = txs[treshhold:]

            for tx in block:
                statedb[tx["from"]]["balance"] -= tx["value"]
                statedb[tx["to"]]["balance"] += tx["value"]
                # statedb[tx["from"]]["pubkey"] = tx["pubkey"]

            balance = statedb[address]["balance"]
            print("[MINER] Published a block")

            for pipe in mp:
                pipe.send({"type": Msg.BLK, "data": block})

        sleep(1)


if __name__ == "__main__":
    main([])
