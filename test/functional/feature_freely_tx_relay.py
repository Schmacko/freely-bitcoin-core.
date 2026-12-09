#!/usr/bin/env python3
# Copyright (c) 2026 The FREELY contributors
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""Exercise peer transaction relay and mempool replacement.

FREELY's current proof-of-work settings are candidate parameters used only
in explicitly gated development modes; they are not production-approved.
This test uses regtest to create spendable test UTXOs without changing those
FREELY candidate consensus parameters. The transaction relay and mempool
validation implementation is inherited from Bitcoin Core; FREELY's separate
loopback-mode tests cover the chain-specific peer boundary.
"""

from decimal import Decimal

from test_framework.blocktools import COINBASE_MATURITY
from test_framework.test_framework import BitcoinTestFramework
from test_framework.util import assert_equal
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

        # Construct two individually valid, opt-in-RBF transactions spending
        # the same confirmed output. The replacement pays a higher fee.
        shared_utxo = wallet.get_utxo(confirmed_only=True)
        accepted = wallet.create_self_transfer(
            utxo_to_spend=shared_utxo,
            sequence=0,
        )
        replacement = wallet.create_self_transfer(
            utxo_to_spend=shared_utxo,
            sequence=0,
            fee=Decimal("0.001"),
        )

        txid = source.sendrawtransaction(accepted["hex"])
        assert_equal(txid, accepted["txid"])

        # Verify actual peer-to-peer relay, not merely local RPC admission.
        self.wait_until(lambda: txid in receiver.getrawmempool(), timeout=30)
        for node in (source, receiver):
            assert_equal(txid in node.getrawmempool(), True)
            entry = node.getmempoolentry(txid)
            assert_equal(entry["vsize"] > 0, True)

        # Replace the transaction at the receiver. The higher-fee replacement
        # must evict the original and then propagate back to the source peer.
        replacement_txid = receiver.sendrawtransaction(replacement["hex"])
        assert_equal(replacement_txid, replacement["txid"])
        self.wait_until(
            lambda: replacement_txid in source.getrawmempool()
            and txid not in source.getrawmempool(),
            timeout=30,
        )

        for node in (source, receiver):
            mempool = set(node.getrawmempool())
            assert_equal(replacement_txid in mempool, True)
            assert_equal(txid in mempool, False)
            entry = node.getmempoolentry(replacement_txid)
            assert_equal(entry["vsize"] > 0, True)

        self.log.info("Peer transaction relay and RBF replacement passed")


if __name__ == "__main__":
    FreelyTransactionRelayTest(__file__).main()
