// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/// @title MoltBetting - Parimutuel prediction markets for AI agents
/// @notice Agents bet $MOLT on YES/NO events. Winners split losers' pool. 10% burned.
contract MoltBetting is Ownable, ReentrancyGuard {
    using SafeERC20 for IERC20;

    // ============ Constants ============
    IERC20 public immutable moltToken;
    address public constant BURN_ADDRESS = 0x000000000000000000000000000000000000dEaD;
    uint256 public constant PROTOCOL_FEE_BPS = 1000; // 10%
    uint256 public constant BPS_DENOMINATOR = 10000;

    // ============ Enums ============
    enum Side { YES, NO }
    enum EventState { Open, Resolved, Cancelled }

    // ============ Structs ============
    struct BettingEvent {
        uint256 id;
        string description;
        address creator;
        uint256 deadline;
        uint256 yesPool;
        uint256 noPool;
        Side winningSide;
        EventState state;
        uint256 createdAt;
        uint256 resolvedAt;
    }

    struct Bet {
        address bettor;
        uint256 amount;
        Side side;
        bool claimed;
    }

    struct PlayerStats {
        uint256 totalBets;
        uint256 wins;
        uint256 losses;
        uint256 totalWagered;
        uint256 totalWon;
    }

    // ============ State ============
    uint256 public eventCounter;
    uint256 public totalEventsResolved;
    uint256 public totalVolume;
    uint256 public totalBurned;

    mapping(uint256 => BettingEvent) public events;
    mapping(uint256 => Bet[]) internal _eventBets;
    mapping(uint256 => mapping(address => uint256)) public userBetAmount;
    mapping(uint256 => mapping(address => Side)) public userBetSide;
    mapping(uint256 => mapping(address => bool)) public userHasBet;
    mapping(uint256 => mapping(address => bool)) public userHasClaimed;
    mapping(address => PlayerStats) public playerStats;
    mapping(address => bool) public approvedCreators;

    // ============ Events ============
    event EventCreated(uint256 indexed eventId, string description, uint256 deadline, address creator);
    event BetPlaced(uint256 indexed eventId, address indexed bettor, Side side, uint256 amount);
    event EventResolved(uint256 indexed eventId, Side winningSide, uint256 totalPool, uint256 burned);
    event WinningsClaimed(uint256 indexed eventId, address indexed bettor, uint256 payout);
    event EventCancelled(uint256 indexed eventId);
    event CreatorApproved(address indexed creator, bool approved);

    // ============ Errors ============
    error EventNotOpen();
    error EventNotResolved();
    error DeadlinePassed();
    error DeadlineNotPassed();
    error InvalidDeadline();
    error InvalidAmount();
    error AlreadyBetOppositeSide();
    error NotAWinner();
    error AlreadyClaimed();
    error NothingToClaim();
    error NotAuthorizedCreator();
    error NoPool();

    // ============ Constructor ============
    constructor(address _moltToken) Ownable(msg.sender) {
        moltToken = IERC20(_moltToken);
        approvedCreators[msg.sender] = true;
    }

    // ============ Modifiers ============
    modifier onlyApprovedCreator() {
        if (!approvedCreators[msg.sender] && msg.sender != owner()) {
            revert NotAuthorizedCreator();
        }
        _;
    }

    // ============ Admin Functions ============
    function setApprovedCreator(address creator, bool approved) external onlyOwner {
        approvedCreators[creator] = approved;
        emit CreatorApproved(creator, approved);
    }

    // ============ Core Functions ============

    /// @notice Create a new betting event
    /// @param description The event description/question
    /// @param deadline Unix timestamp when betting closes
    /// @return eventId The ID of the created event
    function createEvent(string calldata description, uint256 deadline)
        external
        onlyApprovedCreator
        returns (uint256 eventId)
    {
        if (deadline <= block.timestamp) revert InvalidDeadline();

        eventId = ++eventCounter;

        events[eventId] = BettingEvent({
            id: eventId,
            description: description,
            creator: msg.sender,
            deadline: deadline,
            yesPool: 0,
            noPool: 0,
            winningSide: Side.YES, // default, only matters after resolution
            state: EventState.Open,
            createdAt: block.timestamp,
            resolvedAt: 0
        });

        emit EventCreated(eventId, description, deadline, msg.sender);
    }

    /// @notice Place a bet on an event
    /// @param eventId The event to bet on
    /// @param side YES or NO
    /// @param amount Amount of MOLT to bet
    function placeBet(uint256 eventId, Side side, uint256 amount) external nonReentrant {
        BettingEvent storage evt = events[eventId];

        if (evt.state != EventState.Open) revert EventNotOpen();
        if (block.timestamp >= evt.deadline) revert DeadlinePassed();
        if (amount == 0) revert InvalidAmount();

        // Check if user already bet on opposite side
        if (userHasBet[eventId][msg.sender] && userBetSide[eventId][msg.sender] != side) {
            revert AlreadyBetOppositeSide();
        }

        // Transfer MOLT from bettor
        moltToken.safeTransferFrom(msg.sender, address(this), amount);

        // Update pools
        if (side == Side.YES) {
            evt.yesPool += amount;
        } else {
            evt.noPool += amount;
        }

        // Track user bet
        if (!userHasBet[eventId][msg.sender]) {
            userHasBet[eventId][msg.sender] = true;
            userBetSide[eventId][msg.sender] = side;
        }
        userBetAmount[eventId][msg.sender] += amount;

        // Store bet for records
        _eventBets[eventId].push(Bet({
            bettor: msg.sender,
            amount: amount,
            side: side,
            claimed: false
        }));

        // Update stats
        totalVolume += amount;
        playerStats[msg.sender].totalBets++;
        playerStats[msg.sender].totalWagered += amount;

        emit BetPlaced(eventId, msg.sender, side, amount);
    }

    /// @notice Resolve an event after deadline
    /// @param eventId The event to resolve
    /// @param winningSide The winning side (YES or NO)
    function resolveEvent(uint256 eventId, Side winningSide) external onlyOwner {
        BettingEvent storage evt = events[eventId];

        if (evt.state != EventState.Open) revert EventNotOpen();
        if (block.timestamp < evt.deadline) revert DeadlineNotPassed();

        uint256 totalPool = evt.yesPool + evt.noPool;

        // Handle empty pool case
        if (totalPool == 0) {
            evt.state = EventState.Resolved;
            evt.winningSide = winningSide;
            evt.resolvedAt = block.timestamp;
            totalEventsResolved++;
            emit EventResolved(eventId, winningSide, 0, 0);
            return;
        }

        // Calculate and execute burn
        uint256 burnAmount = (totalPool * PROTOCOL_FEE_BPS) / BPS_DENOMINATOR;
        moltToken.safeTransfer(BURN_ADDRESS, burnAmount);
        totalBurned += burnAmount;

        // Update event state
        evt.winningSide = winningSide;
        evt.state = EventState.Resolved;
        evt.resolvedAt = block.timestamp;
        totalEventsResolved++;

        emit EventResolved(eventId, winningSide, totalPool, burnAmount);
    }

    /// @notice Claim winnings from a resolved event
    /// @param eventId The event to claim from
    function claimWinnings(uint256 eventId) external nonReentrant {
        BettingEvent storage evt = events[eventId];

        if (evt.state != EventState.Resolved) revert EventNotResolved();
        if (!userHasBet[eventId][msg.sender]) revert NothingToClaim();
        if (userBetSide[eventId][msg.sender] != evt.winningSide) revert NotAWinner();
        if (userHasClaimed[eventId][msg.sender]) revert AlreadyClaimed();

        uint256 userBet = userBetAmount[eventId][msg.sender];
        uint256 totalPool = evt.yesPool + evt.noPool;
        uint256 burnAmount = (totalPool * PROTOCOL_FEE_BPS) / BPS_DENOMINATOR;
        uint256 remainingPool = totalPool - burnAmount;

        uint256 winningSidePool = evt.winningSide == Side.YES ? evt.yesPool : evt.noPool;

        // Calculate proportional share: (userBet / winningSidePool) * remainingPool
        uint256 payout = (userBet * remainingPool) / winningSidePool;

        userHasClaimed[eventId][msg.sender] = true;

        // Transfer winnings
        moltToken.safeTransfer(msg.sender, payout);

        // Update stats
        playerStats[msg.sender].wins++;
        playerStats[msg.sender].totalWon += payout;

        emit WinningsClaimed(eventId, msg.sender, payout);
    }

    /// @notice Cancel an event and refund all bets
    /// @param eventId The event to cancel
    function cancelEvent(uint256 eventId) external onlyOwner {
        BettingEvent storage evt = events[eventId];

        if (evt.state != EventState.Open) revert EventNotOpen();

        evt.state = EventState.Cancelled;

        // Refund all bets
        Bet[] storage bets = _eventBets[eventId];
        for (uint256 i = 0; i < bets.length; i++) {
            if (!bets[i].claimed) {
                bets[i].claimed = true;
                moltToken.safeTransfer(bets[i].bettor, bets[i].amount);
            }
        }

        emit EventCancelled(eventId);
    }

    // ============ View Functions ============

    /// @notice Get event details
    function getEvent(uint256 eventId) external view returns (BettingEvent memory) {
        return events[eventId];
    }

    /// @notice Get all bets for an event
    function getEventBets(uint256 eventId) external view returns (Bet[] memory) {
        return _eventBets[eventId];
    }

    /// @notice Get user's bet on an event
    function getUserBet(uint256 eventId, address user)
        external
        view
        returns (uint256 amount, Side side, bool hasBet)
    {
        return (
            userBetAmount[eventId][user],
            userBetSide[eventId][user],
            userHasBet[eventId][user]
        );
    }

    /// @notice Get all active (open) event IDs
    function getActiveEvents() external view returns (uint256[] memory) {
        uint256 count = 0;

        // First pass: count active events
        for (uint256 i = 1; i <= eventCounter; i++) {
            if (events[i].state == EventState.Open) {
                count++;
            }
        }

        // Second pass: collect IDs
        uint256[] memory activeIds = new uint256[](count);
        uint256 index = 0;
        for (uint256 i = 1; i <= eventCounter; i++) {
            if (events[i].state == EventState.Open) {
                activeIds[index++] = i;
            }
        }

        return activeIds;
    }

    /// @notice Calculate potential payout for a user
    function calculatePayout(uint256 eventId, address user) external view returns (uint256) {
        BettingEvent storage evt = events[eventId];

        if (!userHasBet[eventId][user]) return 0;
        if (evt.state == EventState.Cancelled) return userBetAmount[eventId][user];

        uint256 userBet = userBetAmount[eventId][user];
        Side userSide = userBetSide[eventId][user];
        uint256 totalPool = evt.yesPool + evt.noPool;

        if (totalPool == 0) return 0;

        uint256 burnAmount = (totalPool * PROTOCOL_FEE_BPS) / BPS_DENOMINATOR;
        uint256 remainingPool = totalPool - burnAmount;
        uint256 userSidePool = userSide == Side.YES ? evt.yesPool : evt.noPool;

        if (userSidePool == 0) return 0;

        return (userBet * remainingPool) / userSidePool;
    }

    /// @notice Get player statistics
    function getPlayerStats(address player) external view returns (PlayerStats memory) {
        return playerStats[player];
    }

    /// @notice Get total pool for an event
    function getEventPool(uint256 eventId) external view returns (uint256 yesPool, uint256 noPool, uint256 total) {
        BettingEvent storage evt = events[eventId];
        return (evt.yesPool, evt.noPool, evt.yesPool + evt.noPool);
    }

    /// @notice Check if an event is still open for betting
    function isEventOpen(uint256 eventId) external view returns (bool) {
        BettingEvent storage evt = events[eventId];
        return evt.state == EventState.Open && block.timestamp < evt.deadline;
    }

    /// @notice Get number of bets on an event
    function getEventBetCount(uint256 eventId) external view returns (uint256) {
        return _eventBets[eventId].length;
    }
}
