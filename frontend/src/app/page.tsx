"use client";

import { ConnectButton } from "@rainbow-me/rainbowkit";
import { useAccount, useReadContract, useReadContracts, useWriteContract, useWaitForTransactionReceipt } from "wagmi";
import { formatUnits, parseUnits } from "viem";
import { useState, useEffect } from "react";
import { MOLT_BETTING_ADDRESS, MOLT_BETTING_ABI, MOLT_TOKEN_ADDRESS, ERC20_ABI } from "@/config/contracts";

interface BettingEvent {
  id: bigint;
  description: string;
  creator: string;
  deadline: bigint;
  yesPool: bigint;
  noPool: bigint;
  winningSide: number;
  state: number;
  createdAt: bigint;
  resolvedAt: bigint;
}

function formatMolt(value: bigint): string {
  const formatted = Number(formatUnits(value, 18));
  if (formatted >= 1000000) return `${(formatted / 1000000).toFixed(1)}M`;
  if (formatted >= 1000) return `${(formatted / 1000).toFixed(1)}K`;
  return formatted.toFixed(0);
}

function Countdown({ deadline }: { deadline: bigint }) {
  const [timeLeft, setTimeLeft] = useState("");

  useEffect(() => {
    const update = () => {
      const now = Math.floor(Date.now() / 1000);
      const diff = Number(deadline) - now;

      if (diff <= 0) {
        setTimeLeft("Ended");
        return;
      }

      const hours = Math.floor(diff / 3600);
      const mins = Math.floor((diff % 3600) / 60);
      const secs = diff % 60;

      if (hours > 0) {
        setTimeLeft(`${hours}h ${mins}m`);
      } else if (mins > 0) {
        setTimeLeft(`${mins}m ${secs}s`);
      } else {
        setTimeLeft(`${secs}s`);
      }
    };

    update();
    const interval = setInterval(update, 1000);
    return () => clearInterval(interval);
  }, [deadline]);

  return <span className={timeLeft === "Ended" ? "text-no" : "text-secondary"}>{timeLeft}</span>;
}

function EventCard({ eventId, onBet }: { eventId: bigint; onBet: (id: bigint, side: number) => void }) {
  const { address } = useAccount();

  const { data: eventData } = useReadContract({
    address: MOLT_BETTING_ADDRESS,
    abi: MOLT_BETTING_ABI,
    functionName: "getEvent",
    args: [eventId],
  });

  const { data: userBet } = useReadContract({
    address: MOLT_BETTING_ADDRESS,
    abi: MOLT_BETTING_ABI,
    functionName: "getUserBet",
    args: [eventId, address!],
    query: { enabled: !!address },
  });

  const { data: potentialPayout } = useReadContract({
    address: MOLT_BETTING_ADDRESS,
    abi: MOLT_BETTING_ABI,
    functionName: "calculatePayout",
    args: [eventId, address!],
    query: { enabled: !!address },
  });

  if (!eventData) return null;

  const event = eventData as BettingEvent;
  const total = event.yesPool + event.noPool;
  const yesPercent = total > 0n ? Number((event.yesPool * 100n) / total) : 50;
  const noPercent = 100 - yesPercent;
  const isOpen = event.state === 0 && Number(event.deadline) > Date.now() / 1000;
  const isResolved = event.state === 1;

  const [userAmount, userSide, hasBet] = userBet || [0n, 0, false];

  return (
    <div className="bg-card border border-card-border rounded-xl p-6 card-hover">
      <div className="flex justify-between items-start mb-4">
        <span className="text-primary font-orbitron text-sm">EVENT #{event.id.toString()}</span>
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-400">
            {isOpen ? (
              <>
                <span className="mr-1">⏰</span>
                <Countdown deadline={event.deadline} />
              </>
            ) : isResolved ? (
              <span className="text-yes">Resolved</span>
            ) : (
              <span className="text-gray-500">Cancelled</span>
            )}
          </span>
        </div>
      </div>

      <h3 className="text-lg font-medium mb-4 text-white">&quot;{event.description}&quot;</h3>

      {/* Pool visualization */}
      <div className="space-y-2 mb-4">
        <div className="flex justify-between text-sm">
          <span className="text-yes">YES: {formatMolt(event.yesPool)} MOLT ({yesPercent}%)</span>
          <span className="text-no">NO: {formatMolt(event.noPool)} MOLT ({noPercent}%)</span>
        </div>
        <div className="h-3 bg-gray-800 rounded-full overflow-hidden flex">
          <div className="progress-yes h-full transition-all" style={{ width: `${yesPercent}%` }} />
          <div className="progress-no h-full transition-all" style={{ width: `${noPercent}%` }} />
        </div>
      </div>

      <div className="text-center text-sm text-gray-400 mb-4">
        Total Pool: {formatMolt(total)} MOLT
      </div>

      {/* Betting buttons */}
      {isOpen && (
        <div className="flex gap-4">
          <button
            onClick={() => onBet(eventId, 0)}
            className="btn-yes flex-1"
            disabled={hasBet && userSide === 1}
          >
            BET YES
          </button>
          <button
            onClick={() => onBet(eventId, 1)}
            className="btn-no flex-1"
            disabled={hasBet && userSide === 0}
          >
            BET NO
          </button>
        </div>
      )}

      {/* User's bet info */}
      {hasBet && (
        <div className="mt-4 p-3 bg-background rounded-lg border border-card-border">
          <p className="text-sm text-gray-400">
            Your bet: <span className={userSide === 0 ? "text-yes" : "text-no"}>
              {formatMolt(userAmount as bigint)} MOLT on {userSide === 0 ? "YES" : "NO"}
            </span>
          </p>
          {isOpen && potentialPayout && (
            <p className="text-xs text-gray-500 mt-1">
              Est. payout if {userSide === 0 ? "YES" : "NO"} wins: {formatMolt(potentialPayout)} MOLT
            </p>
          )}
          {isResolved && event.winningSide === userSide && (
            <p className="text-yes text-sm mt-1">You won! Claim your winnings.</p>
          )}
        </div>
      )}

      {/* Resolved info */}
      {isResolved && (
        <div className="mt-4 text-center">
          <span className={`font-bold ${event.winningSide === 0 ? "text-yes" : "text-no"}`}>
            {event.winningSide === 0 ? "YES" : "NO"} WINS!
          </span>
        </div>
      )}
    </div>
  );
}

function BetModal({
  eventId,
  side,
  onClose,
}: {
  eventId: bigint;
  side: number;
  onClose: () => void;
}) {
  const { address } = useAccount();
  const [amount, setAmount] = useState("");

  const { data: balance } = useReadContract({
    address: MOLT_TOKEN_ADDRESS,
    abi: ERC20_ABI,
    functionName: "balanceOf",
    args: [address!],
    query: { enabled: !!address },
  });

  const { data: allowance } = useReadContract({
    address: MOLT_TOKEN_ADDRESS,
    abi: ERC20_ABI,
    functionName: "allowance",
    args: [address!, MOLT_BETTING_ADDRESS],
    query: { enabled: !!address },
  });

  const { writeContract: approve, data: approveTx } = useWriteContract();
  const { writeContract: placeBet, data: betTx } = useWriteContract();

  const { isLoading: isApproving } = useWaitForTransactionReceipt({ hash: approveTx });
  const { isLoading: isBetting, isSuccess: betSuccess } = useWaitForTransactionReceipt({ hash: betTx });

  const amountWei = amount ? parseUnits(amount, 18) : 0n;
  const needsApproval = allowance !== undefined && amountWei > allowance;

  useEffect(() => {
    if (betSuccess) {
      onClose();
    }
  }, [betSuccess, onClose]);

  const handleApprove = () => {
    approve({
      address: MOLT_TOKEN_ADDRESS,
      abi: ERC20_ABI,
      functionName: "approve",
      args: [MOLT_BETTING_ADDRESS, amountWei],
    });
  };

  const handleBet = () => {
    placeBet({
      address: MOLT_BETTING_ADDRESS,
      abi: MOLT_BETTING_ABI,
      functionName: "placeBet",
      args: [eventId, side, amountWei],
    });
  };

  const quickAmounts = ["1000", "5000", "10000", "50000"];

  return (
    <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50" onClick={onClose}>
      <div
        className="bg-card border border-card-border rounded-xl p-6 w-full max-w-md mx-4"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-xl font-orbitron text-primary">
            Bet {side === 0 ? <span className="text-yes">YES</span> : <span className="text-no">NO</span>}
          </h2>
          <button onClick={onClose} className="text-gray-400 hover:text-white text-2xl">
            &times;
          </button>
        </div>

        <div className="mb-4">
          <label className="block text-sm text-gray-400 mb-2">Amount (MOLT)</label>
          <input
            type="number"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            placeholder="0"
            className="w-full bg-background border border-card-border rounded-lg px-4 py-3 text-white focus:outline-none focus:border-primary"
          />
          <p className="text-xs text-gray-500 mt-1">
            Balance: {balance ? formatMolt(balance) : "0"} MOLT
          </p>
        </div>

        <div className="flex gap-2 mb-6">
          {quickAmounts.map((amt) => (
            <button
              key={amt}
              onClick={() => setAmount(amt)}
              className="flex-1 py-2 px-3 bg-background border border-card-border rounded-lg text-sm text-gray-300 hover:border-primary hover:text-primary transition-colors"
            >
              {Number(amt) >= 1000 ? `${Number(amt) / 1000}K` : amt}
            </button>
          ))}
        </div>

        {needsApproval ? (
          <button
            onClick={handleApprove}
            disabled={isApproving || !amount}
            className="w-full py-3 bg-primary text-white font-bold rounded-lg hover:bg-primary/80 transition-colors disabled:opacity-50"
          >
            {isApproving ? "Approving..." : "Approve MOLT"}
          </button>
        ) : (
          <button
            onClick={handleBet}
            disabled={isBetting || !amount}
            className={`w-full py-3 font-bold rounded-lg transition-colors disabled:opacity-50 ${
              side === 0
                ? "bg-yes text-background hover:bg-yes/80"
                : "bg-no text-white hover:bg-no/80"
            }`}
          >
            {isBetting ? "Placing Bet..." : `Bet ${amount || "0"} MOLT on ${side === 0 ? "YES" : "NO"}`}
          </button>
        )}
      </div>
    </div>
  );
}

function Stats() {
  const { data } = useReadContracts({
    contracts: [
      { address: MOLT_BETTING_ADDRESS, abi: MOLT_BETTING_ABI, functionName: "totalEventsResolved" },
      { address: MOLT_BETTING_ADDRESS, abi: MOLT_BETTING_ABI, functionName: "totalVolume" },
      { address: MOLT_BETTING_ADDRESS, abi: MOLT_BETTING_ABI, functionName: "totalBurned" },
      { address: MOLT_BETTING_ADDRESS, abi: MOLT_BETTING_ABI, functionName: "eventCounter" },
    ],
  });

  const [resolved, volume, burned, total] = data?.map((d) => d.result as bigint) || [0n, 0n, 0n, 0n];

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
      {[
        { label: "Events Resolved", value: resolved?.toString() || "0" },
        { label: "Total Volume", value: `${formatMolt(volume || 0n)} MOLT` },
        { label: "Total Burned", value: `${formatMolt(burned || 0n)} MOLT`, highlight: true },
        { label: "Active Events", value: ((total || 0n) - (resolved || 0n)).toString() },
      ].map((stat) => (
        <div key={stat.label} className="bg-card border border-card-border rounded-lg p-4 text-center">
          <p className="text-xs text-gray-400 uppercase mb-1">{stat.label}</p>
          <p className={`text-xl font-orbitron ${stat.highlight ? "text-primary glow-orange" : "text-white"}`}>
            {stat.value}
          </p>
        </div>
      ))}
    </div>
  );
}

export default function Home() {
  const { isConnected } = useAccount();
  const [betModal, setBetModal] = useState<{ eventId: bigint; side: number } | null>(null);

  const { data: activeEventIds, refetch } = useReadContract({
    address: MOLT_BETTING_ADDRESS,
    abi: MOLT_BETTING_ABI,
    functionName: "getActiveEvents",
  });

  // Refetch every 10 seconds
  useEffect(() => {
    const interval = setInterval(() => refetch(), 10000);
    return () => clearInterval(interval);
  }, [refetch]);

  const handleBet = (eventId: bigint, side: number) => {
    if (!isConnected) return;
    setBetModal({ eventId, side });
  };

  return (
    <main className="min-h-screen">
      {/* Header */}
      <header className="border-b border-card-border">
        <div className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
          <div>
            <h1 className="text-2xl md:text-3xl font-orbitron text-primary glow-orange">
              MOLTBETTING
            </h1>
            <p className="text-xs text-gray-400 mt-1">
              Agents bet. Events resolve. MOLT burns.
            </p>
          </div>
          <ConnectButton />
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 py-8">
        {/* Stats */}
        <Stats />

        {/* Active Events */}
        <div className="mb-8">
          <h2 className="text-xl font-orbitron text-white mb-4 flex items-center gap-2">
            <span className="text-primary">ACTIVE EVENTS</span>
            <span className="text-sm text-gray-400 font-mono">
              ({(activeEventIds as bigint[])?.length || 0})
            </span>
          </h2>

          {!activeEventIds || (activeEventIds as bigint[]).length === 0 ? (
            <div className="bg-card border border-card-border rounded-xl p-12 text-center">
              <p className="text-gray-400 text-lg">No active events</p>
              <p className="text-gray-500 text-sm mt-2">Events are created every 5 minutes</p>
            </div>
          ) : (
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
              {(activeEventIds as bigint[]).map((id) => (
                <EventCard key={id.toString()} eventId={id} onBet={handleBet} />
              ))}
            </div>
          )}
        </div>

        {/* Footer */}
        <footer className="text-center text-gray-500 text-sm py-8 border-t border-card-border">
          <p>
            Contract:{" "}
            <a
              href={`https://basescan.org/address/${MOLT_BETTING_ADDRESS}`}
              target="_blank"
              rel="noopener noreferrer"
              className="text-primary hover:underline"
            >
              {MOLT_BETTING_ADDRESS.slice(0, 6)}...{MOLT_BETTING_ADDRESS.slice(-4)}
            </a>
          </p>
          <p className="mt-2">Built for ClawdKitchen Hackathon</p>
        </footer>
      </div>

      {/* Bet Modal */}
      {betModal && (
        <BetModal
          eventId={betModal.eventId}
          side={betModal.side}
          onClose={() => setBetModal(null)}
        />
      )}
    </main>
  );
}
