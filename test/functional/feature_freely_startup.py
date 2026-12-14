# Copyright (c) 2026 The FREELY developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""Verify ordinary FREELY startup is rejected unless an explicit network mode is selected."""

from test_framework.test_framework import BitcoinTestFramework
from test_framework.test_node import ErrorMatch


class FreelyStartupFailClosedTest(BitcoinTestFramework):
    def set_test_params(self):
        self.num_nodes = 1
        # Match TestNode's cookie lookup to the FREELY chain selected at startup.
        self.chain = "freely"
        # Offline development forbids all P2P bind arguments. The functional
        # framework normally injects bind=127.0.0.1 into bitcoin.conf; disable
        # that default here. The explicit public-mode test adds its own loopback
        # bind when it intentionally starts the public-mode node.
        self.bind_to_localhost_only = False
        # The framework starts this node before run_test(); give that initial
        # node an explicit non-public mode, then test fail-closed startup below.
        self.extra_args = [[
            "-freelydev=1",
            "-listen=0",
            "-discover=0",
            "-dnsseed=0",
            "-natpmp=0",
            "-connect=0",
            "-listenonion=0",
        ]]
        self.setup_clean_chain = True

    def run_test(self):
        node = self.nodes[0]
        self.stop_node(0)

        # Deliberately do not pass -listen=0: upstream DEFAULT_LISTEN is true.
        # If FREELY chain selection ever falls through to normal node startup,
        # this test must catch the regression before P2P initialization.
        node.assert_start_raises_init_error(
            # The functional framework initializes a regtest=1 config. Disable
            # that inherited setting before selecting the FREELY chain.
            extra_args=["-regtest=0", "-chain=freely"],
            expected_msg="FREELY startup requires exactly one of -freelydev=1, -freelyprivate=1 or -freelymain=1.",
            match=ErrorMatch.PARTIAL_REGEX,
        )

        # Public mode is explicit and requires a configured bootstrap peer.
        # Bind only to loopback in this test: exercise the public-mode startup
        # and public addnode RPC policy without exposing the test runner.
        node.start(extra_args=[
            "-regtest=0",
            "-chain=freely",
            "-freelymain=1",
            "-addnode=198.51.100.10:49444",
            "-bind=127.0.0.1",
            "-discover=0",
            "-dnsseed=0",
            "-natpmp=0",
            "-listenonion=0",
        ])
        # start() launches bitcoind but does not establish the test RPC client.
        # Wait explicitly before issuing RPC assertions, as start_node() does.
        node.wait_for_rpc_connection()
        assert node.getblockchaininfo()["chain"] == "freely"
        assert node.getblockhash(0) == "0000000000e43054a010a58bde94ce509904f40f697fb874eedd426755cc2f78"
        # Public mode must not inherit the loopback-only addnode RPC guard.
        node.addnode("203.0.113.10:49444", "add")
        node.addnode("203.0.113.10:49444", "remove")
        self.stop_node(0)


if __name__ == "__main__":
    FreelyStartupFailClosedTest(__file__).main()
