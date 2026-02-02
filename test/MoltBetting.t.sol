// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "forge-std/Test.sol";
import "../src/MoltBetting.sol";
import "@openzeppelin/contracts/token/ERC20/ERC20.sol";

// Mock MOLT token for testing
contract MockMOLT is ERC20 {
    constructor() ERC20("MOLT", "MOLT") {
        _mint(msg.sender, 1_000_000_000 * 10**18);
    }

    function mint(address to, uint256 amount) external {
        _mint(to, amount);
    }
}

contract MoltBettingTest is Test {
    MoltBetting public betting;
    MockMOLT public molt;

    address public owner = address(this);
    address public alice = address(0x1);
    address public bob = address(0x2);
    address public charlie = address(0x3);

    uint256 constant INITIAL_BALANCE = 100_000 * 10**18;

    function setUp() public {
        molt = new MockMOLT();
        betting = new MoltBetting(address(molt));

        // Fund test accounts
        molt.transfer(alice, INITIAL_BALANCE);
        molt.transfer(bob, INITIAL_BALANCE);
        molt.transfer(charlie, INITIAL_BALANCE);

        // Approve betting contract
        vm.prank(alice);
        molt.approve(address(betting), type(uint256).max);
        vm.prank(bob);
        molt.approve(address(betting), type(uint256).max);
        vm.prank(charlie);
        molt.approve(address(betting), type(uint256).max);
    }

    function test_CreateEvent() public {
        uint256 deadline = block.timestamp + 1 hours;
        uint256 eventId = betting.createEvent("Heads or Tails?", deadline);

        assertEq(eventId, 1);

        MoltBetting.BettingEvent memory evt = betting.getEvent(eventId);
        assertEq(evt.id, 1);
        assertEq(evt.description, "Heads or Tails?");
        assertEq(evt.deadline, deadline);
        assertEq(uint256(evt.state), uint256(MoltBetting.EventState.Open));
    }

    function test_PlaceBet() public {
        uint256 deadline = block.timestamp + 1 hours;
        uint256 eventId = betting.createEvent("Heads or Tails?", deadline);

        vm.prank(alice);
        betting.placeBet(eventId, MoltBetting.Side.YES, 10_000 * 10**18);

        MoltBetting.BettingEvent memory evt = betting.getEvent(eventId);
        assertEq(evt.yesPool, 10_000 * 10**18);
        assertEq(evt.noPool, 0);

        (uint256 amount, MoltBetting.Side side, bool hasBet) = betting.getUserBet(eventId, alice);
        assertEq(amount, 10_000 * 10**18);
        assertEq(uint256(side), uint256(MoltBetting.Side.YES));
        assertTrue(hasBet);
    }

    function test_MultipleBets() public {
        uint256 deadline = block.timestamp + 1 hours;
        uint256 eventId = betting.createEvent("Will ETH hit 5K?", deadline);

        vm.prank(alice);
        betting.placeBet(eventId, MoltBetting.Side.YES, 10_000 * 10**18);

        vm.prank(bob);
        betting.placeBet(eventId, MoltBetting.Side.YES, 5_000 * 10**18);

        vm.prank(charlie);
        betting.placeBet(eventId, MoltBetting.Side.NO, 20_000 * 10**18);

        MoltBetting.BettingEvent memory evt = betting.getEvent(eventId);
        assertEq(evt.yesPool, 15_000 * 10**18);
        assertEq(evt.noPool, 20_000 * 10**18);
    }

    function test_ResolveEvent() public {
        uint256 deadline = block.timestamp + 1 hours;
        uint256 eventId = betting.createEvent("Heads or Tails?", deadline);

        vm.prank(alice);
        betting.placeBet(eventId, MoltBetting.Side.YES, 10_000 * 10**18);

        vm.prank(bob);
        betting.placeBet(eventId, MoltBetting.Side.NO, 10_000 * 10**18);

        // Fast forward past deadline
        vm.warp(deadline + 1);

        betting.resolveEvent(eventId, MoltBetting.Side.YES);

        MoltBetting.BettingEvent memory evt = betting.getEvent(eventId);
        assertEq(uint256(evt.state), uint256(MoltBetting.EventState.Resolved));
        assertEq(uint256(evt.winningSide), uint256(MoltBetting.Side.YES));
    }

    function test_ClaimWinnings() public {
        uint256 deadline = block.timestamp + 1 hours;
        uint256 eventId = betting.createEvent("Heads or Tails?", deadline);

        // Alice bets 10K on YES, Bob bets 10K on NO
        vm.prank(alice);
        betting.placeBet(eventId, MoltBetting.Side.YES, 10_000 * 10**18);

        vm.prank(bob);
        betting.placeBet(eventId, MoltBetting.Side.NO, 10_000 * 10**18);

        vm.warp(deadline + 1);
        betting.resolveEvent(eventId, MoltBetting.Side.YES);

        uint256 aliceBalanceBefore = molt.balanceOf(alice);

        vm.prank(alice);
        betting.claimWinnings(eventId);

        uint256 aliceBalanceAfter = molt.balanceOf(alice);

        // Total pool = 20K, burn = 2K (10%), remaining = 18K
        // Alice gets 100% of remaining since she's the only YES bettor
        assertEq(aliceBalanceAfter - aliceBalanceBefore, 18_000 * 10**18);
    }

    function test_ProportionalWinnings() public {
        uint256 deadline = block.timestamp + 1 hours;
        uint256 eventId = betting.createEvent("Will BTC hit 100K?", deadline);

        // Alice: 10K YES, Bob: 5K YES, Charlie: 20K NO
        vm.prank(alice);
        betting.placeBet(eventId, MoltBetting.Side.YES, 10_000 * 10**18);

        vm.prank(bob);
        betting.placeBet(eventId, MoltBetting.Side.YES, 5_000 * 10**18);

        vm.prank(charlie);
        betting.placeBet(eventId, MoltBetting.Side.NO, 20_000 * 10**18);

        vm.warp(deadline + 1);
        betting.resolveEvent(eventId, MoltBetting.Side.YES);

        // Total = 35K, burn = 3.5K, remaining = 31.5K
        // Alice (10K/15K = 66.7%): 21K
        // Bob (5K/15K = 33.3%): 10.5K

        uint256 aliceBalanceBefore = molt.balanceOf(alice);
        uint256 bobBalanceBefore = molt.balanceOf(bob);

        vm.prank(alice);
        betting.claimWinnings(eventId);

        vm.prank(bob);
        betting.claimWinnings(eventId);

        uint256 alicePayout = molt.balanceOf(alice) - aliceBalanceBefore;
        uint256 bobPayout = molt.balanceOf(bob) - bobBalanceBefore;

        assertEq(alicePayout, 21_000 * 10**18);
        assertEq(bobPayout, 10_500 * 10**18);
    }

    function test_BurnAmount() public {
        uint256 deadline = block.timestamp + 1 hours;
        uint256 eventId = betting.createEvent("Test burn", deadline);

        vm.prank(alice);
        betting.placeBet(eventId, MoltBetting.Side.YES, 10_000 * 10**18);

        vm.prank(bob);
        betting.placeBet(eventId, MoltBetting.Side.NO, 10_000 * 10**18);

        vm.warp(deadline + 1);

        uint256 burnBalanceBefore = molt.balanceOf(betting.BURN_ADDRESS());

        betting.resolveEvent(eventId, MoltBetting.Side.YES);

        uint256 burnBalanceAfter = molt.balanceOf(betting.BURN_ADDRESS());

        // 10% of 20K = 2K burned
        assertEq(burnBalanceAfter - burnBalanceBefore, 2_000 * 10**18);
        assertEq(betting.totalBurned(), 2_000 * 10**18);
    }

    function test_CannotBetOppositeSide() public {
        uint256 deadline = block.timestamp + 1 hours;
        uint256 eventId = betting.createEvent("Test", deadline);

        vm.prank(alice);
        betting.placeBet(eventId, MoltBetting.Side.YES, 1_000 * 10**18);

        vm.prank(alice);
        vm.expectRevert(MoltBetting.AlreadyBetOppositeSide.selector);
        betting.placeBet(eventId, MoltBetting.Side.NO, 1_000 * 10**18);
    }

    function test_CanAddToSameSide() public {
        uint256 deadline = block.timestamp + 1 hours;
        uint256 eventId = betting.createEvent("Test", deadline);

        vm.prank(alice);
        betting.placeBet(eventId, MoltBetting.Side.YES, 1_000 * 10**18);

        vm.prank(alice);
        betting.placeBet(eventId, MoltBetting.Side.YES, 2_000 * 10**18);

        (uint256 amount,,) = betting.getUserBet(eventId, alice);
        assertEq(amount, 3_000 * 10**18);
    }

    function test_CancelEvent() public {
        uint256 deadline = block.timestamp + 1 hours;
        uint256 eventId = betting.createEvent("Test", deadline);

        vm.prank(alice);
        betting.placeBet(eventId, MoltBetting.Side.YES, 10_000 * 10**18);

        uint256 aliceBalanceBefore = molt.balanceOf(alice);

        betting.cancelEvent(eventId);

        uint256 aliceBalanceAfter = molt.balanceOf(alice);

        // Alice should get full refund
        assertEq(aliceBalanceAfter - aliceBalanceBefore, 10_000 * 10**18);

        MoltBetting.BettingEvent memory evt = betting.getEvent(eventId);
        assertEq(uint256(evt.state), uint256(MoltBetting.EventState.Cancelled));
    }

    function test_GetActiveEvents() public {
        betting.createEvent("Event 1", block.timestamp + 1 hours);
        betting.createEvent("Event 2", block.timestamp + 2 hours);
        betting.createEvent("Event 3", block.timestamp + 3 hours);

        uint256[] memory active = betting.getActiveEvents();
        assertEq(active.length, 3);

        // Resolve event 2
        vm.warp(block.timestamp + 2 hours + 1);
        betting.resolveEvent(2, MoltBetting.Side.YES);

        active = betting.getActiveEvents();
        assertEq(active.length, 2);
    }

    function test_PlayerStats() public {
        uint256 deadline = block.timestamp + 1 hours;
        uint256 eventId = betting.createEvent("Test", deadline);

        vm.prank(alice);
        betting.placeBet(eventId, MoltBetting.Side.YES, 10_000 * 10**18);

        MoltBetting.PlayerStats memory stats = betting.getPlayerStats(alice);
        assertEq(stats.totalBets, 1);
        assertEq(stats.totalWagered, 10_000 * 10**18);

        vm.prank(bob);
        betting.placeBet(eventId, MoltBetting.Side.NO, 10_000 * 10**18);

        vm.warp(deadline + 1);
        betting.resolveEvent(eventId, MoltBetting.Side.YES);

        vm.prank(alice);
        betting.claimWinnings(eventId);

        stats = betting.getPlayerStats(alice);
        assertEq(stats.wins, 1);
        assertEq(stats.totalWon, 18_000 * 10**18);
    }
}
