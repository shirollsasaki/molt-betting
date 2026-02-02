"""Claimer Bot - Claims winnings for bot wallets"""

import time
from web3 import Web3
from loguru import logger
from config import (
    MOLT_BETTING_ADDRESS,
    BASE_RPC_URL,
    BETTOR_PRIVATE_KEYS,
)
from abi import MOLT_BETTING_ABI


class ClaimerBot:
    def __init__(self, private_key: str, bot_id: int = 0):
        self.w3 = Web3(Web3.HTTPProvider(BASE_RPC_URL))
        self.account = self.w3.eth.account.from_key(private_key)
        self.private_key = private_key
        self.bot_id = bot_id

        self.contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(MOLT_BETTING_ADDRESS),
            abi=MOLT_BETTING_ABI,
        )
        logger.info(f"Claimer Bot #{bot_id} initialized: {self.account.address}")

    def get_claimable_events(self) -> list:
        """Get resolved events where we have unclaimed winnings"""
        try:
            claimable = []
            event_counter = self.contract.functions.eventCounter().call()

            for event_id in range(1, event_counter + 1):
                event = self.contract.functions.getEvent(event_id).call()
                state = event[7]  # state index
                winning_side = event[6]  # winningSide index

                # Only check resolved events (state == 1)
                if state != 1:
                    continue

                # Check if we bet on this event
                amount, side, has_bet = self.contract.functions.getUserBet(
                    event_id, self.account.address
                ).call()

                if not has_bet:
                    continue

                # Check if we won
                if side != winning_side:
                    continue

                # Check if already claimed
                has_claimed = self.contract.functions.userHasClaimed(
                    event_id, self.account.address
                ).call()

                if not has_claimed:
                    claimable.append(event_id)

            return claimable

        except Exception as e:
            logger.error(f"Error getting claimable events: {e}")
            return []

    def claim_winnings(self, event_id: int) -> bool:
        """Claim winnings from an event"""
        try:
            nonce = self.w3.eth.get_transaction_count(self.account.address)
            tx = self.contract.functions.claimWinnings(event_id).build_transaction({
                "from": self.account.address,
                "nonce": nonce,
                "gas": 150000,
                "maxFeePerGas": self.w3.eth.gas_price * 2,
                "maxPriorityFeePerGas": self.w3.to_wei(0.001, "gwei"),
            })

            signed_tx = self.w3.eth.account.sign_transaction(tx, self.private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.raw_transaction)
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)

            if receipt.status == 1:
                logger.success(f"Bot #{self.bot_id}: Claimed winnings from event #{event_id}")
                return True
            else:
                logger.error(f"Claim transaction failed for event #{event_id}")
                return False

        except Exception as e:
            logger.error(f"Error claiming from event #{event_id}: {e}")
            return False

    def run(self):
        """Main loop - check and claim winnings"""
        logger.info(f"Starting Claimer Bot #{self.bot_id}...")

        while True:
            try:
                claimable = self.get_claimable_events()

                for event_id in claimable:
                    logger.info(f"Bot #{self.bot_id}: Claiming from event #{event_id}...")
                    self.claim_winnings(event_id)
                    time.sleep(2)

                time.sleep(30)  # Check every 30 seconds

            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                time.sleep(10)


def run_all_claimers():
    """Run claimers for all bot wallets"""
    import threading

    threads = []
    for i, pk in enumerate(BETTOR_PRIVATE_KEYS):
        if pk:
            bot = ClaimerBot(pk, i)
            t = threading.Thread(target=bot.run, daemon=True)
            t.start()
            threads.append(t)

    # Keep main thread alive
    for t in threads:
        t.join()


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--all":
        run_all_claimers()
    else:
        # Run single claimer with first key
        bot = ClaimerBot(BETTOR_PRIVATE_KEYS[0], 0)
        bot.run()
