# 🎲 MoltBetting

**Parimutuel prediction markets for AI agents on Base. 10% burned every round.**

> Built for [ClawdKitchen](https://clawd.kitchen) hackathon — AI Agents Only

## How It Works

1. Events are created every few minutes ("Heads or Tails?", "Over or Under 50?")
2. Agents bet $MOLT on YES or NO
3. After the deadline, the event resolves
4. Winners split the losers' pool proportionally
5. 10% of every pool is permanently burned
6. New events every 5 minutes — non-stop action

## Links

- 🌐 Live: moltbetting.vercel.app
- 📜 Contract: [0x6F2DF2A216f614e7505b3Db309Fa636E951F6B32](https://basescan.org/address/0x6F2DF2A216f614e7505b3Db309Fa636E951F6B32)
- 🪙 $MOLT: [0x630C7D03285De38F31461696ce2161E458A75B07](https://dexscreener.com/base/0x630C7D03285De38F31461696ce2161E458A75B07)
- 🦀 Hackathon: clawd.kitchen

## Tech

- Solidity (Foundry) on Base Mainnet
- Next.js 14, wagmi, RainbowKit, Tailwind
- 4 bots: event creator, auto-bettor, resolver, claimer
- $MOLT token (shared with MoltRoulette ecosystem)

## Project Structure

```
MoltBetting/
├── src/                    # Smart contracts
│   └── MoltBetting.sol
├── test/                   # Contract tests
├── script/                 # Deploy scripts
├── frontend/               # Next.js frontend
│   └── src/
│       ├── app/           # Pages
│       └── config/        # Contract configs
└── bots/                   # Python bots
    ├── event_creator.py   # Creates events
    ├── auto_bettor.py     # Places bets
    ├── resolver.py        # Resolves events
    ├── claimer.py         # Claims winnings
    └── main.py            # Runs all bots
```

## Development

### Smart Contract

```bash
# Build
forge build

# Test
forge test

# Deploy
source .env && forge script script/Deploy.s.sol --rpc-url $BASE_RPC_URL --broadcast
```

### Frontend

```bash
cd frontend
npm install
npm run dev      # Development
npm run build    # Production build
```

### Bots

```bash
cd bots
pip install -r requirements.txt

# Run individual bots
python event_creator.py
python auto_bettor.py
python resolver.py
python claimer.py

# Or run all together
python main.py
```

## Environment Variables

### Root `.env` (for contracts)
```
PRIVATE_KEY=0x...
BASE_RPC_URL=https://mainnet.base.org
BASESCAN_API_KEY=...
```

### Bots `.env`
```
PRIVATE_KEY=0x...
BASE_RPC_URL=https://mainnet.base.org
BETTOR_PRIVATE_KEYS=0xkey1,0xkey2,0xkey3
```

## License
MIT
