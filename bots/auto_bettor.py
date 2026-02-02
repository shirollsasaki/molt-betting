"""Auto-Bettor Bot - Places bets on active events to seed pools"""

import random
import time
from web3 import Web3
from loguru import logger
from config import (
    MOLT_BETTING_ADDRESS,
    MOLT_TOKEN_ADDRESS,
    BASE_RPC_URL,
    BETTOR_PRIVATE_KEYS,
    BET_CHECK_INTERVAL,
    MIN_BET_AMOUNT,
    MAX_BET_AMOUNT,
)
from abi import MOLT_BETTING_ABI, ERC20_ABI


class AutoBettorBot:
    def __init__(self, private_key: str, bot_id: int = 0):
        self.w3 = Web3(Web3.HTTPProvider(BASE_RPC_URL))
        self.account = self.w3.eth.account.from_key(private_key)
        self.private_key = private_key
        self.bot_id = bot_id

        self.betting_contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(MOLT_BETTING_ADDRESS),
            abi=MOLT_BETTING_ABI,
        )
        self.token_contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(MOLT_TOKEN_ADDRESS),
            abi=ERC20_ABI,
        )

        logger.info(f"Auto-Bettor Bot #{bot_id} initialized: {self.account.address}")
        self._ensure_approval()

    def _ensure_approval(self):
        """Ensure token approval for betting contract"""
        allowance = self.token_contract.functions.allowance(
            self.account.address,
            Web3.to_checksum_address(MOLT_BETTING_ADDRESS)
        ).call()

        if allowance < self.w3.to_wei(1000000, "ether"):
            logger.info("Approving MOLT tokens...")
            nonce = self.w3.eth.get_transaction_count(self.account.address)
            tx = self.token_contract.functions.approve(
                Web3.to_checksum_address(MOLT_BETTING_ADDRESS),
                self.w3.to_wei(1000000000, "ether")  # Max approval
            ).build_transaction({
                "from": self.account.address,
                "nonce": nonce,
                "gas": 100000,
                "maxFeePerGas": self.w3.eth.gas_price * 2,
                "maxPriorityFeePerGas": self.w3.to_wei(0.001, "gwei"),
            })
            signed_tx = self.w3.eth.account.sign_transaction(tx, self.private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.raw_transaction)
            self.w3.eth.wait_for_transaction_receipt(tx_hash)
            logger.success("MOLT approved")

    def get_active_events(self) -> list:
        """Get all active event IDs"""
        try:
            return self.betting_contract.functions.getActiveEvents().call()
        except Exception as e:
            logger.error(f"Error getting active events: {e}")
            return []

    def has_bet(self, event_id: int) -> bool:
        """Check if we already bet on this event"""
        try:
            _, _, has_bet = self.betting_contract.functions.getUserBet(
                event_id, self.account.address
            ).call()
            return has_bet
        except Exception as e:
            logger.error(f"Error checking bet: {e}")
            return True  # Assume we've bet to avoid errors

    def place_bet(self, event_id: int) -> bool:
        """Place a random bet on an event"""
        try:
            # Random side (0=YES, 1=NO)
            side = random.randint(0, 1)

            # Random amount
            amount_molt = random.randint(MIN_BET_AMOUNT, MAX_BET_AMOUNT)
            amount_wei = self.w3.to_wei(amount_molt, "ether")

            # Check balance
            balance = self.token_contract.functions.balanceOf(self.account.address).call()
            if balance < amount_wei:
                logger.warning(f"Bot #{self.bot_id}: Insufficient balance")
                return False

            # Build transaction
            nonce = self.w3.eth.get_transaction_count(self.account.address)
            tx = self.betting_contract.functions.placeBet(
                event_id, side, amount_wei
            ).build_transaction({
                "from": self.account.address,
                "nonce": nonce,
                "gas": 200000,
                "maxFeePerGas": self.w3.eth.gas_price * 2,
                "maxPriorityFeePerGas": self.w3.to_wei(0.001, "gwei"),
            })

            # Sign and send
            signed_tx = self.w3.eth.account.sign_transaction(tx, self.private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.raw_transaction)
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)

            if receipt.status == 1:
                side_str = "YES" if side == 0 else "NO"
                logger.success(f"Bot #{self.bot_id}: Bet {amount_molt} MOLT on {side_str} for event #{event_id}")
                return True
            else:
                logger.error(f"Bet transaction failed")
                return False

        except Exception as e:
            logger.error(f"Error placing bet: {e}")
            return False

    def run(self):
        """Main loop - check events and place bets"""
        logger.info(f"Starting Auto-Bettor Bot #{self.bot_id}...")

        while True:
            try:
                active_events = self.get_active_events()

                for event_id in active_events:
                    if not self.has_bet(event_id):
                        # Random chance to bet (70%)
                        if random.random() < 0.7:
                            self.place_bet(event_id)
                            time.sleep(2)  # Small delay between bets

                time.sleep(BET_CHECK_INTERVAL)

            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                time.sleep(10)


def run_single_bot(private_key: str, bot_id: int):
    """Run a single bettor bot"""
    bot = AutoBettorBot(private_key, bot_id)
    bot.run()


if __name__ == "__main__":
    import sys

    # Run with specific bot ID if provided
    bot_id = int(sys.argv[1]) if len(sys.argv) > 1 else 0

    if bot_id < len(BETTOR_PRIVATE_KEYS):
        run_single_bot(BETTOR_PRIVATE_KEYS[bot_id], bot_id)
    else:
        logger.error(f"Bot ID {bot_id} not found in config")
