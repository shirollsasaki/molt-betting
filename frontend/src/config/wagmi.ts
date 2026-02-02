import { getDefaultConfig } from "@rainbow-me/rainbowkit";
import { base } from "wagmi/chains";

export const config = getDefaultConfig({
  appName: "MoltBetting",
  projectId: "moltbetting", // Get from walletconnect.com for production
  chains: [base],
  ssr: true,
});
