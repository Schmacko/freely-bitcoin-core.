// Copyright (c) 2015-present The Bitcoin Core developers
// Distributed under the MIT software license, see the accompanying
// file COPYING or http://www.opensource.org/licenses/mit-license.php.

#include <chain.h>
#include <chainparams.h>
#include <arith_uint256.h>
#include <pow.h>
#include <test/util/random.h>
#include <test/util/common.h>
#include <test/util/setup_common.h>
#include <util/chaintype.h>

#include <boost/test/unit_test.hpp>

#include <vector>

BOOST_FIXTURE_TEST_SUITE(pow_tests, BasicTestingSetup)

/* Test calculation of next difficulty target with no constraints applying */
BOOST_AUTO_TEST_CASE(get_next_work)
{
    const auto chainParams = CreateChainParams(*m_node.args, ChainType::MAIN);
    int64_t nLastRetargetTime = 1261130161; // Block #30240
    CBlockIndex pindexLast;
    pindexLast.nHeight = 32255;
    pindexLast.nTime = 1262152739;  // Block #32255
    pindexLast.nBits = 0x1d00ffff;

    // Here (and below): expected_nbits is calculated in
    // CalculateNextWorkRequired(); redoing the calculation here would be just
    // reimplementing the same code that is written in pow.cpp. Rather than
    // copy that code, we just hardcode the expected result.
    unsigned int expected_nbits = 0x1d00d86aU;
    BOOST_CHECK_EQUAL(CalculateNextWorkRequired(&pindexLast, nLastRetargetTime, chainParams->GetConsensus()), expected_nbits);
    BOOST_CHECK(PermittedDifficultyTransition(chainParams->GetConsensus(), pindexLast.nHeight+1, pindexLast.nBits, expected_nbits));
}

/* Test the constraint on the upper bound for next work */
BOOST_AUTO_TEST_CASE(get_next_work_pow_limit)
{
    const auto chainParams = CreateChainParams(*m_node.args, ChainType::MAIN);
    int64_t nLastRetargetTime = 1231006505; // Block #0
    CBlockIndex pindexLast;
    pindexLast.nHeight = 2015;
    pindexLast.nTime = 1233061996;  // Block #2015
    pindexLast.nBits = 0x1d00ffff;
    unsigned int expected_nbits = 0x1d00ffffU;
    BOOST_CHECK_EQUAL(CalculateNextWorkRequired(&pindexLast, nLastRetargetTime, chainParams->GetConsensus()), expected_nbits);
    BOOST_CHECK(PermittedDifficultyTransition(chainParams->GetConsensus(), pindexLast.nHeight+1, pindexLast.nBits, expected_nbits));
}

/* Test the constraint on the lower bound for actual time taken */
BOOST_AUTO_TEST_CASE(get_next_work_lower_limit_actual)
{
    const auto chainParams = CreateChainParams(*m_node.args, ChainType::MAIN);
    int64_t nLastRetargetTime = 1279008237; // Block #66528
    CBlockIndex pindexLast;
    pindexLast.nHeight = 68543;
    pindexLast.nTime = 1279297671;  // Block #68543
    pindexLast.nBits = 0x1c05a3f4;
    unsigned int expected_nbits = 0x1c0168fdU;
    BOOST_CHECK_EQUAL(CalculateNextWorkRequired(&pindexLast, nLastRetargetTime, chainParams->GetConsensus()), expected_nbits);
    BOOST_CHECK(PermittedDifficultyTransition(chainParams->GetConsensus(), pindexLast.nHeight+1, pindexLast.nBits, expected_nbits));
    // Test that reducing nbits further would not be a PermittedDifficultyTransition.
    unsigned int invalid_nbits = expected_nbits-1;
    BOOST_CHECK(!PermittedDifficultyTransition(chainParams->GetConsensus(), pindexLast.nHeight+1, pindexLast.nBits, invalid_nbits));
}

/* Test the constraint on the upper bound for actual time taken */
BOOST_AUTO_TEST_CASE(get_next_work_upper_limit_actual)
{
    const auto chainParams = CreateChainParams(*m_node.args, ChainType::MAIN);
    int64_t nLastRetargetTime = 1263163443; // NOTE: Not an actual block time
    CBlockIndex pindexLast;
    pindexLast.nHeight = 46367;
    pindexLast.nTime = 1269211443;  // Block #46367
    pindexLast.nBits = 0x1c387f6f;
    unsigned int expected_nbits = 0x1d00e1fdU;
    BOOST_CHECK_EQUAL(CalculateNextWorkRequired(&pindexLast, nLastRetargetTime, chainParams->GetConsensus()), expected_nbits);
    BOOST_CHECK(PermittedDifficultyTransition(chainParams->GetConsensus(), pindexLast.nHeight+1, pindexLast.nBits, expected_nbits));
    // Test that increasing nbits further would not be a PermittedDifficultyTransition.
    unsigned int invalid_nbits = expected_nbits+1;
    BOOST_CHECK(!PermittedDifficultyTransition(chainParams->GetConsensus(), pindexLast.nHeight+1, pindexLast.nBits, invalid_nbits));
}

BOOST_AUTO_TEST_CASE(CheckProofOfWork_test_negative_target)
{
    const auto consensus = CreateChainParams(*m_node.args, ChainType::MAIN)->GetConsensus();
    uint256 hash;
    unsigned int nBits;
    nBits = UintToArith256(consensus.powLimit).GetCompact(true);
    hash = uint256{1};
    BOOST_CHECK(!CheckProofOfWork(hash, nBits, consensus));
}

BOOST_AUTO_TEST_CASE(CheckProofOfWork_test_overflow_target)
{
    const auto consensus = CreateChainParams(*m_node.args, ChainType::MAIN)->GetConsensus();
    uint256 hash;
    unsigned int nBits{~0x00800000U};
    hash = uint256{1};
    BOOST_CHECK(!CheckProofOfWork(hash, nBits, consensus));
}

BOOST_AUTO_TEST_CASE(CheckProofOfWork_test_too_easy_target)
{
    const auto consensus = CreateChainParams(*m_node.args, ChainType::MAIN)->GetConsensus();
    uint256 hash;
    unsigned int nBits;
    arith_uint256 nBits_arith = UintToArith256(consensus.powLimit);
    nBits_arith *= 2;
    nBits = nBits_arith.GetCompact();
    hash = uint256{1};
    BOOST_CHECK(!CheckProofOfWork(hash, nBits, consensus));
}

BOOST_AUTO_TEST_CASE(CheckProofOfWork_test_biger_hash_than_target)
{
    const auto consensus = CreateChainParams(*m_node.args, ChainType::MAIN)->GetConsensus();
    uint256 hash;
    unsigned int nBits;
    arith_uint256 hash_arith = UintToArith256(consensus.powLimit);
    nBits = hash_arith.GetCompact();
    hash_arith *= 2; // hash > nBits
    hash = ArithToUint256(hash_arith);
    BOOST_CHECK(!CheckProofOfWork(hash, nBits, consensus));
}

BOOST_AUTO_TEST_CASE(CheckProofOfWork_test_zero_target)
{
    const auto consensus = CreateChainParams(*m_node.args, ChainType::MAIN)->GetConsensus();
    uint256 hash;
    unsigned int nBits;
    arith_uint256 hash_arith{0};
    nBits = hash_arith.GetCompact();
    hash = ArithToUint256(hash_arith);
    BOOST_CHECK(!CheckProofOfWork(hash, nBits, consensus));
}

BOOST_AUTO_TEST_CASE(GetBlockProofEquivalentTime_test)
{
    const auto chainParams = CreateChainParams(*m_node.args, ChainType::MAIN);
    std::vector<CBlockIndex> blocks(10000);
    for (int i = 0; i < 10000; i++) {
        blocks[i].pprev = i ? &blocks[i - 1] : nullptr;
        blocks[i].nHeight = i;
        blocks[i].nTime = 1269211443 + i * chainParams->GetConsensus().nPowTargetSpacing;
        blocks[i].nBits = 0x207fffff; /* target 0x7fffff000... */
        blocks[i].nChainWork = i ? blocks[i - 1].nChainWork + GetBlockProof(blocks[i - 1]) : arith_uint256(0);
    }

    for (int j = 0; j < 1000; j++) {
        CBlockIndex *p1 = &blocks[m_rng.randrange(10000)];
        CBlockIndex *p2 = &blocks[m_rng.randrange(10000)];
        CBlockIndex *p3 = &blocks[m_rng.randrange(10000)];

        int64_t tdiff = GetBlockProofEquivalentTime(*p1, *p2, *p3, chainParams->GetConsensus());
        BOOST_CHECK_EQUAL(tdiff, p1->GetBlockTime() - p2->GetBlockTime());
    }
}

void sanity_check_chainparams(const ArgsManager& args, ChainType chain_type)
{
    const auto chainParams = CreateChainParams(args, chain_type);
    const auto consensus = chainParams->GetConsensus();

    // hash genesis is correct
    BOOST_CHECK_EQUAL(consensus.hashGenesisBlock, chainParams->GenesisBlock().GetHash());

    // target timespan is an even multiple of spacing
    BOOST_CHECK_EQUAL(consensus.nPowTargetTimespan % consensus.nPowTargetSpacing, 0);

    // genesis nBits is positive, doesn't overflow and is lower than powLimit
    arith_uint256 pow_compact;
    bool neg, over;
    pow_compact.SetCompact(chainParams->GenesisBlock().nBits, &neg, &over);
    BOOST_CHECK(!neg);
    BOOST_CHECK(pow_compact != 0);
    BOOST_CHECK(!over);
    BOOST_CHECK(UintToArith256(consensus.powLimit) >= pow_compact);

    // check max target * 4*nPowTargetTimespan doesn't overflow -- see pow.cpp:CalculateNextWorkRequired()
    if (!consensus.fPowNoRetargeting) {
        arith_uint256 targ_max{UintToArith256(uint256{"ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"})};
        targ_max /= consensus.nPowTargetTimespan*4;
        BOOST_CHECK(UintToArith256(consensus.powLimit) < targ_max);
    }
}

BOOST_AUTO_TEST_CASE(ChainParams_MAIN_sanity)
{
    sanity_check_chainparams(*m_node.args, ChainType::MAIN);
}

BOOST_AUTO_TEST_CASE(ChainParams_REGTEST_sanity)
{
    sanity_check_chainparams(*m_node.args, ChainType::REGTEST);
}

BOOST_AUTO_TEST_CASE(ChainParams_TESTNET_sanity)
{
    sanity_check_chainparams(*m_node.args, ChainType::TESTNET);
}

BOOST_AUTO_TEST_CASE(ChainParams_TESTNET4_sanity)
{
    sanity_check_chainparams(*m_node.args, ChainType::TESTNET4);
}

BOOST_AUTO_TEST_CASE(ChainParams_SIGNET_sanity)
{
    sanity_check_chainparams(*m_node.args, ChainType::SIGNET);
}

BOOST_AUTO_TEST_CASE(freely_candidate_pow_retarget_vectors)
{
    // Exercise the real FREELY candidate parameter object rather than a
    // hand-built copy that could drift away from the offline configuration.
    const auto freely_params{CChainParams::FreelyCandidate()};
    const auto& params{freely_params->GetConsensus()};
    BOOST_CHECK_EQUAL(params.nPowTargetSpacing, 600);
    BOOST_CHECK_EQUAL(params.nPowTargetTimespan, 1'209'600);
    BOOST_CHECK_EQUAL(params.DifficultyAdjustmentInterval(), 2016);
    BOOST_CHECK(!params.fPowAllowMinDifficultyBlocks);
    BOOST_CHECK(params.enforce_BIP94);
    BOOST_CHECK(!params.fPowNoRetargeting);

    auto calculate = [&params](int64_t elapsed, uint32_t last_bits = 0x1c00ffff) {
        // Model the completed interval [height 0, height 2015]. BIP94
        // deliberately reads the first block's nBits, not the final block's.
        std::vector<CBlockIndex> period(2016);
        for (int i = 0; i < 2016; ++i) {
            period[i].nHeight = i;
            period[i].pprev = i == 0 ? nullptr : &period[i - 1];
            period[i].nTime = 1'000'000;
            period[i].nBits = i == 0 ? 0x1c00ffff : last_bits;
        }
        period.back().nTime = 1'000'000 + elapsed;
        CBlockHeader candidate;
        return GetNextWorkRequired(&period.back(), &candidate, params);
    };

    // These vectors use the current candidate FREELY powLimit and the agreed
    // 2016-block / 1,209,600-second adjustment interval. The powLimit remains
    // a candidate and is not approved for production activation.
    BOOST_CHECK_EQUAL(calculate(302'399), 0x1b3fffc0U);
    BOOST_CHECK_EQUAL(calculate(302'400), 0x1b3fffc0U);
    BOOST_CHECK_EQUAL(calculate(1'209'600), 0x1c00ffffU);
    BOOST_CHECK_EQUAL(calculate(4'838'400), 0x1c03fffcU);
    BOOST_CHECK_EQUAL(calculate(4'838'401), 0x1c03fffcU);
}

BOOST_AUTO_TEST_CASE(freely_candidate_genesis_target_matches_effective_pow_limit)
{
    const auto freely_params{CChainParams::FreelyCandidate()};
    const auto& params{freely_params->GetConsensus()};
    const auto genesis_bits{freely_params->GenesisBlock().nBits};

    // Candidate-only invariant: the current powLimit's compact encoding is
    // the candidate genesis target. Consequently, no easier compact target
    // can be produced by retargeting. This is not production approval; the
    // initial difficulty and powLimit still require an explicit final decision.
    BOOST_CHECK_EQUAL(genesis_bits, 0x1d00ffffU);
    BOOST_CHECK_EQUAL(UintToArith256(params.powLimit).GetCompact(), genesis_bits);

    auto calculate = [&params, genesis_bits](int64_t elapsed) {
        std::vector<CBlockIndex> period(2016);
        for (int i = 0; i < 2016; ++i) {
            period[i].nHeight = i;
            period[i].pprev = i == 0 ? nullptr : &period[i - 1];
            period[i].nTime = 1'000'000;
            period[i].nBits = genesis_bits;
        }
        period.back().nTime = 1'000'000 + elapsed;
        CBlockHeader candidate;
        return GetNextWorkRequired(&period.back(), &candidate, params);
    };

    BOOST_CHECK_EQUAL(calculate(302'400), 0x1c3fffc0U);
    BOOST_CHECK_EQUAL(calculate(1'209'600), genesis_bits);
    BOOST_CHECK_EQUAL(calculate(4'838'400), genesis_bits);
}

BOOST_AUTO_TEST_CASE(freely_retargets_only_at_exact_adjustment_boundaries)
{
    const auto freely_params{CChainParams::FreelyCandidate()};
    const auto& params{freely_params->GetConsensus()};

    // Build one complete period plus its following block. The first block
    // carries the BIP94 period target; later blocks carry a harder target.
    std::vector<CBlockIndex> chain(2017);
    for (int i = 0; i < static_cast<int>(chain.size()); ++i) {
        chain[i].nHeight = i;
        chain[i].pprev = i == 0 ? nullptr : &chain[i - 1];
        chain[i].nTime = 1'000'000 + i * params.nPowTargetSpacing;
        chain[i].nBits = i == 0 ? 0x1c00ffff : 0x1b3fffc0;
    }

    // Give the completed period exactly its target elapsed time so the
    // boundary assertion isolates height scheduling from retarget arithmetic.
    chain[2015].nTime = chain[0].nTime + params.nPowTargetTimespan;
    chain[2016].nTime = chain[2015].nTime + params.nPowTargetSpacing;

    CBlockHeader candidate;
    // Candidate height 2015 is not an adjustment boundary.
    BOOST_CHECK_EQUAL(GetNextWorkRequired(&chain[2014], &candidate, params), chain[2014].nBits);

    // Candidate height 2016 is the boundary and uses the first block's
    // period target under BIP94, as covered by the dedicated vector test.
    BOOST_CHECK_EQUAL(GetNextWorkRequired(&chain[2015], &candidate, params), 0x1c00ffffU);

    // Candidate height 2017 is immediately after the boundary and must keep
    // the previous block's target rather than retargeting a second time.
    BOOST_CHECK_EQUAL(GetNextWorkRequired(&chain[2016], &candidate, params), chain[2016].nBits);
}

BOOST_AUTO_TEST_CASE(freely_bip94_preserves_first_block_period_target)
{
    // Simulate a last block that has a harder target than the first block.
    // BIP94 must base the retarget on the first block's target. Use FREELY's
    // current candidate parameters so this regression guards the offline chain.
    const auto freely_params{CChainParams::FreelyCandidate()};
    const auto& params{freely_params->GetConsensus()};
    const auto with_bip94 = [&params] {
        std::vector<CBlockIndex> period(2016);
        for (int i = 0; i < 2016; ++i) {
            period[i].nHeight = i;
            period[i].pprev = i == 0 ? nullptr : &period[i - 1];
            period[i].nTime = 1'000'000;
            period[i].nBits = i == 0 ? 0x1c00ffff : 0x1b3fffc0;
        }
        period.back().nTime = 1'000'000 + 4'838'400;
        CBlockHeader candidate;
        return GetNextWorkRequired(&period.back(), &candidate, params);
    };
    BOOST_CHECK_EQUAL(with_bip94(), 0x1c03fffcU);
}

BOOST_AUTO_TEST_SUITE_END()
