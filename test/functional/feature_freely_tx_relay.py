#!/usr/bin/env python3
# Copyright (c) 2026 The FREELY contributors
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""Exercise peer transaction relay and mempool conflict validation.

FREELY deliberately keeps its production proof-of-work target in private
network mode, so this test uses regtest to create spendable test UTXOs without
changing FREELY consensus parameters. The transaction relay and mempool
validation implementation is inherited from Bitcoin Core; FREELY's separate
loopback-mode tests cover the chain-specific peer boundary.
"""

from decimal import Decimal

from test_framework.blocktools import COINBASE_MATURITY
from test_framework.test_framework import BitcoinTestFramework
from test_framework.util import assert_equal, assert_raises_rpc_error
from test_framework.wallet import MiniWallet


class FreelyTransactionRelayTest(BitcoinTestFramework):
    def set_test_params(self):
        self.num_nodes = 2
        self.setup_clean_chain = True

    def run_test(self):
        source, receiver = self.nodes
        wallet = MiniWallet(source)

        # Fund a deterministic test wallet on regtest, where blocks are
        # intentionally cheap to mine. Both nodes share the normal P2P link.
        self.generate(wallet, COINBASE_MATURITY + 1)
        self.sync_all()

        # Construct two individually valid transactions spending the same
        # confirmed output. Only the first may enter either node's mempool.
        shared_utxo = wallet.get_utxo(confirmed_only=True)
        accepted = wallet.create_self_transfer(utxo_to_spend=shared_utxo)
        conflicting = wallet.create_self_transfer(utxo_to_spend=shared_utxo, fee=Decimal("0.001"))

        txid = source.sendrawtransaction(accepted["hex"])
        assert_equal(txid, accepted["txid"])

        # Verify actual peer-to-peer relay, not merely local RPC admission.
        self.wait_until(lambda: txid in receiver.getrawmempool(), timeout=30)
        for node in (source, receiver):
            assert_equal(txid in node.getrawmempool(), True)
            entry = node.getmempoolentry(txid)
            assert_equal(entry["txid"], txid)
            assert_equal(entry["vsize"] > 0, True)

        # The receiver independently rejects a conflicting spend. Rejection
        # must leave both mempools unchanged and must not relay the conflict.
        assert_raises_rpc_error(
            -26,
            "txn-mempool-conflict",
            receiver.sendrawtransaction,
            conflicting["hex"],
        )
        for node in (source, receiver):
            assert_equal(set(node.getrawmempool()), {txid})

        self.log.info("Peer transaction relay and mempool conflict validation passed")


if __name__ == "__main__":
    FreelyTransactionRelayTest(__file__).main()
