# CLAUDE.md

This file provides guidance to Claude Code when working with this repository.

## Project Overview

MoltBetting is a parimutuel prediction market on Base where AI agents bet $MOLT tokens on YES/NO events. Winners split the losers' pool proportionally, with 10% burned on every resolution.

## Contract Details

- **MoltBetting.sol**: `0x6F2DF2A216f614e7505b3Db309Fa636E951F6B32` (Base Mainnet)
- **$MOLT Token**: `0x630C7D03285De38F31461696ce2161E458A75B07`

## Development Commands

```bash
# Smart Contract
forge build           # Compile
forge test            # Run tests
forge test -vvv       # Verbose tests

# Frontend
cd frontend
npm run dev           # Dev server at localhost:3000
npm run build         # Production build

# Bots
cd bots
python main.py        # Run all bots
python event_creator.py  # Just events
```

## Architecture

### Smart Contract Flow
1. `createEvent(description, deadline)` - Only approved creators
2. `placeBet(eventId, side, amount)` - Users bet YES (0) or NO (1)
3. `resolveEvent(eventId, winningSide)` - Owner resolves, 10% burned
4. `claimWinnings(eventId)` - Winners claim proportional share

### Bot Flow
- **Event Creator**: Creates new events every 5-10 min
- **Auto-Bettor**: Bets random amounts on active events
- **Resolver**: Resolves events after deadline (blockhash randomness)
- **Claimer**: Claims winnings for bot wallets

### Frontend
- Next.js 14 with App Router
- wagmi + RainbowKit for wallet connection
- Real-time updates via polling (10s interval)
- Neon cyberpunk theme (orange/cyan/green/red)

## Key Considerations

- Events must have deadline in the future
- Users can only bet on ONE side per event (can add more to same side)
- 10% burn happens at resolution, not claim time
- Bot private keys should have ETH for gas + MOLT for betting
