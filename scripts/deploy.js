// scripts/deploy.js
const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  const [deployer] = await ethers.getSigners();
  console.log("Deploying with:", deployer.address);

  const Audit = await ethers.getContractFactory("Audit");
  const audit = await Audit.deploy();
  await audit.waitForDeployment();

  const contractAddress = await audit.getAddress();
  console.log("Audit deployed to:", contractAddress);

  // Extract and save ABI
  const abi = Audit.interface.formatJson();
  const abiPath = path.join(__dirname, "..", "backend", "AuditABI.json");
  fs.writeFileSync(abiPath, JSON.stringify(abi, null, 2));
  console.log("ABI saved to:", abiPath);

  // Update .env with contract address
  const envPath = path.join(__dirname, "..", ".env");
  let envContent = "";
  if (fs.existsSync(envPath)) {
    envContent = fs.readFileSync(envPath, "utf8");
    envContent = envContent.replace(
      /CONTRACT_ADDRESS=.*/,
      `CONTRACT_ADDRESS=${contractAddress}`
    );
  } else {
    envContent = `CONTRACT_ADDRESS=${contractAddress}\n`;
  }
  fs.writeFileSync(envPath, envContent);
  console.log("Contract address updated in .env");

  console.log("\n✅ Deployment complete!");
  console.log(`   Contract: ${contractAddress}`);
  console.log(`   Network: ${hre.network.name} (Chain ID: ${hre.network.chainId})`);
}

main()
  .then(() => process.exit(0))
  .catch((err) => {
    console.error(err);
    process.exit(1);
  });
