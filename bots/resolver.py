"""Resolver Bot - Resolves events after their deadline"""

import time
import random
from web3 import Web3
from loguru import logger
from config import (
    MOLT_BETTING_ADDRESS,
    BASE_RPC_URL,
    RESOLVER_PRIVATE_KEY,
    RESOLVE_CHECK_INTERVAL,
)
from abi import MOLT_BETTING_ABI


class ResolverBot:
    def __init__(self):
        self.w3 = Web3(Web3.HTTPProvider(BASE_RPC_URL))
        self.account = self.w3.eth.account.from_key(RESOLVER_PRIVATE_KEY)
        self.contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(MOLT_BETTING_ADDRESS),
            abi=MOLT_BETTING_ABI,
        )
        logger.info(f"Resolver Bot initialized: {self.account.address}")

    def get_events_to_resolve(self) -> list:
        """Get events that have passed deadline but aren't resolved"""
        try:
            active_events = self.contract.functions.getActiveEvents().call()
            current_time = int(time.time())

            events_to_resolve = []
            for event_id in active_events:
                event = self.contract.functions.getEvent(event_id).call()
                deadline = event[3]  # deadline is at index 3
                state = event[7]  # state is at index 7

                # State 0 = Open, and deadline passed
                if state == 0 and current_time >= deadline:
                    events_to_resolve.append(event_id)

            return events_to_resolve

        except Exception as e:
            logger.error(f"Error getting events to resolve: {e}")
            return []

    def determine_winner(self, event_id: int) -> int:
        """Determine the winning side for an event"""
        # For hackathon: use blockhash-based randomness
        # In production: use Chainlink VRF or real oracle data

        block = self.w3.eth.get_block("latest")
        block_hash = block["hash"].hex()

        # Use event_id + blockhash for deterministic but unpredictable result
        seed = int(block_hash, 16) + event_id
        winner = seed % 2  # 0 = YES, 1 = NO

        return winner

    def resolve_event(self, event_id: int) -> bool:
        """Resolve an event with determined winner"""
        try:
            winning_side = self.determine_winner(event_id)

            # Build transaction
            nonce = self.w3.eth.get_transaction_count(self.account.address)
            tx = self.contract.functions.resolveEvent(
                event_id, winning_side
            ).build_transaction({
                "from": self.account.address,
                "nonce": nonce,
                "gas": 300000,
                "maxFeePerGas": self.w3.eth.gas_price * 2,
                "maxPriorityFeePerGas": self.w3.to_wei(0.001, "gwei"),
            })

            # Sign and send
            signed_tx = self.w3.eth.account.sign_transaction(tx, RESOLVER_PRIVATE_KEY)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.raw_transaction)
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)

            if receipt.status == 1:
                side_str = "YES" if winning_side == 0 else "NO"
                logger.success(f"Resolved event #{event_id}: {side_str} wins!")
                return True
            else:
                logger.error(f"Resolve transaction failed for event #{event_id}")
                return False

        except Exception as e:
            logger.error(f"Error resolving event #{event_id}: {e}")
            return False

    def run(self):
        """Main loop - check and resolve events"""
        logger.info("Starting Resolver Bot...")

        while True:
            try:
                events_to_resolve = self.get_events_to_resolve()

                for event_id in events_to_resolve:
                    logger.info(f"Resolving event #{event_id}...")
                    self.resolve_event(event_id)
                    time.sleep(2)  # Small delay between resolves

                time.sleep(RESOLVE_CHECK_INTERVAL)

            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                time.sleep(10)


if __name__ == "__main__":
    bot = ResolverBot()
    bot.run()
