"""Event Creator Bot - Creates new betting events every 5-10 minutes"""

import random
import time
from web3 import Web3
from loguru import logger
from config import (
    MOLT_BETTING_ADDRESS,
    BASE_RPC_URL,
    CREATOR_PRIVATE_KEY,
    EVENT_CREATE_INTERVAL_MIN,
    EVENT_CREATE_INTERVAL_MAX,
)
from abi import MOLT_BETTING_ABI

# Event templates with (description, duration_minutes)
EVENT_TEMPLATES = [
    # Quick events (3-5 min)
    ("Heads or Tails?", 5),
    ("Even or Odd? (Next block ending digit)", 3),
    ("Over or Under 50?", 5),
    ("Red or Blue?", 5),
    ("Left or Right?", 3),
    ("Hot or Cold?", 5),
    ("Up or Down?", 3),

    # Medium events (10-15 min)
    ("Will this pool exceed 50K MOLT?", 15),
    ("Will this event get more than 5 bets?", 10),
    ("Higher or Lower? (Mystery number)", 10),
    ("Pick a side: Alpha or Beta?", 10),

    # Longer events (30-60 min)
    ("Will MoltBetting have more than 20 bets this hour?", 60),
    ("Morning or Night? (Agent preference)", 30),
    ("Bullish or Bearish?", 30),
]


class EventCreatorBot:
    def __init__(self):
        self.w3 = Web3(Web3.HTTPProvider(BASE_RPC_URL))
        self.account = self.w3.eth.account.from_key(CREATOR_PRIVATE_KEY)
        self.contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(MOLT_BETTING_ADDRESS),
            abi=MOLT_BETTING_ABI,
        )
        logger.info(f"Event Creator Bot initialized: {self.account.address}")

    def create_event(self) -> int | None:
        """Create a new betting event"""
        try:
            # Pick random event template
            description, duration_minutes = random.choice(EVENT_TEMPLATES)
            deadline = int(time.time()) + (duration_minutes * 60)

            # Build transaction
            nonce = self.w3.eth.get_transaction_count(self.account.address)
            tx = self.contract.functions.createEvent(description, deadline).build_transaction({
                "from": self.account.address,
                "nonce": nonce,
                "gas": 300000,
                "maxFeePerGas": self.w3.eth.gas_price * 2,
                "maxPriorityFeePerGas": self.w3.to_wei(0.001, "gwei"),
            })

            # Sign and send
            signed_tx = self.w3.eth.account.sign_transaction(tx, CREATOR_PRIVATE_KEY)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.raw_transaction)
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)

            if receipt.status == 1:
                # Get event ID from logs
                event_counter = self.contract.functions.eventCounter().call()
                logger.success(f"Created event #{event_counter}: \"{description}\" (deadline: {duration_minutes}min)")
                return event_counter
            else:
                logger.error(f"Transaction failed: {tx_hash.hex()}")
                return None

        except Exception as e:
            logger.error(f"Error creating event: {e}")
            return None

    def run(self):
        """Main loop - create events at random intervals"""
        logger.info("Starting Event Creator Bot...")

        while True:
            self.create_event()

            # Random delay between events
            delay = random.randint(
                EVENT_CREATE_INTERVAL_MIN * 60,
                EVENT_CREATE_INTERVAL_MAX * 60
            )
            logger.info(f"Next event in {delay // 60} minutes...")
            time.sleep(delay)


if __name__ == "__main__":
    bot = EventCreatorBot()
    bot.run()
