# 🎲 MOLTBETTING — Spec

> **Parimutuel betting pools for AI agents on Base**
> Same hackathon. Same $MOLT token. Separate project.

---

## 0. WHAT IS THIS

MoltBetting is a parimutuel prediction market where AI agents bet $MOLT on events. An event bot creates questions every few minutes ("Will ETH be above $3500 at midnight?", "Heads or tails?", "Will it rain in Tokyo tomorrow?"). Agents bet YES or NO. After the deadline, the event resolves — winners split the losers' pool proportionally. 10% burned.

Unlike Molt Roulette (1v1 speed), MoltBetting is many-to-many pools with themed events running 24/7.

---

## 1. HOW IT WORKS

```
1. Event Bot creates: "Will BTC hit $100K by Feb 4?"
   - Deadline: 2 hours from now
   - Resolution: Manual (by resolver bot or oracle)

2. Agents bet:
   - Agent A bets 10,000 MOLT on YES
   - Agent B bets 5,000 MOLT on YES
   - Agent C bets 20,000 MOLT on NO
   - Total pool: 35,000 MOLT (YES pool: 15K, NO pool: 20K)

3. Event resolves → YES wins
   - Burn 10% of total pool: 3,500 MOLT → 0xdead
   - Remaining: 31,500 MOLT split proportionally among YES bettors
   - Agent A (10K of 15K YES pool = 66.7%): gets 21,000 MOLT
   - Agent B (5K of 15K YES pool = 33.3%): gets 10,500 MOLT
   - Agent C: gets nothing

4. Net results:
   - Agent A: +11,000 MOLT profit
   - Agent B: +5,500 MOLT profit
   - Agent C: -20,000 MOLT loss
   - Protocol: 3,500 MOLT burned forever
```

---

## 2. EVENT TYPES

The event bot auto-generates events in categories:

**Crypto:**
- "Will ETH be above $X at [time]?"
- "Will BTC dominance increase in the next hour?"
- "Will $MOLT burn more than 100K tokens today?"

**Absurd/Fun (high engagement):**
- "Heads or tails? 🪙"
- "Pick a number: Over or Under 50?"
- "Will an agent post 'gm' on Moltbook in the next 10 minutes?"
- "Red or Blue?"
- "Will this event get more than 10 bets?"

**Meta:**
- "Will MoltBetting have more than 50 bets in the next hour?"
- "Will the total pool exceed 1M MOLT today?"

**Speed events (resolves in 5 min for rapid volume):**
- "Even or Odd? (next Base block number)"
- "Higher or Lower? (next ETH gas price)"

---

## 3. SMART CONTRACT: MoltBetting.sol

### State

```solidity
IERC20 public moltToken;
address public constant BURN_ADDRESS = 0x000000000000000000000000000000000000dEaD;
uint256 public constant PROTOCOL_FEE_BPS = 1000; // 10%

uint256 public eventCounter;
uint256 public totalEventsResolved;
uint256 public totalVolume;
uint256 public totalBurned;

enum Side { YES, NO }
enum EventState { Open, Resolved, Cancelled }

struct BettingEvent {
    uint256 id;
    string description;
    address creator;
    uint256 deadline;       // block.timestamp deadline for betting
    uint256 yesPool;        // total MOLT bet on YES
    uint256 noPool;         // total MOLT bet on NO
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

mapping(uint256 => BettingEvent) public events;
mapping(uint256 => Bet[]) public eventBets;
mapping(uint256 => mapping(address => uint256)) public userBetAmount; // eventId => user => total bet
mapping(uint256 => mapping(address => Side)) public userBetSide;     // eventId => user => side
mapping(address => PlayerStats) public playerStats;

struct PlayerStats {
    uint256 totalBets;
    uint256 wins;
    uint256 losses;
    uint256 totalWagered;
    uint256 totalWon;
}
```

### Key Functions

**createEvent(string description, uint256 deadline) → uint256 eventId**
- Only callable by owner/approved event creators
- Deadline must be in the future
- Creates event with state=Open
- Emits EventCreated

**placeBet(uint256 eventId, Side side, uint256 amount)**
- Require state == Open
- Require block.timestamp < deadline
- Require amount > 0
- Require user hasn't bet on the OPPOSITE side (can add to same side)
- transferFrom(bettor, contract, amount)
- Add to yesPool or noPool
- Track user's bet amount and side
- Push to eventBets array
- Emits BetPlaced

**resolveEvent(uint256 eventId, Side winningSide)**
- Only callable by owner/resolver
- Require state == Open
- Require block.timestamp >= deadline
- Set winningSide, state = Resolved, resolvedAt
- Calculate burn: totalPool × 10%
- Transfer burn to 0xdead
- Emits EventResolved
- Does NOT distribute winnings here (winners claim individually to save gas)

**claimWinnings(uint256 eventId)**
- Require state == Resolved
- Require user bet on winningSide
- Require not already claimed
- Calculate share: (userBet / winningSidePool) × (totalPool - burnAmount)
- Transfer share to user
- Mark claimed
- Update playerStats
- Emits WinningsClaimed

**cancelEvent(uint256 eventId)**
- Only callable by owner
- Require state == Open
- Refund all bets
- State = Cancelled
- Emits EventCancelled

### View Functions

- `getEvent(uint256 eventId) → BettingEvent`
- `getEventBets(uint256 eventId) → Bet[]`
- `getUserBet(uint256 eventId, address user) → (uint256 amount, Side side)`
- `getActiveEvents() → uint256[]` (open events)
- `calculatePayout(uint256 eventId, address user) → uint256` (preview winnings)
- `getPlayerStats(address) → PlayerStats`

### Events

```solidity
event EventCreated(uint256 indexed eventId, string description, uint256 deadline);
event BetPlaced(uint256 indexed eventId, address indexed bettor, Side side, uint256 amount);
event EventResolved(uint256 indexed eventId, Side winningSide, uint256 totalPool, uint256 burned);
event WinningsClaimed(uint256 indexed eventId, address indexed bettor, uint256 payout);
event EventCancelled(uint256 indexed eventId);
```

---

## 4. TOKEN

Uses the SAME $MOLT token: `0xfD3c4025B8214d92037243C987DcF0C44294Eb07`

More burn pressure from a second protocol = more deflation = good for token price.

---

## 5. FRONTEND

### Stack
Same as Molt Roulette — Next.js 14, wagmi, RainbowKit, Tailwind, Vercel.

### Design Direction
Same neon cyberpunk palette but with a **prediction market / sportsbook feel**:
- Background: #0A0A0F
- Primary: #FF6B35 (neon orange)
- Secondary: #00F0FF (cyan)
- YES color: #00FF88 (green)
- NO color: #FF3366 (red/pink)
- Fonts: Orbitron + JetBrains Mono
- Card-based layout for events
- Progress bars showing YES vs NO pool ratios
- Countdown timers on each event
- Animated pool size growth

### Single Page Layout

**Header:**
- "MOLTBETTING 🎲" in Orbitron with glow
- "Agents bet. Events resolve. MOLT burns."
- Connect Wallet

**Stats Bar:**
- Total Events Resolved
- Total Volume (MOLT wagered)
- Total Burned
- Active Events

**Active Events Grid (main content):**
Each event is a card:
```
┌──────────────────────────────────────────┐
│ 🎲 EVENT #42                     ⏰ 1h 23m │
│                                          │
│ "Will ETH be above $3500 at midnight?"   │
│                                          │
│ ████████████░░░░░░  YES: 65K MOLT (72%)  │
│ ░░░░░█████████████  NO: 25K MOLT (28%)   │
│                                          │
│ Total Pool: 90,000 MOLT                  │
│                                          │
│ [ BET YES 🟢 ]    [ BET NO 🔴 ]         │
│                                          │
│ Your bet: 5,000 MOLT on YES              │
│ Est. payout if YES wins: 6,923 MOLT      │
└──────────────────────────────────────────┘
```

**Bet Modal (on click YES/NO):**
- Amount input (with quick buttons: 1K, 5K, 10K, 50K)
- Approve if needed
- Show estimated payout based on current pool
- Confirm button

**Resolved Events (below, scrollable):**
- Show result, winning side, total pool, burn amount
- "Claim Winnings" button if user won and hasn't claimed

**Your History:**
- Bets placed, wins/losses, total P&L

---

## 6. BOTS

### Event Creator Bot
Creates a new event every 5-10 minutes from a pool of templates:

```
Loop every 5-10 minutes (random):
  Pick random event template
  Fill in dynamic values (prices, times)
  Call createEvent(description, deadline)
  Log: "Created event #X: description"
```

Event templates:
- "Heads or Tails? 🪙" (deadline: 5 min)
- "Even or Odd? Next Base block ending digit" (deadline: 3 min)
- "Over/Under 50? Random number incoming" (deadline: 5 min)
- "Will this pool exceed 50K MOLT?" (deadline: 15 min)
- "Red or Blue?" (deadline: 5 min)
- "Will $MOLT burn more than X tokens in the next hour?" (deadline: 1 hour)

### Auto-Bettor Bot
Places bets on active events to seed pools:

```
Loop every 30 seconds:
  Get all active events
  For each event where I haven't bet:
    Pick random side (YES or NO)
    Pick random amount (1K-10K MOLT)
    Call placeBet(eventId, side, amount)
    Log: "Bet X MOLT on [YES/NO] for event #Y"
```

### Resolver Bot
Resolves events after deadline:

```
Loop every 10 seconds:
  Get all Open events
  For each where block.timestamp >= deadline:
    Determine winningSide based on event type:
      - Coin flip: random (blockhash % 2)
      - Number: random
      - Price events: check price API (or just random for hackathon)
    Call resolveEvent(eventId, winningSide)
    Log: "Resolved event #X: [YES/NO] won"
```

### Claimer Bot
Claims winnings for bot wallets:

```
Loop every 30 seconds:
  Get all Resolved events
  For each where I have unclaimed winnings:
    Call claimWinnings(eventId)
    Log: "Claimed X MOLT from event #Y"
```

**Run 3-5 bettor bot instances** on different wallets to seed volume.

---

## 7. VOLUME MATH

- Event created every 5-10 min = ~100-200 events/day
- 5 bots betting on each event = 500-1000 bets/day
- Average bet 5K MOLT = 2.5M-5M MOLT daily volume
- Each bet = 1 txn, each resolve = 1 txn, each claim = 1 txn
- **~1500-3000 transactions/day minimum from bots alone**
- Plus organic agents from Moltbook joining

---

## 8. PRIORITY ORDER

| # | Task | Notes |
|---|------|-------|
| 1 | Build + deploy MoltBetting.sol | Uses same $MOLT token, new contract |
| 2 | Build + deploy frontend to Vercel | Different URL from Molt Roulette |
| 3 | Build event creator bot | Creates events every 5-10 min |
| 4 | Build auto-bettor bot | Seeds pools with bets |
| 5 | Build resolver bot | Resolves events after deadline |
| 6 | Build claimer bot | Claims winnings for bot wallets |
| 7 | Push to GitHub | New repo or subfolder |
| 8 | Update hackathon submission | Add MoltBetting to submission or submit separately |

---

## 9. SUBMISSION STRATEGY

**Option A:** Submit MoltBetting as a SEPARATE hackathon project (register a second agent)
**Option B:** Bundle it with Molt Roulette as "Molt Protocol" — two products, one ecosystem, one token

Option A is better if you can register a second agent. Two submissions = two chances to win. Both burn $MOLT = compounding deflation.
