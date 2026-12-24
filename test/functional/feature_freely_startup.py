# Copyright (c) 2026 The FREELY developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""Verify FREELY startup remains fail-closed until production identity approval."""

from test_framework.test_framework import BitcoinTestFramework
from test_framework.test_node import ErrorMatch


class FreelyStartupFailClosedTest(BitcoinTestFramework):
    def set_test_params(self):
        self.num_nodes = 1
        # Match TestNode's cookie lookup to the FREELY chain selected at startup.
        self.chain = "freely"
        # Offline development forbids all P2P bind arguments. The functional
        # framework normally injects bind=127.0.0.1 into bitcoin.conf; disable
        # that default here.
        self.bind_to_localhost_only = False
        # The framework starts this node before run_test(); give that initial
        # node an explicit offline development mode, then test fail-closed startup below.
        self.extra_args = [[
            "-freelydev=1",
            "-listen=0",
            "-discover=0",
            "-dnsseed=0",
            "-natpmp=0",
            # BitcoinTestFramework writes connect=0 to bitcoin.conf when
            # disable_autoconnect is enabled (the default). Do not duplicate it
            # here: FREELY deliberately rejects repeated -connect values.
            "-listenonion=0",
        ]]
        self.setup_clean_chain = True

    def run_test(self):
        node = self.nodes[0]
        self.stop_node(0)

        # The test framework's config already selects FREELY. Do not pass
        # -regtest=0: ArgsManager treats even an explicitly false chain selector
        # as set, which conflicts with the configured -freely=1 selector.
        # Deliberately omit -listen=0 so an accidental fall-through to normal
        # startup would be caught before P2P initialization.
        node.assert_start_raises_init_error(
            extra_args=[],
            expected_msg="FREELY startup requires exactly one of -freelydev=1 or -freelyprivate=1.",
            match=ErrorMatch.PARTIAL_REGEX,
        )

        # The same configured FREELY chain is retained while testing the
        # reserved public-mode flag. No additional chain selector is needed.
        node.assert_start_raises_init_error(
            extra_args=["-freelymain=1"],
            expected_msg="FREELY public startup is disabled pending explicit production consensus and network identity approval.",
            match=ErrorMatch.PARTIAL_REGEX,
        )


if __name__ == "__main__":
    FreelyStartupFailClosedTest(__file__).main()
