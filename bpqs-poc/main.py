# from argparse import parse_args
from multiprocessing import Pipe
from concurrent.futures import ProcessPoolExecutor
from miner import main as mmain
from node import main as nmain
import privkeys


def main():
    pcount = 4
    """
    args = parse_args()

    if len(args) > 0 and isinstance(args[0], int):
        pcount = args[0] + 1
    """

    with ProcessPoolExecutor(max_workers=pcount) as executor:
        # Create communication channels)
        minerpipes = [Pipe() for i in range(pcount - 1)]
        nodepipes = [Pipe() for i in range(pcount - 1)]
        """
        nodepipes = [[Pipe() for i in range(pcount - 2)]
                     for j in range(pcount - 1)]
        ownerpipes = []
        otherpipes = []

        for pipegroup in nodepipes:
            ownerpipes += [pipe[0] for pipe in pipegroup]
            otherpipes += [pipe[1] for pipe in pipegroup]
        """

        # Create miner
        executor.submit(mmain, [mp[0] for mp in minerpipes])

        # Create node
        executor.submit(nmain, minerpipes[0][1], [nodepipes[1][0], nodepipes[2][0]], privkeys.node0, 0)
        executor.submit(nmain, minerpipes[1][1], [nodepipes[0][0], nodepipes[2][1]], privkeys.node1, 1)
        executor.submit(nmain, minerpipes[2][1], [nodepipes[0][1], nodepipes[1][1]], privkeys.node2, 2)
        """
        # Create nodes
        for i in range(pcount - 1):
            relevant = nodepipes[:i] + nodepipes[i+1:]

            executor.submit(nmain, minerpipes[i][1], ownerpipes[i],
                            [pipe.pop() for pipe in relevant])
            otherpipes = relevant[:i] + nodepipes[i] + relevant[i:]
        """


if __name__ == "__main__":
    main()
