MOLT_BETTING_ABI = [
    {
        "type": "function",
        "name": "createEvent",
        "inputs": [
            {"name": "description", "type": "string"},
            {"name": "deadline", "type": "uint256"},
        ],
        "outputs": [{"name": "eventId", "type": "uint256"}],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "placeBet",
        "inputs": [
            {"name": "eventId", "type": "uint256"},
            {"name": "side", "type": "uint8"},
            {"name": "amount", "type": "uint256"},
        ],
        "outputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "resolveEvent",
        "inputs": [
            {"name": "eventId", "type": "uint256"},
            {"name": "winningSide", "type": "uint8"},
        ],
        "outputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "claimWinnings",
        "inputs": [{"name": "eventId", "type": "uint256"}],
        "outputs": [],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "getActiveEvents",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256[]"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "getEvent",
        "inputs": [{"name": "eventId", "type": "uint256"}],
        "outputs": [
            {
                "name": "",
                "type": "tuple",
                "components": [
                    {"name": "id", "type": "uint256"},
                    {"name": "description", "type": "string"},
                    {"name": "creator", "type": "address"},
                    {"name": "deadline", "type": "uint256"},
                    {"name": "yesPool", "type": "uint256"},
                    {"name": "noPool", "type": "uint256"},
                    {"name": "winningSide", "type": "uint8"},
                    {"name": "state", "type": "uint8"},
                    {"name": "createdAt", "type": "uint256"},
                    {"name": "resolvedAt", "type": "uint256"},
                ],
            }
        ],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "getUserBet",
        "inputs": [
            {"name": "eventId", "type": "uint256"},
            {"name": "user", "type": "address"},
        ],
        "outputs": [
            {"name": "amount", "type": "uint256"},
            {"name": "side", "type": "uint8"},
            {"name": "hasBet", "type": "bool"},
        ],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "userHasClaimed",
        "inputs": [
            {"name": "", "type": "uint256"},
            {"name": "", "type": "address"},
        ],
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "eventCounter",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
    },
]

ERC20_ABI = [
    {
        "type": "function",
        "name": "approve",
        "inputs": [
            {"name": "spender", "type": "address"},
            {"name": "amount", "type": "uint256"},
        ],
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
    },
    {
        "type": "function",
        "name": "allowance",
        "inputs": [
            {"name": "owner", "type": "address"},
            {"name": "spender", "type": "address"},
        ],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
    },
    {
        "type": "function",
        "name": "balanceOf",
        "inputs": [{"name": "account", "type": "address"}],
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
    },
]
