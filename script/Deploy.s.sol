// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "forge-std/Script.sol";
import "../src/MoltBetting.sol";

contract DeployScript is Script {
    // $MOLT token on Base Mainnet (new token)
    address constant MOLT_TOKEN = 0x630C7D03285De38F31461696ce2161E458A75B07;

    function run() external {
        uint256 deployerPrivateKey = vm.envUint("PRIVATE_KEY");

        vm.startBroadcast(deployerPrivateKey);

        MoltBetting betting = new MoltBetting(MOLT_TOKEN);

        console.log("MoltBetting deployed at:", address(betting));
        console.log("MOLT Token:", MOLT_TOKEN);

        vm.stopBroadcast();
    }
}
