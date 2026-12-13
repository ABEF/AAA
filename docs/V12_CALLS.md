# Fixed-artwork V12 call sheet

Use with the [operator manual](OPERATOR_MANUAL.md) and the [fixed build](../profiles/fixed-artwork/FUNCTIONS.md). These are unsigned templates for 948 functions, 40 constructors and 13 ETH receivers. Select the deployment by runtime hash first. Do not enter example symbols in a wallet.

Before any action confirm the current role, seal, pause, canonical and exit state at one block. Resolve [amounts, IDs and review hashes](OPERATOR_MANUAL.md#resolve-ids-hashes-and-amounts) again after any drift. Use full NFT IDs unless the field specifies an ordinal. Use integer wei for ETH, raw token units for ZZZ, USD × 10¹⁸ for USD amounts, Unix seconds for deadlines and 100 basis points per percent. A liquidity minimum is in Uniswap liquidity units. Re-simulate the exact calldata, caller and separate value. Preserve pending receipts and never resend on an ambiguous outcome.

G indicates a management operation. B is bootstrap, K an authorized keeper, H a holder or permitted caller, N a nominee, P a public operation, M a bound module, C an authenticated callback, R a read and D construction. Review the caller column for every exception. Modifiers alone omit inline and delegated checks. A guarded read may require a specific caller. A pure unsupported setter always reverts.

Each row gives the deployed target under its contract heading, selector, ABI types in order, template, return shape, caller and source declaration in the [assembled capsule](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate). Source lines point to the implementing base or generated getter declaration. Parentheses in a type denote one tuple. Quoted examples inside tuples preserve integer precision. For receive use empty calldata only. For a transaction with return values use simulation and check events and resulting state after confirmation.

**Critical boundaries.** The public drop uses SeaDrop. TEAM and ALLOWLIST retain Merkle proofs. Check [mint3 identities](../profiles/fixed-artwork/FUNCTIONS.md#verify-the-profile-before-using-it) before configuring. Do not call the NFT callback or Vault fixture to mint. Principal return is irreversible. The owner fallback is available in Ready for positive unpaid allocations, even before a batch. Manual risk exceptions require a separate paused governance review. No bypass or signing is implied here.

## Find a contract

- **Safety, governance and permissions** — [AccessController](#zzzaccesscontroller)
- **Daily LP management** — [Vault](#zzzvault) · [Strategy](#zzzstrategy) · [RebalanceConfirmation](#zzzrebalanceconfirmation) · [Compounder](#zzzcompounder) · [Buyback](#zzzbuyback)
- **Pools, ranges, execution and prices** — [PoolRegistry](#zzzpoolregistry) · [ActivationAssets](#zzzactivationassets) · [PortfolioPolicy](#zzzportfoliopolicy) · [ProtocolPolicy](#zzzprotocolpolicy) · [Oracle](#zzzoracle) · [LPBalancer](#zzzlpbalancer) · [MigrationBudget](#zzzmigrationbudget)
- **LP rewards, royalties and claims** — [FeeController](#zzzfeecontroller) · [Membership](#zzzmembership) · [Rewards](#zzzrewards) · [RoyaltyRewards](#zzzroyaltyrewards) · [LPRewardConverter](#zzzlprewardconverter) · [ClaimRouter](#zzzclaimrouter)
- **Primary mint and sale stages** — [SeaDropMint](#zzzseadropmint)
- **Parking, holder return and canonical replacement** — [Migration](#zzzmigration) · [CanonicalHandoff](#zzzcanonicalhandoff)
- **NFTs, contributions and metadata** — [NFT](#zzznft) · [ActivationEntry](#zzzactivationentry) · [NFTMetadata](#zzznftmetadata)
- **Bound modules, helpers and factories** — [ContributionPricing](#zzzcontributionpricing) · [LiquidityManager](#zzzliquiditymanager) · [LPPositionExecutor](#zzzlppositionexecutor) · [LPBalanceMath](#zzzlpbalancemath) · [V4RouteExecutor](#zzzv4routeexecutor) · [CustodyValidation](#zzzcustodyvalidation) · [FeesCanonical](#zzzfeescanonical) · [RewardsCanonical](#zzzrewardscanonical) · [NFTCanonical](#zzznftcanonical) · [VaultCanonical](#zzzvaultcanonical) · [PythPriceFeed](#zzzpythpricefeed) · [V4SpotPriceFeed](#zzzv4spotpricefeed) · [ActivationAssetsFactory](#zzzactivationassetsfactory) · [RoyaltyFactory](#zzzroyaltyfactory) · [RoyaltyCodeData](#zzzroyaltycodedata)

## Safety, governance and permissions

### ZZZAccessController

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `N` `acceptGovernance()`<br>`0x238efcbc` nonpayable | `()` → `()` | `acceptGovernance()` | Accept governance authority | Pending nonzero governance wallet only, operating canonical state and no preparation.<br>`src/ZZZAccessController.sol:100` |
| `B` `bind(bytes32,address)`<br>`0x1f5a71ab` nonpayable | `(bytes32 id, address implementation)` → `()` | `bind(MODULE_ID, IMPLEMENTATION_ADDRESS)` | Bind protocol module | Bootstrap only, before seal.<br>`src/ZZZAccessController.sol:174` |
| `B` `bindProtocolPolicy(address)`<br>`0x9c59ab71` nonpayable | `(address implementation)` → `()` | `bindProtocolPolicy(IMPLEMENTATION_ADDRESS)` | Bind operating policy once | Bootstrap only, once before sealing. The implementation must have code, access() equal to this controller and PROTOCOL_POLICY_VERSION() equal to 2.<br>`src/ZZZAccessController.sol:184` |
| `G` `cancelPreparation(bytes32)`<br>`0xf0d1cc26` nonpayable | `(bytes32 noticeHash)` → `()` | `cancelPreparation(NOTICE_HASH)` | Cancel replacement preparation | Current governance directly while the exact preparation is active and canonical state is operating.<br>`src/ZZZAccessController.sol:167` |
| `G` `proposeGovernance(address)`<br>`0xc373a08e` nonpayable | `(address candidate)` → `()` | `proposeGovernance(CANDIDATE_ADDRESS)` | Propose next governance wallet | Current governance only, canonical operating state and no preparation. Controller-self/current-wallet candidates reject.<br>`src/ZZZAccessController.sol:94` |
| `B` `seal()`<br>`0x3fb27b85` nonpayable | `()` → `()` | `seal()` | Seal immutable protocol bindings | Bootstrap only, once.<br>`src/ZZZAccessController.sol:192` |
| `G` `setGuardian(address,bool)`<br>`0x2b8a1c5a` nonpayable | `(address who, bool enabled)` → `()` | `setGuardian(GUARDIAN_ADDRESS, true)` | Grant or revoke guardian | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration.<br>`src/ZZZAccessController.sol:228` |
| `G` `setKeeper(address,bool)`<br>`0xd1b9e853` nonpayable | `(address who, bool enabled)` → `()` | `setKeeper(KEEPER_ADDRESS, true)` | Grant or revoke keeper | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration.<br>`src/ZZZAccessController.sol:223` |
| `G` `setPaused(bool)`<br>`0x16c38b3c` nonpayable | `(bool state)` → `()` | `setPaused(true)` | Pause or resume ordinary operations | Current governance, bootstrap before seal, or an enabled guardian for state=true only. Canonical lifecycle guards remain independent.<br>`src/ZZZAccessController.sol:233` |
| `G` `startPreparation((uint256,address,bytes32,bytes32))`<br>`0x53f52e4c` nonpayable | `((uint256 destinationChain, address successorController, bytes32 deploymentCommitment, bytes32 reviewHash) notice)` → `()` | `startPreparation(["DESTINATION_CHAIN", "SUCCESSOR_CONTROLLER_ADDRESS", "DEPLOYMENT_COMMITMENT", "REVIEW_HASH"])` | Announce reviewed canonical replacement | Current governance directly, sealed canonical operating state.<br>`src/ZZZAccessController.sol:136` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `GOVERNANCE_VERSION()`<br>`0xf3f0172e` view | `()` → `(uint256)` | `GOVERNANCE_VERSION()` | Read governance version | Anyone; read-only.<br>`src/ZZZAccessController.sol:29` |
| `R` `activationAssetsFactory()`<br>`0x7df79b0e` view | `()` → `(address)` | `activationAssetsFactory()` | Read activation assets factory | Read-only; any caller.<br>`src/ZZZAccessController.sol:42` |
| `R` `bootstrap()`<br>`0xfb969b0a` view | `()` → `(address)` | `bootstrap()` | Read bootstrap | Anyone; read-only.<br>`src/ZZZAccessController.sol:35` |
| `R` `canConfigure(address)`<br>`0xe3a6cae9` view | `(address account)` → `(bool)` | `canConfigure(ACCOUNT_ADDRESS)` | Read can configure | Anyone; read-only.<br>`src/ZZZAccessController.sol:88` |
| `R` `canonicalHandoff()`<br>`0x2e0ea955` view | `()` → `(address)` | `canonicalHandoff()` | Read canonical handoff | Anyone; read-only.<br>`src/ZZZAccessController.sol:106` |
| `R` `canonicalSettling()`<br>`0x2a0b4a55` view | `()` → `(bool)` | `canonicalSettling()` | Read canonical settling | Anyone; read-only.<br>`src/ZZZAccessController.sol:47` |
| `R` `canonicalState()`<br>`0x1e264620` view | `()` → `(uint8)` | `canonicalState()` | Read canonical state | Anyone; read-only.<br>`src/ZZZAccessController.sol:46` |
| `R` `governance()`<br>`0x5aa6e675` view | `()` → `(address)` | `governance()` | Read governance | Anyone; read-only.<br>`src/ZZZAccessController.sol:30` |
| `R` `guardians(address)`<br>`0x0633b14a` view | `(address)` → `(bool)` | `guardians(TARGET_ADDRESS)` | Read guardians | Anyone; read-only.<br>`src/ZZZAccessController.sol:34` |
| `R` `isSealed()`<br>`0x631f9852` view | `()` → `(bool)` | `isSealed()` | Read is sealed | Anyone; read-only.<br>`src/ZZZAccessController.sol:36` |
| `R` `keeperAuthorized(address)`<br>`0x327ee458` view | `(address caller)` → `(bool)` | `keeperAuthorized(CALLER_ADDRESS)` | Read keeper authorized | Anyone; read-only.<br>`src/ZZZAccessController.sol:111` |
| `R` `keepers(address)`<br>`0x3bbd64bc` view | `(address)` → `(bool)` | `keepers(TARGET_ADDRESS)` | Read keepers | Anyone; read-only.<br>`src/ZZZAccessController.sol:33` |
| `R` `lpExitStarted()`<br>`0xffa71587` view | `()` → `(bool)` | `lpExitStarted()` | Read lp exit started | Anyone; read-only.<br>`src/ZZZAccessController.sol:39` |
| `R` `module(bytes32)`<br>`0xe8cffd1d` view | `(bytes32)` → `(address)` | `module(MODULE_ID)` | Read module | Anyone; read-only.<br>`src/ZZZAccessController.sol:32` |
| `R` `moduleAuthorized(bytes32,address)`<br>`0x83b90766` view | `(bytes32 id, address caller)` → `(bool)` | `moduleAuthorized(MODULE_ID, CALLER_ADDRESS)` | Read module authorized | Anyone; read-only.<br>`src/ZZZAccessController.sol:108` |
| `R` `paused()`<br>`0x5c975abb` view | `()` → `(bool)` | `paused()` | Read paused | Anyone; read-only.<br>`src/ZZZAccessController.sol:37` |
| `R` `pendingGovernance()`<br>`0xf39c38a0` view | `()` → `(address)` | `pendingGovernance()` | Read pending governance | Anyone; read-only.<br>`src/ZZZAccessController.sol:31` |
| `R` `preparationActive()`<br>`0x2237d515` view | `()` → `(bool)` | `preparationActive()` | Read preparation active | Anyone; read-only.<br>`src/ZZZAccessController.sol:40` |
| `R` `preparationHash()`<br>`0x8889fcb9` view | `()` → `(bytes32)` | `preparationHash()` | Read preparation hash | Anyone; read-only.<br>`src/ZZZAccessController.sol:50` |
| `R` `preparationNonce()`<br>`0xae300aab` view | `()` → `(uint256)` | `preparationNonce()` | Read preparation nonce | Anyone; read-only.<br>`src/ZZZAccessController.sol:49` |
| `R` `preparationNotice()`<br>`0x6e54db9b` view | `()` → `(uint256 destinationChain, address successorController, bytes32 deploymentCommitment, bytes32 reviewHash)` | `preparationNotice()` | Read preparation notice | Anyone; read-only.<br>`src/ZZZAccessController.sol:60` |
| `R` `preparationReadyDestination()`<br>`0x6b6e9599` view | `()` → `(bool)` | `preparationReadyDestination()` | Read preparation ready destination | Anyone; read-only.<br>`src/ZZZAccessController.sol:48` |
| `R` `preparationStartedAt()`<br>`0x33ef3821` view | `()` → `(uint256)` | `preparationStartedAt()` | Read preparation started at | Anyone; read-only.<br>`src/ZZZAccessController.sol:51` |
| `R` `protocolPolicy()`<br>`0xc3b64480` view | `()` → `(address)` | `protocolPolicy()` | Read protocol policy | Anyone; read-only.<br>`src/ZZZAccessController.sol:45` |
| `R` `royaltyFactory()`<br>`0x4b241112` view | `()` → `(address)` | `royaltyFactory()` | Read royalty factory | Anyone; read-only.<br>`src/ZZZAccessController.sol:41` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `canonicalTransition(uint8,bool,bool)`<br>`0x75976a51` nonpayable | `(uint8 state, bool settling, bool clearPreparation)` → `()` | `canonicalTransition(STATE, SETTLING, CLEAR_PREPARATION)` | Advance canonical controller phase | Bound canonicalHandoff only; internal protocol endpoint, not an operator shortcut.<br>`src/ZZZAccessController.sol:125` |
| `M` `startLPExit()`<br>`0x35b6b225` nonpayable | `()` → `()` | `startLPExit()` | Authorize terminal LP shutdown | Only the fixed Vault, sealed and paused, in canonical operating state with no preparation active.<br>`src/ZZZAccessController.sol:116` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address,address)`<br>`constructor` nonpayable | `(address initialGovernance, address initialKeeper, address initialGuardian)` → `()` | `constructor(INITIAL_GOVERNANCE_ADDRESS, INITIAL_KEEPER_ADDRESS, INITIAL_GUARDIAN_ADDRESS)` | Deploy bound implementation | Deployment only; three static nonzero address arguments. A governance wallet cannot be the controller itself.<br>`src/ZZZAccessController.sol:76` |


## Daily LP management

### ZZZVault

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `reservePool(bytes32,uint256)`<br>`0xc47b98f7` nonpayable | `(bytes32 pool, uint256 bucket)` → `()` | `reservePool(POOL_ID, BUCKET_ID)` | Reserve canonical custody capacity | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: no terminal LP exit.<br>`onlyGovernance principalOperating`<br>`src/ZZZVault.sol:113` |

**Keeper**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `K` `rebalance(uint256,uint128,uint256)`<br>`0x5b2a63ee` nonpayable | `(uint256 id, uint128 minimumLiquidity, uint256 deadline)` → `()` | `rebalance(BUCKET_ID, MINIMUM_LIQUIDITY, UNIX_DEADLINE)` | Replace shared LP positions | Wallet must be keeper-authorized, including governance if it calls directly; live/operating and on-chain eligibility/cooldown required. Original keeper authorization and unpaused state are rechecked after external work.<br>`onlyKeeper live operating principalOperating nonReentrant`<br>`src/ZZZVault.sol:498` |

**User and public calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `H` `activate(uint256,bytes32,uint256,uint256,uint128,uint256)`<br>`0x3dd70670` payable | `(uint256 id, bytes32 poolId, uint256 amount0, uint256 amount1, uint128 minimumLiquidity, uint256 deadline)` → `()` | `activate(NFT_ID, POOL_ID, ETH_INPUT_WEI, 0, MINIMUM_LIQUIDITY, UNIX_DEADLINE) value=ETH_INPUT_WEI wei` | Activate dormant NFT liquidity | Current NFT owner or the authenticated fixed Activation Entry; live/operating.<br>`live operating principalOperating nonReentrant`<br>`src/ZZZVault.sol:244` |
| `P` `collectFees(uint256,uint256)`<br>`0x6cae7bf7` nonpayable | `(uint256 id, uint256 deadline)` → `()` | `collectFees(BUCKET_ID, UNIX_DEADLINE)` | Harvest and allocate fees | Permissionless while live and canonical accounting is active.<br>`live nonReentrant canonicalAccounting principalOperating`<br>`src/ZZZVault.sol:392` |
| `H` `increase(uint256,uint256,uint256,uint128,uint256)`<br>`0x6f170d77` payable | `(uint256 id, uint256 amount0, uint256 amount1, uint128 minimumLiquidity, uint256 deadline)` → `()` | `increase(NFT_ID, ETH_INPUT_WEI, 0, MINIMUM_LIQUIDITY, UNIX_DEADLINE) value=ETH_INPUT_WEI wei` | Grow existing attached LP | Current NFT owner or authenticated fixed Entry; live/operating.<br>`live operating principalOperating nonReentrant`<br>`src/ZZZVault.sol:270` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `ACCOUNTING_VERSION()`<br>`0xebbc42b6` view | `()` → `(uint256)` | `ACCOUNTING_VERSION()` | Read accounting version | Anyone; read-only.<br>`src/ZZZVault.sol:50` |
| `R` `MAX_BUCKETS()`<br>`0x15aaea17` view | `()` → `(uint256)` | `MAX_BUCKETS()` | Read max buckets | Anyone; read-only.<br>`src/ZZZVault.sol:42` |
| `R` `RESIDUAL_EXIT_VERSION()`<br>`0x59d509f7` view | `()` → `(uint256)` | `RESIDUAL_EXIT_VERSION()` | Read residual exit version | Anyone; read-only.<br>`src/ZZZVault.sol:51` |
| `R` `RESIDUAL_REINVEST_VERSION()`<br>`0x168da54f` view | `()` → `(uint256)` | `RESIDUAL_REINVEST_VERSION()` | Read residual reinvest capability | Anyone; read-only.<br>`src/ZZZVault.sol:52` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `bucketAt(uint256)`<br>`0x775c1893` view | `(uint256 index)` → `(uint256)` | `bucketAt(0)` | Read bucket at | Anyone; read-only.<br>`src/ZZZVault.sol:94` |
| `R` `bucketCount()`<br>`0xc2f5673e` view | `()` → `(uint256)` | `bucketCount()` | Read bucket count | Anyone; read-only.<br>`src/ZZZVault.sol:90` |
| `R` `bucketTotalShares(uint256)`<br>`0x21d15169` view | `(uint256)` → `(uint256)` | `bucketTotalShares(BUCKET_ID)` | Read bucket total shares | Anyone; read-only.<br>`src/ZZZVault.sol:35` |
| `R` `canonicalChainId()`<br>`0x0c7bdd72` view | `()` → `(uint256)` | `canonicalChainId()` | Read canonical chain id | Anyone; read-only.<br>`src/ZZZVault.sol:48` |
| `R` `canonicalModule()`<br>`0x05819b68` view | `()` → `(address)` | `canonicalModule()` | Read canonical module | Anyone; read-only.<br>`src/ZZZVault.sol:98` |
| `R` `contributionUSD(uint256)`<br>`0xde43d32b` view | `(uint256)` → `(uint256)` | `contributionUSD(NFT_ID)` | Read contribution usd | Anyone; read-only.<br>`src/ZZZVault.sol:34` |
| `R` `group(uint256)`<br>`0x0bd0e7fa` view | `(uint256 bucket)` → `((bytes32 poolId, uint256 lpTokenId, uint256 idle0, uint256 idle1, uint256 depositUSD, uint160 centerX96, uint64 lastRebalance, uint8 status))` | `group(BUCKET_ID)` | Read group | Anyone; read-only.<br>`src/ZZZVault.sol:86` |
| `R` `homePoolId(uint256)`<br>`0x5e13b825` view | `(uint256)` → `(bytes32)` | `homePoolId(BUCKET_ID)` | Read home pool id | Anyone; read-only.<br>`src/ZZZVault.sol:36` |
| `R` `migrationBudget()`<br>`0x7d13e4db` view | `()` → `(address)` | `migrationBudget()` | Read migration budget | Anyone; read-only.<br>`src/ZZZVault.sol:49` |
| `R` `mintPolicyFingerprint()`<br>`0x1eae20e6` view | `()` → `(bytes32)` | `mintPolicyFingerprint()` | Read current mint policy | Anyone; read-only.<br>`src/ZZZVault.sol:223` |
| `R` `mintPrice()`<br>`0x6817c76c` view | `()` → `(uint256)` | `mintPrice()` | Read mint price | Anyone; read-only.<br>`src/ZZZVault.sol:217` |
| `R` `mintProceedsRecipient()`<br>`0x782467ca` view | `()` → `(address)` | `mintProceedsRecipient()` | Read mint proceeds recipient | Anyone; read-only.<br>`src/ZZZVault.sol:220` |
| `R` `nftBucket(uint256)`<br>`0x375017cb` view | `(uint256)` → `(uint256)` | `nftBucket(NFT_ID)` | Read NFT custody bucket | Anyone; read-only.<br>`src/ZZZVault.sol:32` |
| `R` `nftStatus(uint256)`<br>`0x9eb85b70` view | `(uint256 id)` → `(uint8)` | `nftStatus(NFT_ID)` | Read nft status | Anyone; read-only.<br>`src/ZZZVault.sol:80` |
| `R` `poolBucket(bytes32)`<br>`0x7fb4c405` view | `(bytes32)` → `(uint256)` | `poolBucket(POOL_ID)` | Read pool custody bucket | Anyone; read-only.<br>`src/ZZZVault.sol:37` |
| `R` `sequence()`<br>`0x529d15cc` view | `()` → `(uint256)` | `sequence()` | Read sequence | Anyone; read-only.<br>`src/ZZZVault.sol:47` |
| `R` `sharesOf(uint256)`<br>`0x878ecfec` view | `(uint256)` → `(uint256)` | `sharesOf(NFT_ID)` | Read shares of | Anyone; read-only.<br>`src/ZZZVault.sol:33` |
| `R` `totalIdle(address)`<br>`0x3911e94a` view | `(address)` → `(uint256)` | `totalIdle(TARGET_ADDRESS)` | Read total idle | Anyone; read-only.<br>`src/ZZZVault.sol:45` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `beginLPExit()`<br>`0x5f55fa6d` nonpayable | `()` → `()` | `beginLPExit()` | Commit terminal principal lock | Only fixed Migration; operating canonical lifecycle; Access additionally requires sealed and globally paused.<br>`onlyModule operating nonReentrant`<br>`src/ZZZVault.sol:547` |
| `M` `canonicalBarrier()`<br>`0x0ccac6af` nonpayable | `()` → `()` | `canonicalBarrier()` | Set canonical accounting barrier | Only fixed VaultCanonical.<br>`nonReentrant`<br>`src/ZZZVault.sol:696` |
| `M` `canonicalSend(address,address,uint256)`<br>`0x95fd1110` nonpayable | `(address token, address destination, uint256 amount)` → `()` | `canonicalSend(ZZZ_ADDRESS, DESTINATION_ADDRESS, AMOUNT)` | Send authenticated canonical backing | Only fixed VaultCanonical.<br>`src/ZZZVault.sol:691` |
| `M` `canonicalWrite(uint8,bytes)`<br>`0x9dfad6d8` nonpayable | `(uint8 kind, bytes row)` → `()` | `canonicalWrite(KIND, ROW)` | Write authenticated imported accounting | Only fixed VaultCanonical during importer state.<br>`src/ZZZVault.sol:657` |
| `M` `closeResidual(uint256,uint256)`<br>`0x1343da63` nonpayable | `(uint256 id, uint256 deadline)` → `()` | `closeResidual(BUCKET_ID, UNIX_DEADLINE)` | Close residual; retain main | Only the sealed Migration module; globally paused, operating/preparation-free canonical lifecycle, no terminal exit; nonreentrant.<br>`onlyModule operating principalOperating nonReentrant`<br>`src/ZZZVault.sol:582` |
| `M` `compound(uint256,uint128,uint256)`<br>`0xd65cdd98` nonpayable | `(uint256 id, uint128 minimumLiquidity, uint256 deadline)` → `()` | `compound(BUCKET_ID, MINIMUM_LIQUIDITY, UNIX_DEADLINE)` | Reinvest designated LP reserves | Only the fixed Compounder module; live/operating.<br>`onlyModule live operating principalOperating nonReentrant`<br>`src/ZZZVault.sol:413` |
| `M` `emergencyRebalance(uint256,uint128,uint256)`<br>`0x42831bbd` nonpayable | `(uint256 id, uint128 minimumLiquidity, uint256 deadline)` → `()` | `emergencyRebalance(BUCKET_ID, MINIMUM_LIQUIDITY, UNIX_DEADLINE)` | Execute typed manual LP operation | Fixed Migration module only, operating/before terminal exit/nonreentrant; Budget validates sealed paused-governance context.<br>`onlyModule operating principalOperating nonReentrant`<br>`src/ZZZVault.sol:512` |
| `M` `exitBucketToHolders(uint256,uint256,uint256,uint256)`<br>`0x34e606a5` nonpayable | `(uint256 id, uint256 minimumETH, uint256 minimumZZZ, uint256 deadline)` → `(uint256 amountETH, uint256 amountZZZ)` | `exitBucketToHolders(BUCKET_ID, MINIMUM_ETH_WEI, MINIMUM_ZZZ, UNIX_DEADLINE)` | Return bucket principal internally | Only fixed Migration; sealed module authorization, operating lifecycle, global pause and irreversible LP-exit flag.<br>`onlyModule operating nonReentrant`<br>`src/ZZZVault.sol:554` |
| `M` `mintDormant(bytes32)`<br>`0x4b7944f5` payable | `(bytes32 expectedMintPolicy)` → `(uint256 id)` | `mintDormant(ACTIVE_BATCH_FINGERPRINT) value=0 wei` | Record SeaDrop dormant identity | Fixed NFT for the fresh SeaDrop callback; the explicitly unbound direct fixture alone retains a paid user branch. Sealed/live/operating/nonterminal and nonReentrant.<br>`live operating principalOperating nonReentrant`<br>`src/ZZZVault.sol:226` |
| `M` `movePool(uint256,bytes32,uint128,uint256)`<br>`0x3abca3b7` nonpayable | `(uint256 id, bytes32 newPool, uint128 minimumLiquidity, uint256 deadline)` → `()` | `movePool(BUCKET_ID, POOL_ID, MINIMUM_LIQUIDITY, UNIX_DEADLINE)` | Execute authenticated pool movement | Only fixed Migration; live/operating.<br>`onlyModule live operating principalOperating nonReentrant`<br>`src/ZZZVault.sol:618` |
| `C` `onERC721Received(address,address,uint256,bytes)`<br>`0x150b7a02` view | `(address, address, uint256, bytes)` → `(bytes4)` | `onERC721Received(TARGET_ADDRESS, TARGET_ADDRESS, INPUT2, ENCODED_BYTES)` | Read on erc721 received | Only the position-manager identity accepted by the fixed Budget.<br>`src/ZZZVault.sol:650` |
| `M` `park(uint256,uint256)`<br>`0x99942cb4` nonpayable | `(uint256 id, uint256 deadline)` → `()` | `park(BUCKET_ID, UNIX_DEADLINE)` | Close LP into attributed idle | Only fixed Migration, using its reviewed paused parking workflow.<br>`onlyModule nonReentrant canonicalAccounting principalOperating`<br>`src/ZZZVault.sol:593` |
| `M` `resume(uint256,bytes32,uint128,uint256)`<br>`0x87ff232e` nonpayable | `(uint256 id, bytes32 newPool, uint128 minimumLiquidity, uint256 deadline)` → `()` | `resume(BUCKET_ID, POOL_ID, MINIMUM_LIQUIDITY, UNIX_DEADLINE)` | Redeploy parked LP principal | Only fixed Migration; live/operating.<br>`onlyModule live operating principalOperating nonReentrant`<br>`src/ZZZVault.sol:604` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,uint256,address)`<br>`constructor` nonpayable | `(address controller, uint256 nftHomeChain, address budget)` → `()` | `constructor(CONTROLLER_ADDRESS, NFT_HOME_CHAIN, BUDGET_ADDRESS)` | Deploy bound implementation | Deployment only; nonzero home chain equal to block.chainid, matching Budget controller/capability and prebound policy required.<br>`ZZZModule`<br>`src/ZZZVault.sol:64` |
| `M` `receive()`<br>`receive` payable | `()` → `()` | `receive() value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement | Only bound LiquidityManager, FeeController or VaultCanonical; Budget authenticates sender.<br>`src/ZZZVault.sol:75` |

### ZZZStrategy

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `setAdditionalLossBps(uint16,bytes32)`<br>`0x38aef577` nonpayable | `(uint16 limit, bytes32 reviewHash)` → `()` | `setAdditionalLossBps(1, REVIEW_HASH)` | Set additional execution-loss limit | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation.<br>`onlyGovernance operating`<br>`src/ZZZStrategy.sol:66` |
| `G` `setKeeperRangePolicy(bytes32,bool,uint16,uint16,uint32,bytes32)`<br>`0x67d9fb43` nonpayable | `(bytes32 poolId, bool enabled, uint16 narrowTriggerBps, uint16 widenTriggerBps, uint32 minInterval, bytes32 reviewHash)` → `()` | `setKeeperRangePolicy(POOL_ID, false, NARROW_TRIGGER_BPS, WIDEN_TRIGGER_BPS, MIN_INTERVAL, REVIEW_HASH)` | Configure approved range choices | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation.<br>`onlyGovernance operating`<br>`src/ZZZStrategy.sol:136` |
| `G` `setRangeOrientation(bytes32,uint8)`<br>`0xd89ee191` nonpayable | `(bytes32 poolId, uint8 orientation)` → `()` | `setRangeOrientation(POOL_ID, ORIENTATION)` | Configure human-price range orientation | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation.<br>`onlyGovernance operating`<br>`src/ZZZStrategy.sol:119` |

**Keeper**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `K` `applyKeeperRange(bytes32)`<br>`0xf822a61f` nonpayable | `(bytes32 poolId)` → `(uint16 next)` | `applyKeeperRange(POOL_ID)` | Apply approved range choice | Enabled keeper; sealed, unpaused normal canonical operation with no preparation.<br>`onlyKeeper live operating principalOperating`<br>`src/ZZZStrategy.sol:194` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `EXECUTION_PRICE_VERSION()`<br>`0x6c52d989` view | `()` → `(uint256)` | `EXECUTION_PRICE_VERSION()` | Read execution pricing version | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZStrategy.sol:26` |
| `R` `EXECUTION_QUALITY_VERSION()`<br>`0xdefb0ea2` view | `()` → `(uint256)` | `EXECUTION_QUALITY_VERSION()` | Read execution quality version | Anyone; read-only.<br>`src/ZZZStrategy.sol:25` |
| `R` `MAINTENANCE_POLICY_VERSION()`<br>`0x65aa54c8` view | `()` → `(uint256)` | `MAINTENANCE_POLICY_VERSION()` | Read maintenance policy version | Anyone; read-only.<br>`src/ZZZStrategy.sol:20` |
| `R` `MAX_ADDITIONAL_LOSS_BPS()`<br>`0xb53a675f` view | `()` → `(uint256)` | `MAX_ADDITIONAL_LOSS_BPS()` | Read max additional loss bps | Anyone; read-only.<br>`src/ZZZStrategy.sol:27` |
| `R` `PORTFOLIO_VERSION()`<br>`0xcb5842c1` view | `()` → `(uint256)` | `PORTFOLIO_VERSION()` | Read portfolio version | Anyone; read-only.<br>`src/ZZZStrategy.sol:22` |
| `R` `RANGE_POLICY_VERSION()`<br>`0x8c74e830` view | `()` → `(uint256)` | `RANGE_POLICY_VERSION()` | Read range policy version | Anyone; read-only.<br>`src/ZZZStrategy.sol:18` |
| `R` `REBALANCE_CONFIRMATION_VERSION()`<br>`0xe74be314` view | `()` → `(uint256)` | `REBALANCE_CONFIRMATION_VERSION()` | Read rebalance confirmation version | Anyone; read-only.<br>`src/ZZZStrategy.sol:21` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `activeKeeperRangePolicies()`<br>`0x8fccd9cf` view | `()` → `(uint256)` | `activeKeeperRangePolicies()` | Read active keeper range policies | Anyone; read-only.<br>`src/ZZZStrategy.sol:42` |
| `R` `additionalLossBps()`<br>`0x8eee3b9e` view | `()` → `(uint16)` | `additionalLossBps()` | Read additional loss bps | Anyone; read-only.<br>`src/ZZZStrategy.sol:28` |
| `R` `compoundPlan(uint256,uint256,uint256)`<br>`0x3bc89f87` view | `(uint256 id, uint256 amount0, uint256 amount1)` → `(bool, uint256, uint256)` | `compoundPlan(BUCKET_ID, AMOUNT0, AMOUNT1)` | Read compound plan | Anyone; read-only.<br>`src/ZZZStrategy.sol:284` |
| `R` `executionQualityRevision()`<br>`0x6eac0756` view | `()` → `(uint64)` | `executionQualityRevision()` | Read execution quality revision | Anyone; read-only.<br>`src/ZZZStrategy.sol:29` |
| `R` `keeperRangePolicy(bytes32)`<br>`0xbeca7b9f` view | `(bytes32)` → `(bool enabled, uint16 narrowTriggerBps, uint16 widenTriggerBps, uint32 minInterval, uint64 lastChange, bytes32 configurationHash, bytes32 reviewHash)` | `keeperRangePolicy(POOL_ID)` | Read keeper range policy | Anyone; read-only.<br>`src/ZZZStrategy.sol:41` |
| `R` `keeperRangeTarget(bytes32)`<br>`0x63dd94f4` view | `(bytes32 poolId)` → `(uint16 next)` | `keeperRangeTarget(POOL_ID)` | Read keeper range target | Anyone; read-only.<br>`src/ZZZStrategy.sol:173` |
| `R` `minimumOutput(bytes32,bool,uint256)`<br>`0x14456c7e` view | `(bytes32 poolId, bool direction, uint256 amount)` → `(uint256)` | `minimumOutput(POOL_ID, DIRECTION, AMOUNT)` | Read minimum output | Anyone; read-only.<br>`src/ZZZStrategy.sol:76` |
| `R` `minimumOutputForExit(bytes32,bool,uint256)`<br>`0x39b3026c` view | `(bytes32 poolId, bool direction, uint256 amount)` → `(uint256)` | `minimumOutputForExit(POOL_ID, DIRECTION, AMOUNT)` | Read minimum output for exit | Anyone; read-only.<br>`src/ZZZStrategy.sol:81` |
| `R` `needsRebalance(uint256)`<br>`0x2163d45c` view | `(uint256 id)` → `(bool)` | `needsRebalance(BUCKET_ID)` | Check raw adjustment need | Anyone; read-only.<br>`src/ZZZStrategy.sol:224` |
| `R` `portfolioPolicy()`<br>`0xdb6416da` view | `()` → `(address)` | `portfolioPolicy()` | Read portfolio policy | Anyone; read-only.<br>`src/ZZZStrategy.sol:24` |
| `R` `rangeOrientation(bytes32)`<br>`0x11244d43` view | `(bytes32)` → `(uint8)` | `rangeOrientation(POOL_ID)` | Read range orientation | Anyone; read-only.<br>`src/ZZZStrategy.sol:31` |
| `R` `rangeUpdatePending(uint256)`<br>`0x5c1692a9` view | `(uint256 id)` → `(bool)` | `rangeUpdatePending(BUCKET_ID)` | Read range update pending | Anyone; read-only.<br>`src/ZZZStrategy.sol:264` |
| `R` `rebalanceCondition(uint256)`<br>`0xa1b007bf` view | `(uint256 id)` → `(uint8 side, bool manual)` | `rebalanceCondition(BUCKET_ID)` | Read rebalance condition | Anyone; read-only.<br>`src/ZZZStrategy.sol:234` |
| `R` `rebalanceConfirmation()`<br>`0xe84c8a30` view | `()` → `(address)` | `rebalanceConfirmation()` | Read rebalance confirmation | Anyone; read-only.<br>`src/ZZZStrategy.sol:23` |
| `R` `rebalanceObservation(uint256)`<br>`0x632baefd` view | `(uint256 id)` → `(uint8 side, bytes32 identity, bool manual)` | `rebalanceObservation(BUCKET_ID)` | Read rebalance observation | Anyone; read-only.<br>`src/ZZZStrategy.sol:60` |
| `R` `rebalanceReady(uint256)`<br>`0x3053cd2d` view | `(uint256 id)` → `(bool)` | `rebalanceReady(BUCKET_ID)` | Read rebalance ready | Anyone; read-only.<br>`src/ZZZStrategy.sol:59` |
| `R` `swapPlan(bytes32,uint256,uint256)`<br>`0x26b49871` view | `(bytes32 poolId, uint256 amount0, uint256 amount1)` → `(bool zeroForOne, uint256 amountIn, uint256 minimumOut)` | `swapPlan(POOL_ID, AMOUNT0, AMOUNT1)` | Read swap plan | Anyone; read-only.<br>`src/ZZZStrategy.sol:276` |
| `R` `target(bytes32)`<br>`0x90c9d877` view | `(bytes32 poolId)` → `(int24 lower, int24 upper, uint160 referenceX96)` | `target(POOL_ID)` | Read target | Anyone; read-only.<br>`src/ZZZStrategy.sol:109` |
| `R` `validateExitPrice(bytes32)`<br>`0x897051c6` view | `(bytes32 poolId)` → `(uint160 spotX96)` | `validateExitPrice(POOL_ID)` | Read validate exit price | Anyone; read-only.<br>`src/ZZZStrategy.sol:207` |
| `R` `validatePrice(bytes32)`<br>`0xb23e439f` view | `(bytes32 poolId)` → `(uint160 spotX96)` | `validatePrice(POOL_ID)` | Read validate price | Anyone; read-only.<br>`src/ZZZStrategy.sol:202` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address,address)`<br>`constructor` nonpayable | `(address controller, address portfolio, address confirmation)` → `()` | `constructor(CONTROLLER_ADDRESS, PORTFOLIO_ADDRESS, CONFIRMATION_ADDRESS)` | Deploy bound implementation | Deployment only; checks code,matching controller,Portfolio2/confirmation3. Parents resolve through sealed module bindings.<br>`ZZZModule`<br>`src/ZZZStrategy.sol:49` |

### ZZZRebalanceConfirmation

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `configure(uint32,uint32,bytes32)`<br>`0x021b0ecd` nonpayable | `(uint32 secondsRequired, uint32 maximumGap, bytes32 reviewed)` → `()` | `configure(600, 300, REVIEW_HASH)` | Configure sampled confirmation timing | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, no terminal LP exit, nonReentrant.<br>`onlyGovernance operating principalOperating nonReentrant`<br>`src/ZZZRebalanceConfirmation.sol:63` |
| `G` `setRequireReferenceExit(bool,bytes32)`<br>`0xe794c51d` nonpayable | `(bool required, bytes32 reviewed)` → `()` | `setRequireReferenceExit(REQUIRED, REVIEWED)` | Configure independent trigger corroboration | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, no terminal LP exit, nonReentrant.<br>`onlyGovernance operating principalOperating nonReentrant`<br>`src/ZZZRebalanceConfirmation.sol:71` |

**Keeper**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `K` `observe(uint256)`<br>`0x80020513` nonpayable | `(uint256 bucket)` → `(bool)` | `observe(BUCKET_ID)` | Record sampled trigger evidence | Authorized keeper; sealed/unpaused, operating canonical lifecycle and no principal exit; nonreentrant.<br>`onlyKeeper live operating principalOperating nonReentrant`<br>`src/ZZZRebalanceConfirmation.sol:192` |
| `K` `resetObservation(uint256)`<br>`0x7cd5329f` nonpayable | `(uint256 bucket)` → `()` | `resetObservation(BUCKET_ID)` | Clear stale sampled evidence | Authorized keeper; operating canonical lifecycle and no principal exit. Ordinary global pause is allowed; nonreentrant.<br>`onlyKeeper operating principalOperating nonReentrant`<br>`src/ZZZRebalanceConfirmation.sol:186` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `MAX_DURATION()`<br>`0xb1724b46` view | `()` → `(uint32)` | `MAX_DURATION()` | Read max duration | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:34` |
| `R` `REBALANCE_CONFIRMATION_VERSION()`<br>`0xe74be314` view | `()` → `(uint256)` | `REBALANCE_CONFIRMATION_VERSION()` | Read rebalance confirmation version | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:33` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `condition(uint256)`<br>`0xf24fc903` view | `(uint256 bucket)` → `(uint8 side, bytes32 identity, bool manual)` | `condition(BUCKET_ID)` | Read sampled trigger condition | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:90` |
| `R` `controlFingerprint(bytes32)`<br>`0x49bfedf4` view | `(bytes32 poolId)` → `(bytes32)` | `controlFingerprint(POOL_ID)` | Read current control identity | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:140` |
| `R` `duration()`<br>`0x0fb5a6b4` view | `()` → `(uint32)` | `duration()` | Read duration | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:35` |
| `R` `emergencyReady(uint256)`<br>`0x756d8b86` view | `(uint256 bucket)` → `(bool)` | `emergencyReady(BUCKET_ID)` | Read emergency ready | Actual Vault-owned Budget only, globally paused and valid same-bucket context.<br>`src/ZZZRebalanceConfirmation.sol:172` |
| `R` `marketSides(uint256)`<br>`0x402d45ed` view | `(uint256 bucket)` → `(uint8 physical, uint8 referenceSide)` | `marketSides(BUCKET_ID)` | Read market sides | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:119` |
| `R` `maxObservationGap()`<br>`0xe6935d90` view | `()` → `(uint32)` | `maxObservationGap()` | Read max observation gap | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:37` |
| `R` `observationFingerprint(uint256,bytes32)`<br>`0x8c2ce9a8` view | `(uint256 bucket, bytes32 poolId)` → `(bytes32)` | `observationFingerprint(BUCKET_ID, POOL_ID)` | Read observation fingerprint | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:145` |
| `R` `observations(uint256)`<br>`0x252c09d7` view | `(uint256)` → `(bytes32 identity, uint64 firstSeen, uint64 lastSeen, uint8 side)` | `observations(BUCKET_ID)` | Read observations | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:47` |
| `R` `policyRevision()`<br>`0x26a7d805` view | `()` → `(uint64)` | `policyRevision()` | Read policy revision | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:38` |
| `R` `ready(uint256)`<br>`0xf0bd2b9e` view | `(uint256 bucket)` → `(bool)` | `ready(BUCKET_ID)` | Check sampled adjustment readiness | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:163` |
| `R` `referenceReviewHash()`<br>`0x46c8939e` view | `()` → `(bytes32)` | `referenceReviewHash()` | Read reference review hash | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:45` |
| `R` `requireReferenceExit()`<br>`0xbd52bbe8` view | `()` → `(bool)` | `requireReferenceExit()` | Read require reference exit | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:44` |
| `R` `reviewHash()`<br>`0xe85c29ff` view | `()` → `(bytes32)` | `reviewHash()` | Read review hash | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:39` |
| `R` `strategy()`<br>`0xa8c62e76` view | `()` → `(address)` | `strategy()` | Read strategy | Anyone; read-only.<br>`src/ZZZRebalanceConfirmation.sol:59` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `invalidatePolicy()`<br>`0x3322b3a5` nonpayable | `()` → `()` | `invalidatePolicy()` | Invalidate sampled policy evidence | Only controller-bound Strategy; operating canonical lifecycle. Pause/completed LP exit do not block revision-only invalidation.<br>`operating`<br>`src/ZZZRebalanceConfirmation.sol:83` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address controller)` → `()` | `constructor(CONTROLLER_ADDRESS)` | Deploy bound implementation | Deployment only; Strategy parent is controller-derived after binding,not immutable constructor caller.<br>`ZZZModule`<br>`src/ZZZRebalanceConfirmation.sol:56` |

### ZZZCompounder

**Keeper**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `K` `compound(uint256,uint128,uint256)`<br>`0xd65cdd98` nonpayable | `(uint256 id, uint128 minimumLiquidity, uint256 deadline)` → `()` | `compound(BUCKET_ID, MINIMUM_LIQUIDITY, UNIX_DEADLINE)` | Reinvest designated LP reserves | Authorized keeper; live/operating. Original keeper authorization and unpaused state are rechecked after external work.<br>`onlyKeeper live operating`<br>`src/ZZZCompounder.sol:10` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address controller)` → `()` | `constructor(CONTROLLER_ADDRESS)` | Deploy bound implementation | Deployment only; required creator/controller/parent checks apply before this instance can be bound/sealed.<br>`ZZZModule`<br>`src/ZZZCompounder.sol:9` |

### ZZZBuyback

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `setMaximumTradeUSD(uint256,bytes32)`<br>`0x2adb079d` nonpayable | `(uint256 limit, bytes32 reviewHash)` → `()` | `setMaximumTradeUSD(1, REVIEW_HASH)` | Set reviewed buyback maximum | Before sealing: current bootstrap only. After sealing: current governance only. Canonical operating state and no preparation are required before/after work; ordinary pause does not block configuration. No timelock; nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/ZZZBuyback.sol:31` |
| `G` `setOperatingTradeUSD(uint256)`<br>`0xe3ae0a2f` nonpayable | `(uint256 limit)` → `()` | `setOperatingTradeUSD(1)` | Set buyback operating amount | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/ZZZBuyback.sol:40` |

**Keeper**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `K` `execute(address,uint256,bytes32,uint256)`<br>`0xa8c162fb` nonpayable | `(address token, uint256 amount, bytes32 poolId, uint256 deadline)` → `()` | `execute(ZZZ_ADDRESS, AMOUNT, POOL_ID, UNIX_DEADLINE)` | Execute guarded reserve buyback | Authorized keeper; live/operating. Original keeper authorization and unpaused state are rechecked after external work.<br>`onlyKeeper live operating nonReentrant`<br>`src/ZZZBuyback.sol:46` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `maxTradeUSD()`<br>`0x4b405bfe` view | `()` → `(uint256)` | `maxTradeUSD()` | Read max trade usd | Anyone; read-only.<br>`src/ZZZBuyback.sol:14` |
| `R` `operatingTradeUSD()`<br>`0x02f70e5d` view | `()` → `(uint256)` | `operatingTradeUSD()` | Read operating trade usd | Anyone; read-only.<br>`src/ZZZBuyback.sol:17` |
| `R` `zzz()`<br>`0xa4dff0a2` view | `()` → `(address)` | `zzz()` | Read zzz | Anyone; read-only.<br>`src/ZZZBuyback.sol:13` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address,uint256)`<br>`constructor` nonpayable | `(address controller, address zzzToken, uint256 maximumTradeUSD)` → `()` | `constructor(CONTROLLER_ADDRESS, ZZZ_TOKEN_ADDRESS, MAXIMUM_TRADE_USD)` | Deploy bound implementation | Deployment only; required creator/controller/parent checks apply before this instance can be bound/sealed.<br>`ZZZModule`<br>`src/ZZZBuyback.sol:21` |
| `M` `receive()`<br>`receive` payable | `()` → `()` | `receive() value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement | Only the fixed FeeController.<br>`src/ZZZBuyback.sol:27` |


## Pools, ranges, execution and prices

### ZZZPoolRegistry

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `configureNative(((address,address,uint24,int24,address),bool,bool,uint16,uint16,uint16,uint16,uint32,uint256,uint256))`<br>`0x7951f9fc` nonpayable | `(((address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, bool depositsEnabled, bool operationsEnabled, uint16 rangeBps, uint16 triggerBps, uint16 maxSpotDeviationBps, uint16 maxSlippageBps, uint32 minRebalanceInterval, uint256 minDepositUSD, uint256 maxPositionUSD) config)` → `(bytes32 poolId)` | `configureNative([["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], "DEPOSITS_ENABLED", "OPERATIONS_ENABLED", "RANGE_BPS", "TRIGGER_BPS", "MAX_SPOT_DEVIATION_BPS", "MAX_SLIPPAGE_BPS", "MIN_REBALANCE_INTERVAL", "MIN_DEPOSIT_USD", "MAX_POSITION_USD"])` | Admit configured ETH/ZZZ pool | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: exact nativeConfiguration admission/terminal-exit guards and full venue validation.<br>`onlyGovernance nativeConfiguration`<br>`src/ZZZPoolRegistry.sol:65` |
| `G` `disablePool(bytes32,bool,bool)`<br>`0x09b89487` nonpayable | `(bytes32 poolId, bool disableDeposits, bool disableOperations)` → `()` | `disablePool(POOL_ID, DISABLE_DEPOSITS, DISABLE_OPERATIONS)` | Stop selected pool operations | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration.<br>`onlyGovernance`<br>`src/ZZZPoolRegistry.sol:82` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `SELECTED_NATIVE_POOL()`<br>`0x7be8866e` view | `()` → `(bytes32)` | `SELECTED_NATIVE_POOL()` | Read selected native pool | Anyone; read-only.<br>`src/ZZZPoolRegistry.sol:25` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `accounting(bytes32)`<br>`0xb95559a1` view | `(bytes32 poolId)` → `(((address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, bool depositsEnabled, bool operationsEnabled, uint16 rangeBps, uint16 triggerBps, uint16 maxSpotDeviationBps, uint16 maxSlippageBps, uint32 minRebalanceInterval, uint256 minDepositUSD, uint256 maxPositionUSD) c)` | `accounting(POOL_ID)` | Read accounting | Anyone; read-only.<br>`src/ZZZPoolRegistry.sol:143` |
| `R` `activationAssets()`<br>`0x5b703199` view | `()` → `(address)` | `activationAssets()` | Read activation assets | Anyone; read-only.<br>`src/ZZZPoolRegistry.sol:23` |
| `R` `activationEntry()`<br>`0x5dbf78a2` view | `()` → `(address)` | `activationEntry()` | Read activation entry | Anyone; read-only.<br>`src/ZZZPoolRegistry.sol:24` |
| `R` `configurationRevision()`<br>`0xf6d22b75` view | `()` → `(uint64)` | `configurationRevision()` | Read configuration revision | Anyone; read-only.<br>`src/ZZZPoolRegistry.sol:38` |
| `R` `contributionPool()`<br>`0x4891c06a` view | `()` → `(bytes32)` | `contributionPool()` | Read current contribution pool | Anyone; read-only.<br>`src/ZZZPoolRegistry.sol:35` |
| `R` `contributionValue(bytes32,uint256,uint256)`<br>`0x0112cc43` view | `(bytes32 poolId, uint256 amount0, uint256 amount1)` → `(uint256)` | `contributionValue(POOL_ID, AMOUNT0, AMOUNT1)` | Read contribution value | Anyone; read-only.<br>`src/ZZZPoolRegistry.sol:151` |
| `R` `exists(bytes32)`<br>`0x38a699a4` view | `(bytes32)` → `(bool)` | `exists(POOL_ID)` | Read exists | Anyone; read-only.<br>`src/ZZZPoolRegistry.sol:32` |
| `R` `get(bytes32)`<br>`0x8eaa6ac0` view | `(bytes32 poolId)` → `(((address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, bool depositsEnabled, bool operationsEnabled, uint16 rangeBps, uint16 triggerBps, uint16 maxSpotDeviationBps, uint16 maxSlippageBps, uint32 minRebalanceInterval, uint256 minDepositUSD, uint256 maxPositionUSD))` | `get(POOL_ID)` | Read get | Anyone; read-only.<br>`src/ZZZPoolRegistry.sol:139` |
| `R` `isNativePool(bytes32)`<br>`0xc60ed0a7` view | `(bytes32 poolId)` → `(bool)` | `isNativePool(POOL_ID)` | Read is native pool | Anyone; read-only.<br>`src/ZZZPoolRegistry.sol:162` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `applyKeeperRange(bytes32,uint16)`<br>`0x79cef4bd` nonpayable | `(bytes32 poolId, uint16 width)` → `()` | `applyKeeperRange(POOL_ID, WIDTH)` | Apply approved range choice | Bound Strategy module only; keepers cannot call Registry directly.<br>`onlyModule`<br>`src/ZZZPoolRegistry.sol:95` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address controller)` → `()` | `constructor(CONTROLLER_ADDRESS)` | Deploy bound implementation | Deployment only; reviewed controller must already have code.<br>`ZZZModule`<br>`src/ZZZPoolRegistry.sol:42` |

### ZZZActivationAssets

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `B` `configureZZZ(address,bytes32,bytes32)`<br>`0x6f571c8a` nonpayable | `(address token, bytes32 expectedCodeHash, bytes32 reviewHash)` → `(bytes32 id)` | `configureZZZ(ZZZ_ADDRESS, EXPECTED_CODE_HASH, REVIEW_HASH)` | Bind fixed ZZZ identity | Only the current bootstrap before sealing; unavailable after sealing. A distinct governance wallet is not the bootstrap. Additional guards: unset fixed ZZZ identity and valid current code/decimals/dual pricing.<br>`onlyGovernance`<br>`src/ZZZActivationAssets.sol:56` |
| `G` `setAsset(address,bool,bytes32,bytes32)`<br>`0xd4b6e4c9` nonpayable | `(address token, bool enabled, bytes32 expectedCodeHash, bytes32 reviewHash)` → `(bytes32 id)` | `setAsset(ZZZ_ADDRESS, true, EXPECTED_CODE_HASH, REVIEW_HASH)` | Enable or disable contribution asset | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration.<br>`onlyGovernance`<br>`src/ZZZActivationAssets.sol:69` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `NATIVE_ASSET_CODE_HASH()`<br>`0xae2793f7` view | `()` → `(bytes32)` | `NATIVE_ASSET_CODE_HASH()` | Read native asset code hash | Anyone; read-only.<br>`src/ZZZActivationAssets.sol:21` |
| `R` `SOURCE_POLICY_VERSION()`<br>`0x9694a103` view | `()` → `(uint256)` | `SOURCE_POLICY_VERSION()` | Read source policy version | Read-only; any caller.<br>`src/ZZZActivationAssets.sol:15` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `activePolicy(address)`<br>`0x237a06fb` view | `(address)` → `(bytes32)` | `activePolicy(TARGET_ADDRESS)` | Read active policy | Anyone; read-only.<br>`src/ZZZActivationAssets.sol:31` |
| `R` `isContributionAsset(address)`<br>`0x1f226a25` view | `(address token)` → `(bool)` | `isContributionAsset(ZZZ_ADDRESS)` | Read is contribution asset | Read-only; any caller.<br>`src/ZZZActivationAssets.sol:50` |
| `R` `policies(bytes32)`<br>`0xddbfd8ef` view | `(bytes32)` → `(address token, bool enabled, bytes32 expectedCodeHash, bytes32 reviewHash, uint8 decimals, bool poolAdmission)` | `policies(ASSET_POLICY_ID)` | Read policies | Anyone; read-only.<br>`src/ZZZActivationAssets.sol:30` |
| `R` `policyAt(uint256)`<br>`0xb9a7f076` view | `(uint256 ordinal)` → `(bytes32)` | `policyAt(1)` | Read policy at | Anyone; read-only.<br>`src/ZZZActivationAssets.sol:46` |
| `R` `policyCount()`<br>`0xde54d429` view | `()` → `(uint256)` | `policyCount()` | Read policy count | Anyone; read-only.<br>`src/ZZZActivationAssets.sol:45` |
| `R` `registry()`<br>`0x7b103999` view | `()` → `(address)` | `registry()` | Read registry | Anyone; read-only.<br>`src/ZZZActivationAssets.sol:14` |
| `R` `validateInput(address)`<br>`0xa7ddba55` view | `(address token)` → `(uint8)` | `validateInput(CONTRIBUTION_ASSET)` | Check contribution asset admission | Anyone; read-only.<br>`src/ZZZActivationAssets.sol:128` |
| `R` `value(address,uint256)`<br>`0x0f8b27d7` view | `(address token, uint256 amount)` → `(uint256)` | `value(ZZZ_ADDRESS, AMOUNT)` | Value reviewed asset amount | Read-only; any caller. Pair admission alone is insufficient. A zero amount returns zero without reading that currency's dependencies.<br>`src/ZZZActivationAssets.sol:142` |
| `R` `zzz()`<br>`0xa4dff0a2` view | `()` → `(address)` | `zzz()` | Read zzz | Read-only; any caller.<br>`src/ZZZActivationAssets.sol:18` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `admitPoolAsset(address)`<br>`0x30866e88` nonpayable | `(address token)` → `(bytes32 id)` | `admitPoolAsset(ZZZ_ADDRESS)` | Register pool asset identity | Only the immutable Registry. Pool admission does not grant a new external input or override a disabled source.<br>`src/ZZZActivationAssets.sol:84` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address)`<br>`constructor` nonpayable | `(address controller, address poolRegistry)` → `()` | `constructor(CONTROLLER_ADDRESS, POOL_REGISTRY_ADDRESS)` | Deploy bound implementation | Only controller.activationAssetsFactory(); that factory's access() must equal controller. The fixed factory derives poolRegistry from its own create() caller.<br>`ZZZModule`<br>`src/ZZZActivationAssets.sol:39` |

### ZZZPortfolioPolicy

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `configureMainAllocation(bytes32,uint16,bytes32)`<br>`0x8df8e814` nonpayable | `(bytes32 pool, uint16 next, bytes32 reviewed)` → `()` | `configureMainAllocation(POOL_ID, 6000, REVIEWED)` | Configure minimum main allocation | Before sealing: current bootstrap only. After sealing: current governance only. Canonical operating state and no preparation are required before/after work; ordinary pause does not block configuration. No timelock; nonReentrant. No terminal principal exit.<br>`onlyGovernance operating principalOperating`<br>`src/ZZZPortfolioPolicy.sol:100` |
| `G` `configureResidualGap(bytes32,uint24,bytes32)`<br>`0xcb6ed01e` nonpayable | `(bytes32 pool, uint24 next, bytes32 reviewed)` → `()` | `configureResidualGap(POOL_ID, 1, REVIEWED)` | Configure residual spacing gap | Before sealing: current bootstrap only. After sealing: current governance only. Canonical operating state and no preparation are required before/after work; ordinary pause does not block configuration. No timelock; nonReentrant. No terminal principal exit.<br>`onlyGovernance operating principalOperating`<br>`src/ZZZPortfolioPolicy.sol:109` |
| `G` `configureResidualSide(bytes32,uint16,bytes32)`<br>`0xc53a05d0` nonpayable | `(bytes32 pool, uint16 next, bytes32 reviewed)` → `()` | `configureResidualSide(POOL_ID, 5000, REVIEW_HASH)` | Configure residual side geometry | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, no terminal LP exit.<br>`onlyGovernance operating principalOperating`<br>`src/ZZZPortfolioPolicy.sol:68` |
| `G` `setMode(bytes32,bool,bytes32)`<br>`0x1ffb48e0` nonpayable | `(bytes32 pool, bool next, bytes32 reviewed)` → `()` | `setMode(POOL_ID, NEXT, REVIEWED)` | Enable or disable residual | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, no terminal LP exit.<br>`onlyGovernance operating principalOperating`<br>`src/ZZZPortfolioPolicy.sol:54` |
| `G` `setTriggerBps(uint16,bytes32)`<br>`0xc3a58571` nonpayable | `(uint16 next, bytes32 reviewed)` → `()` | `setTriggerBps(8500, REVIEW_HASH)` | Configure portfolio adjustment threshold | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, no terminal LP exit.<br>`onlyGovernance operating principalOperating`<br>`src/ZZZPortfolioPolicy.sol:121` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `DEFAULT_RESIDUAL_SIDE_BPS()`<br>`0xac25d419` view | `()` → `(uint16)` | `DEFAULT_RESIDUAL_SIDE_BPS()` | Read default residual side bps | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:25` |
| `R` `HARD_MAXIMUM_RESIDUAL_BPS()`<br>`0xbf317f8e` view | `()` → `(uint16)` | `HARD_MAXIMUM_RESIDUAL_BPS()` | Read hard maximum residual bps | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:24` |
| `R` `HARD_MINIMUM_MAIN_BPS()`<br>`0xc7fccf8a` view | `()` → `(uint16)` | `HARD_MINIMUM_MAIN_BPS()` | Read hard minimum main bps | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:23` |
| `R` `PORTFOLIO_VERSION()`<br>`0xcb5842c1` view | `()` → `(uint256)` | `PORTFOLIO_VERSION()` | Read portfolio version | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:21` |
| `R` `RESIDUAL_REINVEST_VERSION()`<br>`0x168da54f` view | `()` → `(uint256)` | `RESIDUAL_REINVEST_VERSION()` | Read residual reinvest capability | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:22` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `appliedRevision(uint256)`<br>`0xb5973555` view | `(uint256)` → `(uint64)` | `appliedRevision(LP_TOKEN_ID)` | Read applied revision | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:37` |
| `R` `configurationPending(uint256)`<br>`0x8ba98516` view | `(uint256 bucket)` → `(bool)` | `configurationPending(BUCKET_ID)` | Read configuration pending | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:189` |
| `R` `controlFingerprint(bytes32)`<br>`0x49bfedf4` view | `(bytes32 pool)` → `(bytes32)` | `controlFingerprint(POOL_ID)` | Read current control identity | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:195` |
| `R` `controlRevision(bytes32)`<br>`0xfc1d0734` view | `(bytes32)` → `(uint64)` | `controlRevision(POOL_ID)` | Read control revision | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:29` |
| `R` `enabled(bytes32)`<br>`0xba815590` view | `(bytes32)` → `(bool)` | `enabled(POOL_ID)` | Read enabled | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:30` |
| `R` `geometryRevision(bytes32)`<br>`0x097334ef` view | `(bytes32)` → `(uint64)` | `geometryRevision(POOL_ID)` | Read geometry revision | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:31` |
| `R` `maximumResidualBps(bytes32)`<br>`0x1d59f82f` view | `(bytes32 pool)` → `(uint16)` | `maximumResidualBps(POOL_ID)` | Read maximum residual bps | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:93` |
| `R` `minimumMainBps(bytes32)`<br>`0xeafc4355` view | `(bytes32 pool)` → `(uint16 configured)` | `minimumMainBps(POOL_ID)` | Read minimum main bps | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:89` |
| `R` `modeReviewHash(bytes32)`<br>`0x9c16e889` view | `(bytes32)` → `(bytes32)` | `modeReviewHash(POOL_ID)` | Read mode review hash | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:38` |
| `R` `range(((address,address,uint24,int24,address),bool,bool,uint16,uint16,uint16,uint16,uint32,uint256,uint256),uint160,uint8)`<br>`0xcf1a7c8a` pure | `(((address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, bool depositsEnabled, bool operationsEnabled, uint16 rangeBps, uint16 triggerBps, uint16 maxSpotDeviationBps, uint16 maxSlippageBps, uint32 minRebalanceInterval, uint256 minDepositUSD, uint256 maxPositionUSD) c, uint160 referenceX96, uint8 orientation)` → `(int24 lower, int24 upper)` | `range([["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], "DEPOSITS_ENABLED", "OPERATIONS_ENABLED", "RANGE_BPS", "TRIGGER_BPS", "MAX_SPOT_DEVIATION_BPS", "MAX_SLIPPAGE_BPS", "MIN_REBALANCE_INTERVAL", "MIN_DEPOSIT_USD", "MAX_POSITION_USD"], REFERENCE_X96, ORIENTATION)` | Read range | Anyone; pure calculation, Registry admission separate.<br>`src/ZZZPortfolioPolicy.sol:296` |
| `R` `residualGapSpacings(bytes32)`<br>`0xbcc899ae` view | `(bytes32 pool)` → `(uint24 configured)` | `residualGapSpacings(POOL_ID)` | Read residual gap spacings | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:94` |
| `R` `residualRange(bytes32,uint160,int24,int24,bool)`<br>`0x37453e11` view | `(bytes32 pool, uint160 current, int24 mainLower, int24 mainUpper, bool residual0)` → `(int24 lower, int24 upper)` | `residualRange(POOL_ID, CURRENT, MAIN_LOWER, MAIN_UPPER, RESIDUAL0)` | Read residual range | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:246` |
| `R` `residualReviewHash(bytes32)`<br>`0x51883ef7` view | `(bytes32)` → `(bytes32)` | `residualReviewHash(POOL_ID)` | Read residual review hash | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:36` |
| `R` `residualSideBps(bytes32)`<br>`0x431e9f11` view | `(bytes32 pool)` → `(uint16 configured)` | `residualSideBps(POOL_ID)` | Read residual side bps | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:85` |
| `R` `revision()`<br>`0x7cc96380` view | `()` → `(uint64)` | `revision()` | Read revision | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:27` |
| `R` `strategy()`<br>`0xa8c62e76` view | `()` → `(address)` | `strategy()` | Read strategy | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:52` |
| `R` `thresholdBps()`<br>`0xc1144b71` view | `()` → `(uint16)` | `thresholdBps()` | Read threshold bps | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:26` |
| `R` `thresholdSide(uint160,int24,int24,uint160)`<br>`0x6e5fd535` view | `(uint160 center, int24 lower, int24 upper, uint160 price)` → `(uint8)` | `thresholdSide(CENTER, LOWER_TICK, UPPER_TICK, PRICE)` | Read threshold side | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:212` |
| `R` `triggerReviewHash()`<br>`0x463e8d4f` view | `()` → `(bytes32)` | `triggerReviewHash()` | Read trigger review hash | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:39` |
| `R` `triggerRevision()`<br>`0xe09f55ce` view | `()` → `(uint64)` | `triggerRevision()` | Read trigger revision | Anyone; read-only.<br>`src/ZZZPortfolioPolicy.sol:28` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `completeConsolidation()`<br>`0xb2f0210f` nonpayable | `()` → `()` | `completeConsolidation()` | Complete verified single-main policy | Only fixed Migration inside its active sealed/paused reviewed consolidation context; operating and principal lifecycle checked.<br>`operating principalOperating`<br>`src/ZZZPortfolioPolicy.sol:154` |
| `M` `recordApplied(uint256,bytes32)`<br>`0xcaab92e3` nonpayable | `(uint256 main, bytes32 pool)` → `()` | `recordApplied(LP_TOKEN_ID, POOL_ID)` | Record applied portfolio policy | Only sealed current LiquidityManager bound to this Strategy policy; operating lifecycle and no terminal exit.<br>`operating principalOperating`<br>`src/ZZZPortfolioPolicy.sol:135` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address controller)` → `()` | `constructor(CONTROLLER_ADDRESS)` | Deploy bound implementation | Deployment only; parent later resolves through controller module binding, not constructor caller.<br>`ZZZModule`<br>`src/ZZZPortfolioPolicy.sol:49` |

### ZZZProtocolPolicy

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `N` `acceptMintRecipient()`<br>`0xc194cd1d` nonpayable | `()` → `()` | `acceptMintRecipient()` | Accept future mint proceeds | Only exact nonzero pending recipient; operating canonical state,no preparation,nonReentrant. Governance cannot accept on another address behalf.<br>`operating nonReentrant`<br>`src/ZZZProtocolPolicy.sol:128` |
| `G` `proposeMintRecipient(address,bytes32)`<br>`0xe76ecad4` nonpayable | `(address candidate, bytes32 reviewHash)` → `()` | `proposeMintRecipient(CANDIDATE_ADDRESS, REVIEW_HASH)` | Propose future mint recipient | Before sealing: current bootstrap only. After sealing: current governance only. Canonical operating state and no preparation required before/after work; ordinary pause does not block configuration. No timelock; nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/ZZZProtocolPolicy.sol:119` |
| `G` `setEntryPolicy(uint128,uint128,uint16,bytes32)`<br>`0x984a7bb6` nonpayable | `(uint128 activationUSD, uint128 growthUSD, uint16 maxIdleBps, bytes32 reviewHash)` → `()` | `setEntryPolicy(100000000000000000000, 5000000000000000000, 500, REVIEW_HASH)` | Set future contribution minima | Before sealing: current bootstrap only. After sealing: current governance only. Canonical operating state and no preparation required before/after work; ordinary pause does not block configuration. No timelock; nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/ZZZProtocolPolicy.sol:75` |
| `G` `setEvolutionThresholds(uint128,uint128,bytes32)`<br>`0x1701969e` nonpayable | `(uint128 enhancedUSD, uint128 singularityUSD, bytes32 reviewHash)` → `()` | `setEvolutionThresholds(1000000000000000000000, 10000000000000000000000, REVIEW_HASH)` | Set cosmetic evolution thresholds | Before sealing: current bootstrap only. After sealing: current governance only. Canonical operating state and no preparation required before/after work; ordinary pause does not block configuration. No timelock; nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/ZZZProtocolPolicy.sol:145` |
| `G` `setGasPolicy(uint32,uint32,uint32,bytes32)`<br>`0xf3b2df7e` nonpayable | `(uint32 payoutGas, uint32 sourceCallGas, uint32 royaltySyncGas, bytes32 reviewHash)` → `()` | `setGasPolicy(PAYOUT_GAS, SOURCE_CALL_GAS, ROYALTY_SYNC_GAS, REVIEW_HASH)` | Set bounded callback gas | Before sealing: current bootstrap only. After sealing: current governance only. Canonical operating state and no preparation required before/after work; ordinary pause does not block configuration. No timelock; nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/ZZZProtocolPolicy.sol:92` |
| `G` `setMaintenancePolicy(uint16,bytes32)`<br>`0x6e2de80c` nonpayable | `(uint16 maxIdleBps, bytes32 reviewHash)` → `()` | `setMaintenancePolicy(500, REVIEW_HASH)` | Set maintenance idle ceiling | Before sealing: current bootstrap only. After sealing: current governance only. Canonical operating state and no preparation required before/after work; ordinary pause does not block configuration. No timelock; nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/ZZZProtocolPolicy.sol:84` |
| `G` `setMintPrice(uint128,bytes32)`<br>`0x3a0b1c55` nonpayable | `(uint128 price, bytes32 reviewHash)` → `()` | `setMintPrice(50000000000000000, REVIEW_HASH)` | Set future mint price | Before sealing: current bootstrap only. After sealing: current governance only. Canonical operating state and no preparation required before/after work; ordinary pause does not block configuration. No timelock; nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/ZZZProtocolPolicy.sol:112` |
| `G` `setRoyaltyBalanceGas(uint32,bytes32)`<br>`0xf487d824` nonpayable | `(uint32 gasLimit, bytes32 reviewHash)` → `()` | `setRoyaltyBalanceGas(50000, REVIEW_HASH)` | Limit activation balance reads | Current governance/bootstrap through canConfigure; operating canonical state, no preparation; nonreentrant. No holder authority or token approval is granted.<br>`onlyGovernance operating nonReentrant`<br>`src/ZZZProtocolPolicy.sol:104` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `MAX_CALL_GAS()`<br>`0x2ed55b1f` view | `()` → `(uint32)` | `MAX_CALL_GAS()` | Read max call gas | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:21` |
| `R` `MAX_IDLE_BPS()`<br>`0xeffafcb2` view | `()` → `(uint16)` | `MAX_IDLE_BPS()` | Read max idle bps | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:19` |
| `R` `MIN_CALL_GAS()`<br>`0x952c9e32` view | `()` → `(uint32)` | `MIN_CALL_GAS()` | Read min call gas | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:20` |
| `R` `PROTOCOL_POLICY_VERSION()`<br>`0x48f7710c` view | `()` → `(uint256)` | `PROTOCOL_POLICY_VERSION()` | Read protocol policy version | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:18` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `configurationHash()`<br>`0x183ccffa` view | `()` → `(bytes32)` | `configurationHash()` | Read configuration hash | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:28` |
| `R` `configurationRevision()`<br>`0xf6d22b75` view | `()` → `(uint64)` | `configurationRevision()` | Read configuration revision | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:27` |
| `R` `entryFingerprint()`<br>`0xe312c508` view | `()` → `(bytes32)` | `entryFingerprint()` | Read current contribution policy | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:60` |
| `R` `entryPolicy()`<br>`0x5fe8fe8a` view | `()` → `((uint128 minActivationUSD, uint128 minGrowthUSD, uint16 maxIdleBps, uint64 revision))` | `entryPolicy()` | Read entry policy | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:50` |
| `R` `gasFingerprint()`<br>`0x984a4264` view | `()` → `(bytes32)` | `gasFingerprint()` | Read gas fingerprint | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:62` |
| `R` `gasPolicy()`<br>`0x3a5dbdc2` view | `()` → `((uint32 payoutGas, uint32 sourceCallGas, uint32 royaltySyncGas, uint64 revision))` | `gasPolicy()` | Read gas policy | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:52` |
| `R` `maintenanceFingerprint()`<br>`0xae6d967f` view | `()` → `(bytes32)` | `maintenanceFingerprint()` | Read maintenance fingerprint | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:61` |
| `R` `maintenancePolicy()`<br>`0x0bcaa276` view | `()` → `((uint16 maxIdleBps, uint64 revision))` | `maintenancePolicy()` | Read maintenance policy | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:51` |
| `R` `metadataFingerprint()`<br>`0x8810d9f3` view | `()` → `(bytes32)` | `metadataFingerprint()` | Read metadata fingerprint | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:66` |
| `R` `metadataPolicy()`<br>`0x90dbe967` view | `()` → `((uint128 enhancedUSD, uint128 singularityUSD, uint64 revision))` | `metadataPolicy()` | Read metadata policy | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:59` |
| `R` `mintFingerprint()`<br>`0x5e3dd077` view | `()` → `(bytes32)` | `mintFingerprint()` | Check sale policy commitment | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:65` |
| `R` `payoutGas()`<br>`0x254e2ad8` view | `()` → `(uint32)` | `payoutGas()` | Read payout gas | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:55` |
| `R` `royaltyBalanceGas()`<br>`0xe3c5212f` view | `()` → `(uint32)` | `royaltyBalanceGas()` | Read activation balance gas | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:29` |
| `R` `royaltySyncGas()`<br>`0x3c0276fc` view | `()` → `(uint32)` | `royaltySyncGas()` | Read royalty sync gas | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:57` |
| `R` `saleFingerprint()`<br>`0x3d0b2ab2` view | `()` → `(bytes32)` | `saleFingerprint()` | Read sale fingerprint | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:63` |
| `R` `salePolicy()`<br>`0xae6a6034` view | `()` → `((uint128 mintPrice, address recipient, address pendingRecipient, uint64 revision))` | `salePolicy()` | Read sale policy | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:58` |
| `R` `sourceCallGas()`<br>`0x1dd46c26` view | `()` → `(uint32)` | `sourceCallGas()` | Read source call gas | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:56` |
| `R` `validateMintRecipient()`<br>`0xef591f4c` view | `()` → `()` | `validateMintRecipient()` | Read validate mint recipient | Anyone; read-only.<br>`src/ZZZProtocolPolicy.sol:136` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address)`<br>`constructor` nonpayable | `(address controller, address initialMintRecipient)` → `()` | `constructor(CONTROLLER_ADDRESS, INITIAL_MINT_RECIPIENT_ADDRESS)` | Deploy bound implementation | Deployment only; controller must have code. Recipient cannot be zero,controller or this helper.<br>`ZZZModule`<br>`src/ZZZProtocolPolicy.sol:39` |

### ZZZOracle

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `setDualFeed(address,(address,bytes32,bytes32,uint32,uint8),(address,bytes32,bytes32,uint32,uint8),uint16,bytes32)`<br>`0xfc92153a` nonpayable | `(address token, (address source, bytes32 expectedCodeHash, bytes32 independenceId, uint32 maxAge, uint8 feedDecimals) primary, (address source, bytes32 expectedCodeHash, bytes32 independenceId, uint32 maxAge, uint8 feedDecimals) secondary, uint16 maxDeviationBps, bytes32 reviewHash)` → `(bytes32 id)` | `setDualFeed(ZZZ_ADDRESS, ["PRIMARY_FEED_ADDRESS", "PRIMARY_CODE_HASH", "PRIMARY_INDEPENDENCE_ID", "PRIMARY_MAX_AGE", "PRIMARY_FEED_DECIMALS"], ["SECONDARY_FEED_ADDRESS", "SECONDARY_CODE_HASH", "SECONDARY_INDEPENDENCE_ID", "SECONDARY_MAX_AGE", "SECONDARY_FEED_DECIMALS"], 300, REVIEW_HASH)` | Configure independent price sources | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration.<br>`onlyGovernance`<br>`src/ZZZOracle.sol:157` |
| `G` `setExecutionSource(address,bool,bytes32,bytes32)`<br>`0xf10b1fd3` nonpayable | `(address source, bool enabled, bytes32 expectedCodeHash, bytes32 reviewHash)` → `()` | `setExecutionSource(COMPOSITE_READER_ADDRESS, true, READER_RUNTIME_HASH, SOURCE_REVIEW_HASH)` | Configure reviewed execution source | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration.<br>`onlyGovernance`<br>`src/ZZZOracle.sol:301` |
| `G` `setSequencerFeed(address,bytes32,bytes32)`<br>`0xa30ad541` nonpayable | `(address source, bytes32 expectedCodeHash, bytes32 reviewHash)` → `(bytes32 id)` | `setSequencerFeed(SOURCE_ADDRESS, EXPECTED_CODE_HASH, REVIEW_HASH)` | Configure sequencer outage guard | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration.<br>`onlyGovernance`<br>`src/ZZZOracle.sol:119` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `EXECUTION_PRICE_VERSION()`<br>`0x6c52d989` view | `()` → `(uint256)` | `EXECUTION_PRICE_VERSION()` | Read execution pricing version | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZOracle.sol:25` |
| `R` `FINGERPRINT_DOMAIN()`<br>`0x8f7ec17a` view | `()` → `(bytes32)` | `FINGERPRINT_DOMAIN()` | Read fingerprint domain | Anyone; read-only.<br>`src/ZZZOracle.sol:27` |
| `R` `MAX_DEVIATION_BPS()`<br>`0x25c68403` view | `()` → `(uint16)` | `MAX_DEVIATION_BPS()` | Read max deviation bps | Anyone; read-only.<br>`src/ZZZOracle.sol:26` |
| `R` `PRICING_VERSION()`<br>`0x5f9c8132` view | `()` → `(uint256)` | `PRICING_VERSION()` | Read pricing version | Anyone; read-only.<br>`src/ZZZOracle.sol:24` |
| `R` `SEQUENCER_GRACE()`<br>`0xfa4e086c` view | `()` → `(uint256)` | `SEQUENCER_GRACE()` | Read sequencer grace | Anyone; read-only.<br>`src/ZZZOracle.sol:92` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `activePolicy(address)`<br>`0x237a06fb` view | `(address)` → `(bytes32)` | `activePolicy(TARGET_ADDRESS)` | Read active policy | Anyone; read-only.<br>`src/ZZZOracle.sol:51` |
| `R` `activeSequencerPolicy()`<br>`0x0f94fad6` view | `()` → `(bytes32)` | `activeSequencerPolicy()` | Read active sequencer policy | Anyone; read-only.<br>`src/ZZZOracle.sol:88` |
| `R` `contributionPricing()`<br>`0x2cf518cc` view | `()` → `(address)` | `contributionPricing()` | Read contribution pricing | Anyone; read-only.<br>`src/ZZZOracle.sol:23` |
| `R` `executionActive()`<br>`0xcbfced1c` view | `()` → `(bool)` | `executionActive()` | Read transient execution presence | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZOracle.sol:327` |
| `R` `executionBounds(address)`<br>`0xb678a5f2` view | `(address token)` → `(uint256 lower, uint256 upper, bytes32 fingerprint)` | `executionBounds(ETH_OR_FIXED_ZZZ_ADDRESS)` | Read captured execution bounds | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZOracle.sol:584` |
| `R` `executionReferenceX96(address,address)`<br>`0x487a1f10` view | `(address token0, address token1)` → `(uint160)` | `executionReferenceX96(0x0000000000000000000000000000000000000000, ZZZ_ADDRESS)` | Read captured price reference | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZOracle.sol:591` |
| `R` `executionSourcePolicies(address)`<br>`0x954b5597` view | `(address)` → `(bool enabled, bytes32 codeHash, bytes32 reviewHash)` | `executionSourcePolicies(COMPOSITE_READER_ADDRESS)` | Read execution source policy | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZOracle.sol:90` |
| `R` `executionSourceRevision()`<br>`0x6c43adbc` view | `()` → `(uint64)` | `executionSourceRevision()` | Read execution source revision | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZOracle.sol:91` |
| `R` `policy(bytes32)`<br>`0x115f746c` view | `(bytes32 id)` → `((address token, (address source, bytes32 expectedCodeHash, bytes32 independenceId, uint32 maxAge, uint8 feedDecimals) primary, (address source, bytes32 expectedCodeHash, bytes32 independenceId, uint32 maxAge, uint8 feedDecimals) secondary, uint16 maxDeviationBps, uint8 assetDecimals, bytes32 reviewHash))` | `policy(PRICE_POLICY_ID)` | Read policy | Anyone; read-only.<br>`src/ZZZOracle.sol:152` |
| `R` `policyAt(uint256)`<br>`0xb9a7f076` view | `(uint256 ordinal)` → `(bytes32)` | `policyAt(1)` | Read policy at | Anyone; read-only.<br>`src/ZZZOracle.sol:151` |
| `R` `policyCount()`<br>`0xde54d429` view | `()` → `(uint256)` | `policyCount()` | Read policy count | Anyone; read-only.<br>`src/ZZZOracle.sol:150` |
| `R` `price(address)`<br>`0xaea91078` view | `(address token)` → `(uint256 normalizedUSD)` | `price(ZZZ_ADDRESS)` | Read price | Anyone; read-only.<br>`src/ZZZOracle.sol:275` |
| `R` `priceBounds(address)`<br>`0x4cbb3d60` view | `(address token)` → `(uint256 lower, uint256 upper, bytes32 fingerprint)` | `priceBounds(ZZZ_ADDRESS)` | Read independent price bounds | Anyone; read-only.<br>`src/ZZZOracle.sol:262` |
| `R` `quote(address,address,uint256)`<br>`0xb6466384` view | `(address input, address output, uint256 amount)` → `(uint256)` | `quote(INPUT_ADDRESS, OUTPUT_ADDRESS, AMOUNT)` | Quote reviewed asset value | Anyone; read-only.<br>`src/ZZZOracle.sol:286` |
| `R` `referenceX96(address,address)`<br>`0x261ea47b` view | `(address token0, address token1)` → `(uint160)` | `referenceX96(0x0000000000000000000000000000000000000000, ZZZ_ADDRESS)` | Read reference x96 | Anyone; read-only.<br>`src/ZZZOracle.sol:293` |
| `R` `sequencerFeed()`<br>`0x3b521cb6` view | `()` → `(address)` | `sequencerFeed()` | Read sequencer feed | Anyone; read-only.<br>`src/ZZZOracle.sol:86` |
| `R` `sequencerPolicies(bytes32)`<br>`0x854fb634` view | `(bytes32)` → `(address source, bytes32 expectedCodeHash, bytes32 reviewHash, bool bootstrapAdmission)` | `sequencerPolicies(SEQUENCER_POLICY_ID)` | Read sequencer policies | Anyone; read-only.<br>`src/ZZZOracle.sol:87` |
| `R` `sequencerPolicyAt(uint256)`<br>`0x30502b5b` view | `(uint256 ordinal)` → `(bytes32)` | `sequencerPolicyAt(1)` | Read sequencer policy at | Anyone; read-only.<br>`src/ZZZOracle.sol:114` |
| `R` `sequencerPolicyCount()`<br>`0x184bb71e` view | `()` → `(uint256)` | `sequencerPolicyCount()` | Read sequencer policy count | Anyone; read-only.<br>`src/ZZZOracle.sol:113` |
| `R` `tokenDecimals(address)`<br>`0x8ee573ac` view | `(address token)` → `(uint8)` | `tokenDecimals(ZZZ_ADDRESS)` | Read token decimals | Anyone; read-only.<br>`src/ZZZOracle.sol:278` |
| `R` `validateExecution()`<br>`0x7ae3ab18` view | `()` → `()` | `validateExecution()` | Validate captured execution proof | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZOracle.sol:542` |
| `R` `value(address,uint256)`<br>`0x0f8b27d7` view | `(address token, uint256 amount)` → `(uint256)` | `value(ZZZ_ADDRESS, AMOUNT)` | Value reviewed asset amount | Anyone; read-only.<br>`src/ZZZOracle.sol:283` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `afterSwap()`<br>`0x5c0736c6` nonpayable | `()` → `()` | `afterSwap()` | Verify exact swap transition | Only the fixed Manager with an armed pending transition immediately after its actual core.swap return.<br>`src/ZZZOracle.sol:625` |
| `M` `beforeSwap(address,address,bytes32,(uint160,int24,uint24,uint24,uint128))`<br>`0xca9d9f15` nonpayable | `(address core, address stateView, bytes32 poolId, (uint160 sqrtPriceX96, int24 tick, uint24 protocolFee, uint24 lpFee, uint128 liquidity) expectedAfter)` → `()` | `beforeSwap(POOL_MANAGER_ADDRESS, STATE_VIEW_ADDRESS, EXECUTION_POOL_ID, ["POST_SWAP_SQRT_PRICE_X96", "POST_SWAP_TICK", "PROTOCOL_FEE", "LP_FEE", "POST_SWAP_LIQUIDITY"])` | Arm exact swap transition | Only the fixed Manager with its active context/loan; cannot arm a second swap or pending transition.<br>`src/ZZZOracle.sol:608` |
| `M` `beginExecution(address)`<br>`0x4ce11f5d` nonpayable | `(address zzz)` → `()` | `beginExecution(ZZZ_ADDRESS)` | Begin pricing execution context | Only the constructor-fixed ContributionPricing child; no active context may already exist.<br>`src/ZZZOracle.sol:546` |
| `M` `beginManagerExecution(address,bytes32,bool)`<br>`0xe7b78158` nonpayable | `(address zzz, bytes32 destination, bool borrowVault)` → `(bool owned)` | `beginManagerExecution(ZZZ_ADDRESS, LP_DESTINATION_POOL_ID, AUTHENTICATED_VAULT_CALL)` | Begin manager execution context | Only the controller-bound fixed Manager. Existing context requires permitted Pricing ownership, fixed token and no outstanding Manager loan.<br>`src/ZZZOracle.sol:556` |
| `M` `endExecution()`<br>`0x0f8ebca6` nonpayable | `()` → `()` | `endExecution()` | End pricing execution context | Only the constructor-fixed ContributionPricing owner; no Manager loan may remain.<br>`src/ZZZOracle.sol:549` |
| `M` `endManagerExecution(bool)`<br>`0xedb9048c` nonpayable | `(bool owned)` → `()` | `endManagerExecution(RETURNED_OWNED_FLAG)` | End manager execution context | Only the controller-bound fixed Manager with the matching active loan/owner.<br>`src/ZZZOracle.sol:571` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address)`<br>`constructor` nonpayable | `(address controller, address sequencer)` → `()` | `constructor(CONTROLLER_ADDRESS, SEQUENCER_ADDRESS)` | Deploy bound implementation | Deployment only; post-seal compatible sources may be governed, but no single-source mode.<br>`ZZZModule`<br>`src/ZZZOracle.sol:102` |

### ZZZLPBalancer

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `configureExecutionPools(bytes32[],bytes32)`<br>`0xd2666f1b` nonpayable | `(bytes32[] pools, bytes32 reviewHash)` → `()` | `configureExecutionPools(["POOLS"], REVIEWED_ROUTE_ID)` | Configure reviewed execution venues | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, no terminal LP exit.<br>`onlyGovernance operating principalOperating`<br>`src/ZZZLPBalancer.sol:73` |
| `G` `configureSolver(uint8,uint32,bytes32)`<br>`0x2300a7b7` nonpayable | `(uint8 iterations, uint32 gasLimit, bytes32 reviewHash)` → `()` | `configureSolver(ITERATIONS, GAS_LIMIT, REVIEW_HASH)` | Configure bounded sizing solver | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, no terminal LP exit.<br>`onlyGovernance operating principalOperating`<br>`src/ZZZLPBalancer.sol:88` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `EXECUTION_PRICE_VERSION()`<br>`0x6c52d989` view | `()` → `(uint256)` | `EXECUTION_PRICE_VERSION()` | Read execution pricing version | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalancer.sol:20` |
| `R` `EXECUTION_QUALITY_VERSION()`<br>`0xdefb0ea2` view | `()` → `(uint256)` | `EXECUTION_QUALITY_VERSION()` | Read execution quality version | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:21` |
| `R` `LP_ROUTING_VERSION()`<br>`0x7577040b` view | `()` → `(uint256)` | `LP_ROUTING_VERSION()` | Read lp routing version | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:19` |
| `R` `MAX_ADDITIONAL_LOSS_BPS()`<br>`0xb53a675f` view | `()` → `(uint256)` | `MAX_ADDITIONAL_LOSS_BPS()` | Read max additional loss bps | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:22` |
| `R` `MAX_EXECUTION_POOLS()`<br>`0x9f90bdba` view | `()` → `(uint256)` | `MAX_EXECUTION_POOLS()` | Read max execution pools | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:23` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `additionalLossBps()`<br>`0x8eee3b9e` view | `()` → `(uint16)` | `additionalLossBps()` | Read additional loss bps | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:62` |
| `R` `balanceMath()`<br>`0x0e001842` view | `()` → `(address)` | `balanceMath()` | Read balance math | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:24` |
| `R` `deploymentAmounts(uint160,int24,int24,uint256,uint256)`<br>`0xa9b306f3` view | `(uint160 current, int24 lower, int24 upper, uint256 amount0, uint256 amount1)` → `(uint128 liquidity, uint256 nativeDebt)` | `deploymentAmounts(CURRENT, LOWER_TICK, UPPER_TICK, AMOUNT0, AMOUNT1)` | Read deployment amounts | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:54` |
| `R` `executionPoolAt(uint256)`<br>`0x0bf3026a` view | `(uint256 index)` → `(bytes32)` | `executionPoolAt(0)` | Read execution pool at | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:51` |
| `R` `executionPoolCount()`<br>`0x6df37fd9` view | `()` → `(uint256)` | `executionPoolCount()` | Read execution pool count | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:50` |
| `R` `executionRevision()`<br>`0x69acff0e` view | `()` → `(uint64)` | `executionRevision()` | Read execution revision | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:28` |
| `R` `liquidityManager()`<br>`0x33827438` view | `()` → `(address)` | `liquidityManager()` | Read liquidity manager | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:49` |
| `R` `policyFingerprint(bytes32,bytes32)`<br>`0x0603cc23` view | `(bytes32 target, bytes32 venue)` → `(bytes32)` | `policyFingerprint(POOL_ID, POOL_ID)` | Read policy fingerprint | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:67` |
| `R` `poolManager()`<br>`0xdc4c90d3` view | `()` → `(address)` | `poolManager()` | Read pool manager | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:25` |
| `R` `principalAmounts(uint256)`<br>`0x6aa94048` view | `(uint256 id)` → `(uint256 amount0, uint256 amount1)` | `principalAmounts(LP_TOKEN_ID)` | Read principal amounts | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:58` |
| `R` `quoteGasLimit()`<br>`0x14d4cddb` view | `()` → `(uint32)` | `quoteGasLimit()` | Read quote gas limit | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:30` |
| `R` `searchIterations()`<br>`0x4299a069` view | `()` → `(uint8)` | `searchIterations()` | Read search iterations | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:29` |
| `R` `stateView()`<br>`0x4c4a3c25` view | `()` → `(address)` | `stateView()` | Read state view | Anyone; read-only.<br>`src/ZZZLPBalancer.sol:26` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `plan(bytes32,int24,int24,uint256,uint256)`<br>`0x4672792a` nonpayable | `(bytes32 target, int24 lower, int24 upper, uint256 amount0, uint256 amount1)` → `((bytes32 poolId, bool zeroForOne, uint256 amountIn, uint256 amountOut, uint256 minimumOut, uint160 sqrtAfter, uint160 targetSqrtAfter, uint64 revision, bytes32 fingerprint, (uint160 sqrtPriceX96, int24 tick, uint24 protocolFee, uint24 lpFee, uint128 liquidity) afterState))` | `plan(TARGET, LOWER_TICK, UPPER_TICK, AMOUNT0, AMOUNT1)` | Plan bounded balancing operation | Only sealed controller-bound Manager; nonpayable integration boundary.<br>`src/ZZZLPBalancer.sol:134` |
| `M` `planReplacement(bytes32,int24,int24,uint256,uint256,uint16,uint256[4])`<br>`0x06521ed6` nonpayable | `(bytes32 target, int24 lower, int24 upper, uint256 amount0, uint256 amount1, uint16 mainFloor, uint256[4] marks)` → `((bytes32 poolId, bool zeroForOne, uint256 amountIn, uint256 amountOut, uint256 minimumOut, uint160 sqrtAfter, uint160 targetSqrtAfter, uint64 revision, bytes32 fingerprint, (uint160 sqrtPriceX96, int24 tick, uint24 protocolFee, uint24 lpFee, uint128 liquidity) afterState))` | `planReplacement(POOL_ID, LOWER_TICK, UPPER_TICK, AMOUNT0, AMOUNT1, MAIN_FLOOR, ["MARKS", "MARKS", "MARKS", "MARKS"])` | Plan replacement LP inventory | Sealed controller-bound Manager only; nonpayable integration surface.<br>`src/ZZZLPBalancer.sol:138` |
| `M` `quoteCandidate((address,address,uint24,int24,address),bool,uint256)`<br>`0x391296f4` nonpayable | `((address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, bool direction, uint256 amount)` → `(uint256 output, (uint160 sqrtPriceX96, int24 tick, uint24 protocolFee, uint24 lpFee, uint128 liquidity) state)` | `quoteCandidate(["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], DIRECTION, AMOUNT)` | Quote candidate execution venue | Only helper self-call from bounded search; other callers revert.<br>`src/ZZZLPBalancer.sol:275` |
| `M` `quoteSwap(bytes32,bool,uint256)`<br>`0x3a111353` nonpayable | `(bytes32 poolId, bool direction, uint256 amount)` → `(uint256 output, (uint160 sqrtPriceX96, int24 tick, uint24 protocolFee, uint24 lpFee, uint128 liquidity) state)` | `quoteSwap(EXECUTION_POOL_ID, DIRECTION, INPUT_RAW)` | Quote exact manager swap | Only the sealed controller-bound fixed Manager; not operator, keeper or arbitrary user.<br>`src/ZZZLPBalancer.sol:297` |
| `M` `routePlan((bytes32,uint160,uint160,uint160,uint256,uint256,(uint256,uint256,uint256,uint256,uint256,uint160,uint16),uint16,uint256[4]),bytes32,bool,bool)`<br>`0x4d007fe0` nonpayable | `((bytes32 target, uint160 spot, uint160 lower, uint160 upper, uint256 amount0, uint256 amount1, (uint256 lower0, uint256 upper0, uint256 lower1, uint256 upper1, uint256 scale1, uint160 referenceX96, uint16 extraLoss) prices, uint16 mainFloor, uint256[4] marks) x, bytes32 id, bool direction, bool requireActive)` → `((bytes32 poolId, bool zeroForOne, uint256 amountIn, uint256 amountOut, uint256 minimumOut, uint160 sqrtAfter, uint160 targetSqrtAfter, uint64 revision, bytes32 fingerprint, (uint160 sqrtPriceX96, int24 tick, uint24 protocolFee, uint24 lpFee, uint128 liquidity) afterState) best, uint256 bestValue)` | `routePlan(["TARGET", "SPOT", "LOWER", "UPPER", "AMOUNT0", "AMOUNT1", ["LOWER0", "UPPER0", "LOWER1", "UPPER1", "SCALE1", "REFERENCE_X96", "EXTRA_LOSS"], "MAIN_FLOOR", ["MARKS", "MARKS", "MARKS", "MARKS"]], POOL_ID, DIRECTION, REQUIRE_ACTIVE)` | Choose reviewed balancing route | Balancer self-call only; external callers revert.<br>`src/ZZZLPBalancer.sol:187` |
| `C` `unlockCallback(bytes)`<br>`0x91dd7346` nonpayable | `(bytes data)` → `(bytes)` | `unlockCallback(0x)` | Settle authenticated core callback | Only immutable PoolManager with the exact active pending payload. Not callable by operator/user.<br>`src/ZZZLPBalancer.sol:301` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address,address)`<br>`constructor` nonpayable | `(address controller, address core, address state)` → `()` | `constructor(CONTROLLER_ADDRESS, CORE_ADDRESS, STATE_ADDRESS)` | Deploy bound implementation | Deployment only; Manager parent is controller-derived, not constructor caller.<br>`ZZZModule`<br>`src/ZZZLPBalancer.sol:42` |

### ZZZMigrationBudget

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `setCompoundInterval(bytes32,uint32)`<br>`0x8a7f4487` nonpayable | `(bytes32 poolId, uint32 interval)` → `()` | `setCompoundInterval(POOL_ID, 3600)` | Set standalone compounding interval | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: nonReentrant, no preparation/canonical lock or active captured snapshot.<br>`nonReentrant`<br>`src/ZZZMigrationBudget.sol:143` |
| `G` `setLossLimits(uint16,uint16)`<br>`0x5162a832` nonpayable | `(uint16 contribution, uint16 maintenance)` → `()` | `setLossLimits(300, 300)` | Set contribution/maintenance loss limits | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: nonReentrant, no preparation/canonical lock or active captured snapshot.<br>`nonReentrant`<br>`src/ZZZMigrationBudget.sol:131` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `DEFAULT_COMPOUND_INTERVAL()`<br>`0xba5e2b44` view | `()` → `(uint32)` | `DEFAULT_COMPOUND_INTERVAL()` | Read default compound interval | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:48` |
| `R` `EMERGENCY_REBALANCE_VERSION()`<br>`0xf2fb9fa7` view | `()` → `(uint256)` | `EMERGENCY_REBALANCE_VERSION()` | Read emergency rebalance version | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:51` |
| `R` `IDLE_COMPOUNDING_VERSION()`<br>`0x1dcc9568` view | `()` → `(uint256)` | `IDLE_COMPOUNDING_VERSION()` | Read idle compounding version | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:46` |
| `R` `MAX_LOSS_BPS()`<br>`0xc187241c` view | `()` → `(uint16)` | `MAX_LOSS_BPS()` | Read max loss bps | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:45` |
| `R` `REBALANCE_CONFIRMATION_VERSION()`<br>`0xe74be314` view | `()` → `(uint256)` | `REBALANCE_CONFIRMATION_VERSION()` | Read rebalance confirmation version | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:47` |
| `R` `RESIDUAL_REINVEST_VERSION()`<br>`0x168da54f` view | `()` → `(uint256)` | `RESIDUAL_REINVEST_VERSION()` | Read residual reinvest capability | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:52` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:44` |
| `R` `assertDeployed(uint256)`<br>`0x98d32391` view | `(uint256 id)` → `()` | `assertDeployed(BUCKET_ID)` | Read assert deployed | Anyone; read-only assertion.<br>`src/ZZZMigrationBudget.sol:316` |
| `R` `assertIdle(uint256)`<br>`0x6f8ca68b` view | `(uint256 id)` → `()` | `assertIdle(BUCKET_ID)` | Read assert idle | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:184` |
| `R` `assertIdleLoss(uint256,uint256)`<br>`0xa27a92db` view | `(uint256 id, uint256 beforeValue)` → `()` | `assertIdleLoss(BUCKET_ID, BEFORE_VALUE)` | Read assert idle loss | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:421` |
| `R` `assertPut(uint256,uint256,uint256,uint256,uint256,uint256,uint256)`<br>`0xebdc1f41` view | `(uint256 id, uint256 a0, uint256 a1, uint256 spent0, uint256 spent1, uint256 before0, uint256 before1)` → `()` | `assertPut(BUCKET_ID, A0, A1, SPENT0, SPENT1, BEFORE0, BEFORE1)` | Read assert put | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:322` |
| `R` `balanceContext(uint256)`<br>`0x96f2847d` view | `(uint256 id)` → `(bytes32)` | `balanceContext(BUCKET_ID)` | Read balance context | Only fixed Vault; read-only.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:359` |
| `R` `compositionEpoch(uint256)`<br>`0xc9d79d35` view | `(uint256)` → `(uint64)` | `compositionEpoch(BUCKET_ID)` | Read composition epoch | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:79` |
| `R` `compoundInterval(bytes32)`<br>`0xafcd7bf8` view | `(bytes32 poolId)` → `(uint32)` | `compoundInterval(POOL_ID)` | Read compound interval | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:154` |
| `R` `compoundReady(uint256)`<br>`0x589f63d4` view | `(uint256 id)` → `(bool)` | `compoundReady(BUCKET_ID)` | Read compound ready | Anyone; read-only. Only fixed Vault can execute the guarded checkpoint.<br>`src/ZZZMigrationBudget.sol:202` |
| `R` `contributionLossBps()`<br>`0xa7b5810c` view | `()` → `(uint16)` | `contributionLossBps()` | Read contribution loss bps | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:49` |
| `R` `emergencyActive()`<br>`0xeddaa3ab` view | `()` → `(bool)` | `emergencyActive()` | Read emergency active | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:53` |
| `R` `emergencyBucket()`<br>`0x6ac0d064` view | `()` → `(uint256)` | `emergencyBucket()` | Read emergency bucket | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:54` |
| `R` `emergencyChecks()`<br>`0x65bb2b11` view | `()` → `(uint8)` | `emergencyChecks()` | Read emergency checks | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:55` |
| `R` `emergencyFingerprint()`<br>`0x4a0f2c44` view | `()` → `(bytes32 result)` | `emergencyFingerprint()` | Read emergency fingerprint | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:119` |
| `R` `historicalCompoundValue(uint256)`<br>`0xe0743a3f` view | `(uint256 id)` → `(uint256)` | `historicalCompoundValue(BUCKET_ID)` | Read zero compatibility sentinel | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:444` |
| `R` `idleValue(uint256)`<br>`0x5152ce47` view | `(uint256 id)` → `(uint256)` | `idleValue(BUCKET_ID)` | Read idle value | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:417` |
| `R` `lastCompound(uint256)`<br>`0x909ec152` view | `(uint256)` → `(uint64)` | `lastCompound(BUCKET_ID)` | Read last compound | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:78` |
| `R` `maintenanceBucket()`<br>`0x1659aa69` view | `()` → `(uint256)` | `maintenanceBucket()` | Read maintenance bucket | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:230` |
| `R` `maintenanceLossBps()`<br>`0x3e477818` view | `()` → `(uint16)` | `maintenanceLossBps()` | Read maintenance loss bps | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:50` |
| `R` `maintenancePrices()`<br>`0x57b22ca3` view | `()` → `(uint256 price0, uint256 price1, uint256 scale0, uint256 scale1)` | `maintenancePrices()` | Read maintenance prices | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:235` |
| `R` `mintTarget(uint256)`<br>`0xcb17aeb5` view | `(uint256 id)` → `(int24, int24, uint160)` | `mintTarget(BUCKET_ID)` | Read mint target | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:348` |
| `R` `nav(uint256)`<br>`0x1caa4ef8` view | `(uint256 id)` → `(uint256 deployed, uint256 idle)` | `nav(BUCKET_ID)` | Read nav | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:310` |
| `R` `poolTokens(bytes32)`<br>`0xfbadbc39` view | `(bytes32 poolId)` → `(address token0, address token1)` | `poolTokens(POOL_ID)` | Read pool tokens | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:363` |
| `R` `validateCanonicalWriter(address)`<br>`0xbc24e382` view | `(address caller)` → `()` | `validateCanonicalWriter(CALLER_ADDRESS)` | Read validate canonical writer | Only fixed Vault; supplied caller is checked, not trusted.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:194` |
| `R` `validateEmergency(uint256)`<br>`0x65b94d93` view | `(uint256 bucket)` → `()` | `validateEmergency(BUCKET_ID)` | Read validate emergency | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:114` |
| `R` `validateHolderExit(uint256,address)`<br>`0x6a1d238c` view | `(uint256 id, address migrationCaller)` → `(address token0, address token1)` | `validateHolderExit(BUCKET_ID, MIGRATION_CALLER_ADDRESS)` | Read validate holder exit | Only fixed Vault; read-only.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:392` |
| `R` `validateLPReceiver(address)`<br>`0xa571fdaa` view | `(address sender)` → `()` | `validateLPReceiver(SENDER_ADDRESS)` | Read validate lpreceiver | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:344` |
| `R` `validateMove(uint256,bytes32,uint128)`<br>`0x93357638` view | `(uint256 id, bytes32 nextPool, uint128 minimumLiquidity)` → `()` | `validateMove(BUCKET_ID, POOL_ID, MINIMUM_LIQUIDITY)` | Read validate move | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:379` |
| `R` `validateNativeSender(address)`<br>`0x5c0a69b3` view | `(address sender)` → `(bool liquidityCredit)` | `validateNativeSender(SENDER_ADDRESS)` | Read validate native sender | Only canonical controller-bound Vault; read-only.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:334` |
| `R` `validateOwner(uint256,address,bool,bool)`<br>`0xc684283b` view | `(uint256 id, address caller, bool minted, bool activation)` → `(address entry)` | `validateOwner(NFT_ID, CALLER_ADDRESS, MINTED, ACTIVATION)` | Read validate owner | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:173` |
| `R` `validateRebalance(uint256,uint128)`<br>`0xd5bd0699` view | `(uint256 id, uint128 minimumLiquidity)` → `()` | `validateRebalance(BUCKET_ID, MINIMUM_LIQUIDITY)` | Read validate rebalance | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:401` |
| `R` `validateReservation(bytes32,uint256)`<br>`0x9f696d7c` view | `(bytes32 poolId, uint256 bucket)` → `()` | `validateReservation(POOL_ID, BUCKET_ID)` | Read validate reservation | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:367` |
| `R` `validateResidualClose(uint256)`<br>`0x883d40ed` view | `(uint256 id)` → `()` | `validateResidualClose(BUCKET_ID)` | Read validate residual close | Only the fixed Vault; read-only.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:398` |
| `R` `validateUnwind(uint256)`<br>`0x5b234a4d` view | `(uint256 id)` → `()` | `validateUnwind(BUCKET_ID)` | Read validate unwind | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:385` |
| `R` `valueBucket(uint256,uint256,uint256)`<br>`0xa426e13d` view | `(uint256 bucket, uint256 amount0, uint256 amount1)` → `(uint256)` | `valueBucket(BUCKET_ID, AMOUNT0, AMOUNT1)` | Read value bucket | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:307` |
| `R` `vault()`<br>`0xfbfa77cf` view | `()` → `(address)` | `vault()` | Read vault | Anyone; read-only.<br>`src/ZZZMigrationBudget.sol:98` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `beginEmergency(uint256,uint8)`<br>`0xfa8db6fa` nonpayable | `(uint256 bucket, uint8 checks)` → `()` | `beginEmergency(BUCKET_ID, 31)` | Begin reviewed emergency context | Fixed Migration module only; sealed/paused/operating, no existing context/snapshot and no preparation/terminal exit.<br>`nonReentrant`<br>`src/ZZZMigrationBudget.sol:100` |
| `M` `checkpoint(uint256,uint8)`<br>`0x2223d7d8` nonpayable | `(uint256 id, uint8 phase)` → `()` | `checkpoint(BUCKET_ID, PHASE)` | Capture maintenance valuation | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:207` |
| `M` `contributionNav(uint256)`<br>`0x3293cf67` nonpayable | `(uint256 id)` → `(uint256 deployed, uint256 idle)` | `contributionNav(BUCKET_ID)` | Measure incumbent attributed NAV | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:313` |
| `M` `contributionResult(uint256,uint256,uint256,uint256,uint256,uint256,uint256,uint32)`<br>`0x4f77e491` nonpayable | `(uint256 bucket, uint256 inputUSD, uint256 supply, uint256 incumbentNAV, uint256 incumbentDeployed, uint256 deployed, uint256 idle, uint32 limits)` → `(uint256 issued, uint256 netUSD)` | `contributionResult(BUCKET_ID, INPUT_USD, SUPPLY, INCUMBENT_NAV, INCUMBENT_DEPLOYED, DEPLOYED, IDLE, LIMITS)` | Verify contribution deployment result | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:437` |
| `M` `endEmergency()`<br>`0x3f1b3f8f` nonpayable | `()` → `()` | `endEmergency()` | Close emergency operation context | Fixed Migration module only, validated active context and no unfinished value snapshot.<br>`nonReentrant`<br>`src/ZZZMigrationBudget.sol:108` |
| `M` `importComposition(uint256,uint64)`<br>`0x1da07b8e` nonpayable | `(uint256 id, uint64 epoch)` → `()` | `importComposition(BUCKET_ID, EPOCH)` | Import physical portfolio accounting | Only fixed VaultCanonical in importer state with unused epoch slot.<br>`src/ZZZMigrationBudget.sol:176` |
| `M` `recordComposition(uint256)`<br>`0xcac68331` nonpayable | `(uint256 id)` → `()` | `recordComposition(BUCKET_ID)` | Record physical portfolio accounting | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:170` |
| `M` `validateContribution(uint256,uint256,uint256,uint256,uint128,bool)`<br>`0x96c82d15` nonpayable | `(uint256 id, uint256 bucket, uint256 inputUSD, uint256 inputTotal, uint128 minimumLiquidity, bool activation)` → `(address token0, address token1, uint32 limits)` | `validateContribution(NFT_ID, BUCKET_ID, INPUT_USD, INPUT_TOTAL, MINIMUM_LIQUIDITY, ACTIVATION)` | Verify isolated contribution floors | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZMigrationBudget.sol:426` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address controller)` → `()` | `constructor(CONTROLLER_ADDRESS)` | Deploy bound implementation | Deployment only; canonical Vault parent resolves from controller module binding, not constructor caller.<br>`src/ZZZMigrationBudget.sol:93` |


## LP rewards, royalties and claims

### ZZZFeeController

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `FEE_INTAKE_VERSION()`<br>`0x5b9715f3` view | `()` → `(uint256)` | `FEE_INTAKE_VERSION()` | Read fee intake version | Anyone; read-only.<br>`src/ZZZFeeController.sol:20` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `accounted(address)`<br>`0xee1a56ce` view | `(address)` → `(uint256)` | `accounted(TARGET_ADDRESS)` | Read accounted | Anyone; read-only.<br>`src/ZZZFeeController.sol:25` |
| `R` `buybackBalance(address)`<br>`0x2865a24a` view | `(address)` → `(uint256)` | `buybackBalance(TARGET_ADDRESS)` | Read buyback balance | Anyone; read-only.<br>`src/ZZZFeeController.sol:24` |
| `R` `canonicalBucketRecord(uint256,address)`<br>`0x4139fe3a` view | `(uint256 id, address asset)` → `(bytes)` | `canonicalBucketRecord(BUCKET_ID, ASSET_ADDRESS)` | Read canonical bucket record | Anyone; read-only.<br>`src/ZZZFeeController.sol:131` |
| `R` `canonicalModule()`<br>`0x05819b68` view | `()` → `(address)` | `canonicalModule()` | Read canonical module | Anyone; read-only.<br>`src/ZZZFeeController.sol:123` |
| `R` `canonicalState()`<br>`0x1e264620` view | `()` → `(uint8)` | `canonicalState()` | Read canonical state | Anyone; read-only.<br>`src/ZZZFeeController.sol:53` |
| `R` `compoundBalance(uint256,address)`<br>`0x112b3443` view | `(uint256, address)` → `(uint256)` | `compoundBalance(BUCKET_ID, TARGET_ADDRESS)` | Read compound balance | Anyone; read-only.<br>`src/ZZZFeeController.sol:23` |
| `R` `dust(uint256,address)`<br>`0xb3126603` view | `(uint256, address)` → `(uint256)` | `dust(BUCKET_ID, TARGET_ADDRESS)` | Read dust | Anyone; read-only.<br>`src/ZZZFeeController.sol:22` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `allocate(uint256,address,uint256)`<br>`0x851d2900` payable | `(uint256 id, address token, uint256 amount)` → `()` | `allocate(BUCKET_ID, ZZZ_ADDRESS, AMOUNT) value=SETTLEMENT_WEI wei` | Split actual harvested fees | Only the fixed Vault in active canonical accounting.<br>`onlyModule nonReentrant canonicalAccounting`<br>`src/ZZZFeeController.sol:68` |
| `M` `canonicalBarrier()`<br>`0x0ccac6af` nonpayable | `()` → `()` | `canonicalBarrier()` | Set canonical accounting barrier | Only the fixed FeesCanonical companion, within its lifecycle guards.<br>`onlyCanonical nonReentrant`<br>`src/ZZZFeeController.sol:127` |
| `M` `canonicalFlush(uint256,address)`<br>`0x42050b6f` nonpayable | `(uint256 id, address asset)` → `()` | `canonicalFlush(BUCKET_ID, ASSET_ADDRESS)` | Flush captured accounting dust | Only fixed FeesCanonical.<br>`onlyCanonical`<br>`src/ZZZFeeController.sol:130` |
| `M` `canonicalSend(address,address,uint256)`<br>`0x95fd1110` nonpayable | `(address asset, address destination, uint256 amount)` → `()` | `canonicalSend(ASSET_ADDRESS, DESTINATION_ADDRESS, AMOUNT)` | Send authenticated canonical backing | Only the immutable FeesCanonical companion; its coordinator/lifecycle and exact-backing guards apply.<br>`onlyCanonical nonReentrant`<br>`src/ZZZFeeController.sol:147` |
| `M` `canonicalWrite(uint8,bytes)`<br>`0x9dfad6d8` nonpayable | `(uint8 kind, bytes record)` → `()` | `canonicalWrite(KIND, RECORD)` | Write authenticated imported accounting | Only fixed FeesCanonical.<br>`onlyCanonical`<br>`src/ZZZFeeController.sol:134` |
| `M` `flushDust(uint256,address)`<br>`0xe0864843` nonpayable | `(uint256 id, address token)` → `()` | `flushDust(BUCKET_ID, ZZZ_ADDRESS)` | Settle incumbent fee dust | Only sealed Vault or Membership.<br>`nonReentrant canonicalAccounting`<br>`src/ZZZFeeController.sol:91` |
| `M` `releaseBuyback(address,uint256)`<br>`0xd004d5b9` nonpayable | `(address token, uint256 amount)` → `()` | `releaseBuyback(ZZZ_ADDRESS, AMOUNT)` | Release designated buyback reserve | Only fixed Buyback.<br>`onlyModule nonReentrant canonicalAccounting`<br>`src/ZZZFeeController.sol:116` |
| `M` `releaseCompound(uint256,address)`<br>`0xb0bcc6c9` nonpayable | `(uint256 id, address token)` → `(uint256 amount)` | `releaseCompound(BUCKET_ID, ZZZ_ADDRESS)` | Release designated compound reserve | Only fixed authorized Vault.<br>`nonReentrant canonicalAccounting`<br>`src/ZZZFeeController.sol:107` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address controller)` → `()` | `constructor(CONTROLLER_ADDRESS)` | Deploy bound implementation | Deployment only; required creator/controller/parent checks apply before this instance can be bound/sealed.<br>`ZZZModule`<br>`src/ZZZFeeController.sol:32` |
| `M` `receive()`<br>`receive` payable | `()` → `()` | `receive() value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement | Permissionless raw ETH receipt.<br>`src/ZZZFeeController.sol:34` |

### ZZZMembership

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `canonicalAssetCount()`<br>`0x2c814968` view | `()` → `(uint256)` | `canonicalAssetCount()` | Read canonical asset count | Anyone; read-only.<br>`src/ZZZMembership.sol:96` |
| `R` `canonicalCount()`<br>`0xb01a5f0c` view | `()` → `(uint256)` | `canonicalCount()` | Read canonical count | Anyone; read-only.<br>`src/ZZZMembership.sol:73` |
| `R` `canonicalExport(uint256)`<br>`0xf41c9cb8` view | `(uint256 row)` → `(bytes)` | `canonicalExport(0)` | Read canonical export | Anyone; read-only.<br>`src/ZZZMembership.sol:74` |
| `R` `canonicalValidate()`<br>`0x22c06b41` view | `()` → `()` | `canonicalValidate()` | Validate imported classified backing | Anyone; read-only assertion.<br>`src/ZZZMembership.sol:93` |
| `R` `eligible(uint256)`<br>`0x776898c8` view | `(uint256)` → `(bool)` | `eligible(NFT_ID)` | Read eligible | Anyone; read-only.<br>`src/ZZZMembership.sol:15` |
| `R` `totalEligible()`<br>`0x3138ffe7` view | `()` → `(uint256)` | `totalEligible()` | Read total eligible | Anyone; read-only.<br>`src/ZZZMembership.sol:16` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `activate(uint256)`<br>`0xb260c42a` nonpayable | `(uint256 id)` → `()` | `activate(NFT_ID)` | Register equal collective membership | Only fixed Vault in active economic state.<br>`onlyModule economic`<br>`src/ZZZMembership.sol:56` |
| `M` `canonicalActivate()`<br>`0xc16d9d6a` nonpayable | `()` → `()` | `canonicalActivate()` | Activate imported ledger state | Only fixed CanonicalHandoff.<br>`canonicalOnly`<br>`src/ZZZMembership.sol:97` |
| `M` `canonicalCapture()`<br>`0x05a42a44` nonpayable | `()` → `()` | `canonicalCapture()` | Capture classified ledger backing | Only fixed CanonicalHandoff.<br>`canonicalOnly`<br>`src/ZZZMembership.sol:67` |
| `M` `canonicalImport(uint256,bytes)`<br>`0x546c94fc` nonpayable | `(uint256 row, bytes record)` → `()` | `canonicalImport(0, RECORD)` | Import authenticated accounting row | Only fixed CanonicalHandoff.<br>`canonicalOnly`<br>`src/ZZZMembership.sol:80` |
| `M` `canonicalSettle()`<br>`0xb3660c24` nonpayable | `()` → `()` | `canonicalSettle()` | Settle captured reward indexes | Only fixed CanonicalHandoff.<br>`canonicalOnly`<br>`src/ZZZMembership.sol:72` |
| `M` `settleDust()`<br>`0x07b79f3d` nonpayable | `()` → `()` | `settleDust()` | Settle pre-membership fee dust | Only the bound Vault while economic lifecycle permits; before issuing new membership or shares.<br>`onlyModule economic`<br>`src/ZZZMembership.sol:36` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address controller)` → `()` | `constructor(CONTROLLER_ADDRESS)` | Deploy bound implementation | Deployment only; required creator/controller/parent checks apply before this instance can be bound/sealed.<br>`ZZZModule`<br>`src/ZZZMembership.sol:19` |

### ZZZRewards

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `B` `addAsset(address)`<br>`0x298410e5` nonpayable | `(address token)` → `()` | `addAsset(ZZZ_TOKEN_ADDRESS)` | Bind fixed ZZZ book | Bootstrap configuration only, before sealing and while operating state0.<br>`onlyGovernance economic`<br>`src/ZZZRewards.sol:50` |
| `B` `bindConverter(address)`<br>`0x05a612ec` nonpayable | `(address candidate)` → `()` | `bindConverter(CANDIDATE_ADDRESS)` | Bind conversion implementation once | Only the current bootstrap before sealing; unavailable after sealing. A distinct governance wallet is not the bootstrap. Additional guards: economic canonical state0, nonReentrant, one-time unused converter slot and exact ledger/controller bindings.<br>`onlyGovernance nonReentrant economic`<br>`src/ZZZRewards.sol:41` |

**Keeper**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `K` `convertBatch(address,uint256[],bytes32,uint256,uint256)`<br>`0x5fc5ee89` nonpayable | `(address token, uint256[] ids, bytes32 routeId, uint256 minimumETH, uint256 deadline)` → `(uint256 output)` | `convertBatch(ZZZ_ADDRESS, ["IDS"], REVIEWED_ROUTE_ID, MINIMUM_ETH_WEI, UNIX_DEADLINE)` | Convert earned balances proportionally | Authorized keeper, sealed/live/unpaused operating state0, outside preparation.<br>`onlyKeeper live operating nonReentrant economic`<br>`src/ZZZRewards.sol:180` |

**User and public calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `H` `claim(uint256,address)`<br>`0xddd5e1b2` nonpayable | `(uint256 id, address token)` → `(uint256)` | `claim(NFT_ID, 0x0000000000000000000000000000000000000000)` | Claim current owner's rewards | Current NFT owner only; active canonical economic state.<br>`nonReentrant economic`<br>`src/ZZZRewards.sol:159` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `LP_ALLOCATION_VERSION()`<br>`0x1fe142c9` view | `()` → `(uint256)` | `LP_ALLOCATION_VERSION()` | Read LP allocation version | Anyone; read-only.<br>`src/base/ZZZExactLPRewardsCanonical.sol:40` |
| `R` `MAX_ASSETS()`<br>`0x76b1d08f` view | `()` → `(uint256)` | `MAX_ASSETS()` | Read max assets | Anyone; read-only.<br>`src/base/ZZZExactLPRewardsCanonical.sol:38` |
| `R` `MAX_CONVERSION_NFTS()`<br>`0xa9b1c813` view | `()` → `(uint256)` | `MAX_CONVERSION_NFTS()` | Read max conversion nfts | Anyone; read-only.<br>`src/base/ZZZExactLPRewardsCanonical.sol:39` |
| `R` `MAX_ERC20_ASSETS()`<br>`0x175dba89` view | `()` → `(uint256)` | `MAX_ERC20_ASSETS()` | Read max erc20 assets | Anyone; read-only.<br>`src/base/ZZZExactLPRewardsCanonical.sol:37` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `allocationTree(uint256)`<br>`0x62e32be5` view | `(uint256 bucket)` → `(uint256 weight, uint256 ethOutstanding, uint256 zzzOutstanding)` | `allocationTree(0)` | Read reward tree totals | Anyone; read-only.<br>`src/ZZZRewards.sol:137` |
| `R` `assetCount()`<br>`0xeafe7a74` view | `()` → `(uint256)` | `assetCount()` | Read asset count | Anyone; read-only.<br>`src/ZZZRewards.sol:57` |
| `R` `assets(uint256)`<br>`0xcf35bdd0` view | `(uint256)` → `(address)` | `assets(0)` | Read assets | Anyone; read-only.<br>`src/base/ZZZExactLPRewardsCanonical.sol:42` |
| `R` `canonicalModule()`<br>`0x05819b68` view | `()` → `(address)` | `canonicalModule()` | Read fixed LP codec | Anyone; read-only.<br>`src/ZZZRewards.sol:24` |
| `R` `claimable(uint256,address)`<br>`0xa0c7f71c` view | `(uint256 id, address token)` → `(uint256)` | `claimable(NFT_ID, ZZZ_ADDRESS)` | Read funded claimable balance | Anyone; read-only.<br>`src/ZZZRewards.sol:132` |
| `R` `claimableComponents(uint256,address)`<br>`0xe539ae5b` view | `(uint256 id, address token)` → `(uint256 personal, uint256 shared)` | `claimableComponents(NFT_ID, 0x0000000000000000000000000000000000000000)` | Read whole LP components | Anyone; read-only.<br>`src/ZZZRewards.sol:123` |
| `R` `converter()`<br>`0xbd38837b` view | `()` → `(address)` | `converter()` | Read converter | Anyone; read-only.<br>`src/ZZZRewards.sol:23` |
| `R` `directLiabilities(address)`<br>`0x7ef3635c` view | `(address)` → `(uint256)` | `directLiabilities(0x0000000000000000000000000000000000000000)` | Read direct credit liabilities | Anyone; read-only.<br>`src/base/ZZZExactLPRewardsCanonical.sol:50` |
| `R` `isAsset(address)`<br>`0xc87fa42a` view | `(address)` → `(bool)` | `isAsset(TARGET_ADDRESS)` | Read is asset | Anyone; read-only.<br>`src/base/ZZZExactLPRewardsCanonical.sol:43` |
| `R` `liabilities(address)`<br>`0xb01083e2` view | `(address)` → `(uint256)` | `liabilities(TARGET_ADDRESS)` | Read liabilities | Anyone; read-only.<br>`src/base/ZZZExactLPRewardsCanonical.sol:44` |
| `R` `orphaned(address)`<br>`0x82a4b332` view | `(address)` → `(uint256)` | `orphaned(TARGET_ADDRESS)` | Read orphaned | Anyone; read-only.<br>`src/base/ZZZExactLPRewardsCanonical.sol:45` |
| `R` `rewardBucket(uint256)`<br>`0x11fc1415` view | `(uint256)` → `(uint256)` | `rewardBucket(NFT_ID)` | Read enrolled reward bucket | Anyone; read-only.<br>`src/base/ZZZExactLPRewardsCanonical.sol:51` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `canonicalBarrier()`<br>`0x0ccac6af` view | `()` → `()` | `canonicalBarrier()` | Check frozen callback barrier | Only the immutable RewardsCanonical companion; no wallet, governance or keeper may call directly.<br>`onlyCanonicalModule`<br>`src/base/ZZZExactLPRewardsCanonical.sol:125` |
| `M` `canonicalNode(uint256)`<br>`0x67890aaf` view | `(uint256 node)` → `((uint256 node, uint256[10] pending, uint128[10] high, uint256[10] low) r)` | `canonicalNode(1)` | Read raw allocation node | Only the immutable RewardsCanonical companion; no wallet, governance or keeper may call directly.<br>`onlyCanonicalModule`<br>`src/base/ZZZExactLPRewardsCanonical.sol:140` |
| `M` `canonicalSeed(uint256)`<br>`0x04112178` view | `(uint256 id)` → `((uint256 id, uint256 bucket, uint256 shares, bool eligible, uint256[2] personal, uint256[2] shared) r)` | `canonicalSeed(NFT_ID)` | Read exact NFT seed | Only the immutable RewardsCanonical companion; no wallet, governance or keeper may call directly.<br>`onlyCanonicalModule`<br>`src/base/ZZZExactLPRewardsCanonical.sol:129` |
| `M` `canonicalSend(address,address,uint256)`<br>`0x95fd1110` nonpayable | `(address token, address destination, uint256 amount)` → `()` | `canonicalSend(0x0000000000000000000000000000000000000000, PEER_CANONICAL_MODULE_ADDRESS, CAPTURED_BACKING_WEI)` | Send reviewed canonical backing | Only the immutable RewardsCanonical companion; no wallet, governance or keeper may call directly.<br>`onlyCanonicalModule nonReentrant`<br>`src/base/ZZZExactLPRewardsCanonical.sol:226` |
| `M` `canonicalWrite(uint8,bytes)`<br>`0x9dfad6d8` nonpayable | `(uint8 kind, bytes record)` → `()` | `canonicalWrite(1, SOURCE_AUTHENTICATED_SEED_BYTES)` | Restore typed LP record | Only the immutable RewardsCanonical companion; no wallet, governance or keeper may call directly.<br>`onlyCanonicalModule nonReentrant`<br>`src/base/ZZZExactLPRewardsCanonical.sol:164` |
| `M` `claimFor(uint256,address,address)`<br>`0x69bc2747` nonpayable | `(uint256 id, address token, address owner)` → `(uint256)` | `claimFor(NFT_ID, 0x0000000000000000000000000000000000000000, OWNER_ADDRESS)` | Forward authenticated owner claim | Only the NFT’s fixed ClaimRouter, with current-owner recheck.<br>`nonReentrant economic`<br>`src/ZZZRewards.sol:163` |
| `M` `creditCanonicalCutoff(uint256,address,uint256,uint256)`<br>`0xb16ea0db` payable | `(uint256 bucketId, address token, uint256 personal, uint256 shared)` → `()` | `creditCanonicalCutoff(BUCKET_ID, ZZZ_ADDRESS, PERSONAL, SHARED) value=SETTLEMENT_WEI wei` | Credit captured cutoff rewards | Only bound FeeController during frozen canonical settlement, after the LP companion has captured.<br>`nonReentrant`<br>`src/ZZZRewards.sol:92` |
| `M` `creditPool(uint256,address,uint256,uint256)`<br>`0x36aaad0d` payable | `(uint256 bucketId, address token, uint256 personal, uint256 shared)` → `()` | `creditPool(BUCKET_ID, ZZZ_ADDRESS, PERSONAL, SHARED) value=SETTLEMENT_WEI wei` | Credit funded LP rewards | Only the sealed FeeController module in operating state0.<br>`onlyModule nonReentrant economic`<br>`src/ZZZRewards.sol:88` |
| `M` `syncMembership(uint256)`<br>`0x96cbcf34` nonpayable | `(uint256 id)` → `()` | `syncMembership(NFT_ID)` | Enroll one collective share | Only the sealed Membership module, after eligibility/count writes.<br>`onlyModule nonReentrant economic`<br>`src/ZZZRewards.sol:78` |
| `M` `syncShares(uint256)`<br>`0x34e9af36` nonpayable | `(uint256 id)` → `()` | `syncShares(NFT_ID)` | Synchronize authenticated LP shares | Only the sealed Vault module, immediately after its share/total writes.<br>`onlyModule nonReentrant economic`<br>`src/ZZZRewards.sol:62` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address controller)` → `()` | `constructor(ACCESS_CONTROLLER_ADDRESS)` | Deploy exact LP ledger | Deployment/bootstrap transaction; codec construction is automatic.<br>`ZZZExactLPRewardsCanonical`<br>`src/ZZZRewards.sol:35` |
| `M` `receive()`<br>`receive` payable | `()` → `()` | `receive() value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement | Permissionless raw ETH receipt.<br>`src/ZZZRewards.sol:39` |

### ZZZRoyaltyRewards

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `allocateAllUnallocated(address,bytes32)`<br>`0x228e3b64` nonpayable | `(address asset, bytes32 reviewHash)` → `(uint256 amount)` | `allocateAllUnallocated(ADMITTED_ROYALTY_ASSET, REVIEW_HASH)` | Allocate all unallocated royalties | Current governance; sealed current canonical NFT, unpaused/no preparation; royalty window open.<br>`nonReentrant economic`<br>`src/ZZZRoyaltyRewards.sol:187` |
| `G` `allocateUnallocated(address,uint256,bytes32)`<br>`0xfd0d8faf` nonpayable | `(address asset, uint256 amount, bytes32 reviewHash)` → `()` | `allocateUnallocated(ADMITTED_ROYALTY_ASSET, UNALLOCATED_RAW_AMOUNT, REVIEW_HASH)` | Allocate reviewed original-currency royalties | Current governance only; sealed current canonical NFT, unpaused/no preparation. Authority checked before and after.<br>`nonReentrant economic`<br>`src/ZZZRoyaltyRewards.sol:181` |

**User and public calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `H` `claim(uint256,address)`<br>`0xddd5e1b2` nonpayable | `(uint256 id, address asset)` → `(uint256 amount)` | `claim(NFT_ID, 0x0000000000000000000000000000000000000000)` | Claim current owner's rewards | Current NFT owner; active economic state.<br>`nonReentrant economic`<br>`src/ZZZRoyaltyRewards.sol:451` |
| `P` `forwardLate(address)`<br>`0xbb5f13ee` nonpayable | `(address asset)` → `(uint256 amount)` | `forwardLate(ASSET_ADDRESS)` | Forward receipts to successor | Permissionless after authenticated canonical retirement.<br>`nonReentrant`<br>`src/ZZZRoyaltyRewards.sol:666` |
| `P` `fund(address,uint256)`<br>`0x7b1837de` nonpayable | `(address asset, uint256 amount)` → `()` | `fund(ASSET_ADDRESS, AMOUNT)` | Fund actual received royalties | Permissionless funder in active economic state.<br>`nonReentrant economic`<br>`src/ZZZRoyaltyRewards.sol:443` |
| `P` `sync(address)`<br>`0xa5841194` nonpayable | `(address asset)` → `(uint256 amount)` | `sync(ASSET_ADDRESS)` | Synchronize actual royalty receipts | Permissionless in active economic state.<br>`nonReentrant economic`<br>`src/ZZZRoyaltyRewards.sol:432` |
| `P` `syncAll()`<br>`0xa11e6464` nonpayable | `()` → `()` | `syncAll()` | Synchronize all admitted currencies | Permissionless in active economic state.<br>`nonReentrant economic`<br>`src/ZZZRoyaltyRewards.sol:437` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `ACTIVATION_WINDOW()`<br>`0x38ff1c38` view | `()` → `(uint256)` | `ACTIVATION_WINDOW()` | Read activation grace duration | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:44` |
| `R` `MAX_ASSETS()`<br>`0x76b1d08f` view | `()` → `(uint256)` | `MAX_ASSETS()` | Read max assets | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:37` |
| `R` `MAX_ERC20_ASSETS()`<br>`0x175dba89` view | `()` → `(uint256)` | `MAX_ERC20_ASSETS()` | Read max erc20 assets | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:36` |
| `R` `ROYALTY_ALLOCATION_VERSION()`<br>`0x433c5bfe` view | `()` → `(uint256)` | `ROYALTY_ALLOCATION_VERSION()` | Read royalty allocation version | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:42` |
| `R` `ROYALTY_RECOVERY_VERSION()`<br>`0xb6ecddf1` view | `()` → `(uint256)` | `ROYALTY_RECOVERY_VERSION()` | Read royalty recovery version | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:43` |
| `R` `ROYALTY_SETTLEMENT_VERSION()`<br>`0x768bc5c0` view | `()` → `(uint256)` | `ROYALTY_SETTLEMENT_VERSION()` | Read original-currency capability | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:41` |
| `R` `accounted(address)`<br>`0xee1a56ce` view | `(address asset)` → `(uint256)` | `accounted(TARGET_ADDRESS)` | Read accounted | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:84` |
| `R` `accrued(uint256,address)`<br>`0x9a157e3d` view | `(uint256, address)` → `(uint256)` | `accrued(NFT_ID, TARGET_ADDRESS)` | Read accrued | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:89` |
| `R` `activationCount()`<br>`0x6af411cd` view | `()` → `(uint256)` | `activationCount()` | Read activation count | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:90` |
| `R` `activationOrdinal(uint256)`<br>`0xeea359e3` view | `(uint256)` → `(uint256)` | `activationOrdinal(NFT_ID)` | Read activation ordinal | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:91` |
| `R` `allocationCursor(address)`<br>`0xbdcbaa54` view | `(address asset)` → `(uint256)` | `allocationCursor(ADMITTED_ROYALTY_ASSET)` | Read currency rounding cursor | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:56` |
| `R` `assetCapacity()`<br>`0x2c81c2d0` view | `()` → `(uint8)` | `assetCapacity()` | Read operating currency capacity | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:38` |
| `R` `assetCount()`<br>`0xeafe7a74` view | `()` → `(uint256)` | `assetCount()` | Read asset count | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:141` |
| `R` `assets(uint256)`<br>`0xcf35bdd0` view | `(uint256)` → `(address)` | `assets(0)` | Read assets | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:77` |
| `R` `canonicalAssetCount()`<br>`0x2c814968` view | `()` → `(uint256)` | `canonicalAssetCount()` | Read canonical asset count | Anyone; read-only.<br>`src/base/ZZZCanonicalLedger.sol:46` |
| `R` `canonicalBacking(uint256)`<br>`0x2f06c56e` view | `(uint256 i)` → `(address, uint256)` | `canonicalBacking(0)` | Read canonical backing | Anyone; read-only.<br>`src/base/ZZZCanonicalLedger.sol:47` |
| `R` `canonicalController()`<br>`0xffc91b0f` view | `()` → `(address)` | `canonicalController()` | Read canonical controller | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:48` |
| `R` `canonicalCount()`<br>`0xb01a5f0c` view | `()` → `(uint256)` | `canonicalCount()` | Read canonical count | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:551` |
| `R` `canonicalExport(uint256)`<br>`0xf41c9cb8` view | `(uint256 row)` → `(bytes)` | `canonicalExport(0)` | Read canonical export | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:554` |
| `R` `canonicalValidate()`<br>`0x22c06b41` view | `()` → `()` | `canonicalValidate()` | Validate imported classified backing | Anyone; read-only assertion.<br>`src/ZZZRoyaltyRewards.sol:639` |
| `R` `claimable(uint256,address)`<br>`0xa0c7f71c` view | `(uint256 id, address asset)` → `(uint256 amount)` | `claimable(NFT_ID, ASSET_ADDRESS)` | Read funded claimable balance | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:481` |
| `R` `effectiveEligibleCount(address)`<br>`0x470c3f73` view | `(address asset)` → `(uint256)` | `effectiveEligibleCount(ADMITTED_ROYALTY_ASSET)` | Read effective eligible prefix | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:316` |
| `R` `eligibleCount(address)`<br>`0x68a1fcf4` view | `(address asset)` → `(uint256)` | `eligibleCount(TARGET_ADDRESS)` | Read eligible count | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:54` |
| `R` `eligibleFor(uint256,address)`<br>`0xf62237f2` view | `(uint256 id, address asset)` → `(bool)` | `eligibleFor(NFT_ID, ASSET_ADDRESS)` | Read eligible for | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:310` |
| `R` `eligibleWeight(address)`<br>`0x8ffbeb09` view | `(address asset)` → `(uint256)` | `eligibleWeight(TARGET_ADDRESS)` | Read eligible weight | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:55` |
| `R` `isAsset(address)`<br>`0xc87fa42a` view | `(address)` → `(bool)` | `isAsset(TARGET_ADDRESS)` | Read is asset | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:78` |
| `R` `liabilities(address)`<br>`0xb01083e2` view | `(address)` → `(uint256)` | `liabilities(TARGET_ADDRESS)` | Read liabilities | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:87` |
| `R` `mintEnd()`<br>`0xea2b4ab2` view | `()` → `(uint64)` | `mintEnd()` | Read official sale end | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:45` |
| `R` `mintEndRevision()`<br>`0x24487d10` view | `()` → `(uint64)` | `mintEndRevision()` | Read sale review revision | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:46` |
| `R` `nft()`<br>`0x47ccca02` view | `()` → `(address)` | `nft()` | Read nft | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:39` |
| `R` `openingPool(address)`<br>`0x4a1eb9fd` view | `(address)` → `(uint256)` | `openingPool(ADMITTED_ROYALTY_ASSET)` | Read initial royalty pool | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:75` |
| `R` `orphaned(address)`<br>`0x82a4b332` view | `(address)` → `(uint256)` | `orphaned(TARGET_ADDRESS)` | Read orphaned | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:88` |
| `R` `pending(address)`<br>`0x5eebea20` view | `(address asset)` → `(uint256)` | `pending(ASSET_ADDRESS)` | Read unprocessed royalty receipts | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:385` |
| `R` `royaltiesOpen()`<br>`0x1c58ff95` view | `()` → `(bool)` | `royaltiesOpen()` | Check royalty claim opening | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:164` |
| `R` `royaltiesOpenAt()`<br>`0x0fef78e7` view | `()` → `(uint256)` | `royaltiesOpenAt()` | Read royalty opening time | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:161` |
| `R` `ticketStart(uint256)`<br>`0x617ec01b` view | `(uint256)` → `(uint256)` | `ticketStart(NFT_ID)` | Read raw ticket start | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:81` |
| `R` `totalWeight()`<br>`0x96c82e57` view | `()` → `(uint256)` | `totalWeight()` | Read total weight | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:80` |
| `R` `weightOf(uint256)`<br>`0x0767d178` view | `(uint256)` → `(uint256)` | `weightOf(NFT_ID)` | Read weight of | Anyone; read-only.<br>`src/ZZZRoyaltyRewards.sol:79` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `activate(uint256,uint256)`<br>`0x8ea8f83c` nonpayable | `(uint256 id, uint256 weight)` → `()` | `activate(NFT_ID, WEIGHT)` | Register activated royalty weight | Only the immutable NFT contract in active economic state.<br>`onlyNFT nonReentrant economic`<br>`src/ZZZRoyaltyRewards.sol:238` |
| `M` `addAsset(address)`<br>`0x298410e5` nonpayable | `(address token)` → `()` | `addAsset(ROYALTY_TOKEN_ADDRESS)` | Admit reward currency | Only immutable NFT via its governed asset-admission function.<br>`onlyNFT nonReentrant economic`<br>`src/ZZZRoyaltyRewards.sol:218` |
| `M` `bindCanonicalController(address)`<br>`0x1d8545d9` nonpayable | `(address controller)` → `()` | `bindCanonicalController(CONTROLLER_ADDRESS)` | Bind canonical controller once | Creating factory only; one-time binding.<br>`src/ZZZRoyaltyRewards.sol:130` |
| `M` `canonicalAccept(uint256,address)`<br>`0x8ab2198f` payable | `(uint256 i, address)` → `()` | `canonicalAccept(0, TARGET_ADDRESS) value=0 wei` | Accept authenticated classified backing | Only fixed CanonicalHandoff.<br>`canonicalOnly`<br>`src/base/ZZZCanonicalLedger.sol:59` |
| `M` `canonicalActivate()`<br>`0xc16d9d6a` nonpayable | `()` → `()` | `canonicalActivate()` | Activate imported ledger state | Only fixed CanonicalHandoff.<br>`canonicalOnly`<br>`src/ZZZRoyaltyRewards.sol:654` |
| `M` `canonicalCapture()`<br>`0x05a42a44` nonpayable | `()` → `()` | `canonicalCapture()` | Capture classified ledger backing | Only fixed CanonicalHandoff.<br>`canonicalOnly`<br>`src/ZZZRoyaltyRewards.sol:520` |
| `M` `canonicalImport(uint256,bytes)`<br>`0x546c94fc` nonpayable | `(uint256 row, bytes record)` → `()` | `canonicalImport(0, RECORD)` | Import authenticated accounting row | Only fixed CanonicalHandoff.<br>`canonicalOnly`<br>`src/ZZZRoyaltyRewards.sol:571` |
| `M` `canonicalRecoverCancelled(address,address)`<br>`0x6492d0fa` nonpayable | `(address asset, address receiver)` → `(uint256 amount)` | `canonicalRecoverCancelled(ADMITTED_ROYALTY_ASSET, VERIFIED_ACTIVE_ROYALTY_LEDGER)` | Return cancelled royalty currency | Fixed canonical coordinator only; cancelled state4; nonReentrant.<br>`canonicalOnly nonReentrant`<br>`src/ZZZRoyaltyRewards.sol:678` |
| `M` `canonicalRelease(uint256,address)`<br>`0x583659e4` nonpayable | `(uint256 i, address destination)` → `()` | `canonicalRelease(0, DESTINATION_ADDRESS)` | Release authenticated classified backing | Only fixed CanonicalHandoff.<br>`canonicalOnly`<br>`src/base/ZZZCanonicalLedger.sol:50` |
| `M` `canonicalRestore(uint256,address)`<br>`0x40c52d64` payable | `(uint256 i, address)` → `()` | `canonicalRestore(0, TARGET_ADDRESS) value=0 wei` | Restore captured source backing | Only fixed CanonicalHandoff.<br>`canonicalOnly`<br>`src/base/ZZZCanonicalLedger.sol:64` |
| `M` `canonicalSettle()`<br>`0xb3660c24` nonpayable | `()` → `()` | `canonicalSettle()` | Settle captured reward indexes | Only fixed CanonicalHandoff.<br>`canonicalOnly`<br>`src/ZZZRoyaltyRewards.sol:539` |
| `M` `claimFor(uint256,address,address)`<br>`0x69bc2747` nonpayable | `(uint256 id, address asset, address owner)` → `(uint256 amount)` | `claimFor(NFT_ID, 0x0000000000000000000000000000000000000000, OWNER_ADDRESS)` | Forward authenticated owner claim | Only the NFT’s immutable ClaimRouter.<br>`nonReentrant economic`<br>`src/ZZZRoyaltyRewards.sol:456` |
| `M` `increaseAssetCapacity(uint8,bytes32)`<br>`0x0b2411c0` nonpayable | `(uint8 capacity, bytes32 reviewHash)` → `()` | `increaseAssetCapacity(32, CAPACITY_REVIEW_HASH)` | Increase authenticated currency capacity | Immutable NFT only through its governance wrapper.<br>`onlyNFT nonReentrant economic`<br>`src/ZZZRoyaltyRewards.sol:145` |
| `M` `setMintEnd(uint64)`<br>`0xd45e41d8` nonpayable | `(uint64 end)` → `()` | `setMintEnd(OFFICIAL_MINT_END_UNIX_SECONDS)` | Set authenticated sale end | Immutable NFT only through its governance wrapper.<br>`onlyNFT nonReentrant economic`<br>`src/ZZZRoyaltyRewards.sol:154` |
| `M` `syncForActivation(address,uint256)`<br>`0x8c0863b2` nonpayable | `(address asset, uint256 readLimits)` → `()` | `syncForActivation(ASSET_ADDRESS, AUTHENTICATED_READ_LIMITS)` | Isolate optional currency synchronization | Ledger SELF only inside NFT activation; direct operator/wallet calls revert.<br>`src/ZZZRoyaltyRewards.sol:288` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address nftController)` → `()` | `constructor(NFT_CONTROLLER_ADDRESS)` | Deploy bound implementation | Deployment only; required creator/controller/parent checks apply before this instance can be bound/sealed.<br>`src/ZZZRoyaltyRewards.sol:114` |
| `P` `receive()`<br>`receive` payable | `()` → `()` | `receive() value=ROYALTY_ETH_WEI wei` | Receive marketplace ETH royalties | Permissionless native payment.<br>`src/ZZZRoyaltyRewards.sol:127` |

### ZZZLPRewardConverter

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `addRoute((address,address,address,address,uint24,bytes32,bytes32,bytes32,bytes32,bytes32))`<br>`0x45b22448` nonpayable | `((address source, address router, address factory, address pool, uint24 fee, bytes32 sourceCodeHash, bytes32 routerCodeHash, bytes32 factoryCodeHash, bytes32 poolCodeHash, bytes32 reviewHash) policy)` → `(bytes32 id)` | `addRoute(["SOURCE_ADDRESS", "ROUTER_ADDRESS", "FACTORY_ADDRESS", "POOL_ADDRESS", "FEE", "SOURCE_CODE_HASH", "ROUTER_CODE_HASH", "FACTORY_CODE_HASH", "POOL_CODE_HASH", "REVIEW_HASH"])` | Admit reviewed swap route | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/base/ZZZRewardConverter.sol:98` |
| `G` `addV4Route((address,address,(address,address,uint24,int24,address),address,address,bytes32,bytes32,bytes32,bytes32,bytes32))`<br>`0xb0e22c52` nonpayable | `((address source, address output, (address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, address poolManager, address stateView, bytes32 sourceCodeHash, bytes32 outputCodeHash, bytes32 poolManagerCodeHash, bytes32 stateViewCodeHash, bytes32 reviewHash) policy)` → `(bytes32 id)` | `addV4Route(["SOURCE_ADDRESS", "OUTPUT_ADDRESS", ["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], "POOL_MANAGER_ADDRESS", "STATE_VIEW_ADDRESS", "SOURCE_CODE_HASH", "OUTPUT_CODE_HASH", "POOL_MANAGER_CODE_HASH", "STATE_VIEW_CODE_HASH", "REVIEW_HASH"])` | Admit native conversion route | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/base/ZZZRewardConverter.sol:108` |
| `G` `configureWrapper((bytes32,address,address,address,bytes32,bytes32,bytes32))`<br>`0xeffe93de` nonpayable | `((bytes32 codeHash, address admin, address implementation, address adminOwner, bytes32 adminCodeHash, bytes32 implementationCodeHash, bytes32 reviewHash) policy)` → `()` | `configureWrapper(["CODE_HASH", "ADMIN_ADDRESS", "IMPLEMENTATION_ADDRESS", "ADMIN_OWNER_ADDRESS", "ADMIN_CODE_HASH", "IMPLEMENTATION_CODE_HASH", "REVIEW_HASH"])` | Configure reviewed wrapper policy | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/base/ZZZRewardConverter.sol:80` |
| `G` `setConversionLossBps(uint16)`<br>`0xdcc361b6` nonpayable | `(uint16 value)` → `()` | `setConversionLossBps(100)` | Set conversion execution-loss limit | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/base/ZZZRewardConverter.sol:92` |
| `G` `setEnabled(bool)`<br>`0x328d8f72` nonpayable | `(bool value)` → `()` | `setEnabled(VALUE)` | Enable or disable conversion | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/base/ZZZRewardConverter.sol:87` |
| `G` `setRouteEnabled(bytes32,bool)`<br>`0xf15f48d4` nonpayable | `(bytes32 id, bool value)` → `()` | `setRouteEnabled(REVIEWED_ROUTE_ID, VALUE)` | Enable or disable reviewed route | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration. Additional guards: operating canonical lifecycle and no preparation, nonReentrant.<br>`onlyGovernance operating nonReentrant`<br>`src/base/ZZZRewardConverter.sol:126` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `MAX_LOSS_BPS()`<br>`0xc187241c` view | `()` → `(uint256)` | `MAX_LOSS_BPS()` | Read max loss bps | Anyone; read-only.<br>`src/base/ZZZRewardConverter.sol:31` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `conversionLossBps()`<br>`0x1d41ead8` view | `()` → `(uint16)` | `conversionLossBps()` | Read conversion loss bps | Anyone; read-only.<br>`src/base/ZZZRewardConverter.sol:32` |
| `R` `enabled()`<br>`0x238dafe0` view | `()` → `(bool)` | `enabled()` | Read enabled | Anyone; read-only.<br>`src/base/ZZZRewardConverter.sol:59` |
| `R` `ledger()`<br>`0x56397c35` view | `()` → `(address)` | `ledger()` | Read ledger | Anyone; read-only.<br>`src/base/ZZZRewardConverter.sol:33` |
| `R` `route(bytes32)`<br>`0x95bc81be` view | `(bytes32 id)` → `((address source, address router, address factory, address pool, uint24 fee, bytes32 sourceCodeHash, bytes32 routerCodeHash, bytes32 factoryCodeHash, bytes32 poolCodeHash, bytes32 reviewHash))` | `route(REVIEWED_ROUTE_ID)` | Read route | Anyone; read-only.<br>`src/base/ZZZRewardConverter.sol:105` |
| `R` `routeEnabled(bytes32)`<br>`0x2e59691a` view | `(bytes32 id)` → `(bool)` | `routeEnabled(REVIEWED_ROUTE_ID)` | Read route enabled | Anyone; read-only.<br>`src/base/ZZZRewardConverter.sol:123` |
| `R` `routeExists(bytes32)`<br>`0x1ea6d003` view | `(bytes32 id)` → `(bool)` | `routeExists(REVIEWED_ROUTE_ID)` | Read route exists | Anyone; read-only.<br>`src/base/ZZZRewardConverter.sol:122` |
| `R` `routeKind(bytes32)`<br>`0x2e4c02f3` view | `(bytes32 id)` → `(uint8)` | `routeKind(REVIEWED_ROUTE_ID)` | Read route kind | Anyone; read-only.<br>`src/base/ZZZRewardConverter.sol:119` |
| `R` `v4Executor()`<br>`0x0502e8d4` view | `()` → `(address)` | `v4Executor()` | Read v4 executor | Anyone; read-only.<br>`src/base/ZZZRewardConverter.sol:35` |
| `R` `v4Route(bytes32)`<br>`0xa4dd5b7c` view | `(bytes32 id)` → `((address source, address output, (address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, address poolManager, address stateView, bytes32 sourceCodeHash, bytes32 outputCodeHash, bytes32 poolManagerCodeHash, bytes32 stateViewCodeHash, bytes32 reviewHash))` | `v4Route(REVIEWED_ROUTE_ID)` | Read v4 route | Anyone; read-only.<br>`src/base/ZZZRewardConverter.sol:116` |
| `R` `wrapper()`<br>`0xac210cc7` view | `()` → `(address)` | `wrapper()` | Read wrapper | Anyone; read-only.<br>`src/base/ZZZRewardConverter.sol:34` |
| `R` `wrapperPolicy()`<br>`0x07bf1545` view | `()` → `(bytes32 codeHash, address admin, address implementation, address adminOwner, bytes32 adminCodeHash, bytes32 implementationCodeHash, bytes32 reviewHash)` | `wrapperPolicy()` | Read wrapper policy | Anyone; read-only.<br>`src/base/ZZZRewardConverter.sol:58` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `convert(address,uint256,bytes32,uint256,uint256)`<br>`0x7038abfa` nonpayable | `(address source, uint256 amount, bytes32 routeId, uint256 minimumETH, uint256 deadline)` → `(uint256 output)` | `convert(SOURCE_ADDRESS, AMOUNT, REVIEWED_ROUTE_ID, MINIMUM_ETH_WEI, UNIX_DEADLINE)` | Convert authenticated ledger funds | Only the immutable bound reward ledger.<br>`live operating nonReentrant`<br>`src/base/ZZZRewardConverter.sol:159` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address,address)`<br>`constructor` nonpayable | `(address controller, address rewards, address wrappedETH)` → `()` | `constructor(CONTROLLER_ADDRESS, REWARDS_ADDRESS, WRAPPED_ETH_ADDRESS)` | Deploy bound implementation | Deployment only; required creator/controller/parent checks apply before this instance can be bound/sealed.<br>`ZZZRewardConverter`<br>`src/ZZZLPRewardConverter.sol:9` |
| `M` `receive()`<br>`receive` payable | `()` → `()` | `receive() value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement | Only the operation’s nonzero authenticated nativeSender.<br>`src/base/ZZZRewardConverter.sol:76` |

### ZZZClaimRouter

**User and public calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `H` `claimBatch((uint256,address,bool)[])`<br>`0xbbeaec93` nonpayable | `((uint256 nftId, address asset, bool royalty)[] claims)` → `(uint256[] amounts)` | `claimBatch([["NFT_ID", "0x0000000000000000000000000000000000000000", false], ["NFT_ID", "0x0000000000000000000000000000000000000000", true]])` | Claim selected funded rewards | Current owner of every selected NFT; fixed canonical NFT binding required.<br>`nonReentrant`<br>`src/ZZZClaimRouter.sol:48` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `MAX_CLAIMS()`<br>`0xcf62ba92` view | `()` → `(uint256)` | `MAX_CLAIMS()` | Read max claims | Anyone; read-only.<br>`src/ZZZClaimRouter.sol:16` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/ZZZClaimRouter.sol:17` |
| `R` `nft()`<br>`0x47ccca02` view | `()` → `(address)` | `nft()` | Read nft | Anyone; read-only.<br>`src/ZZZClaimRouter.sol:18` |
| `R` `royalties()`<br>`0xf053dc5c` view | `()` → `(address)` | `royalties()` | Read royalties | Anyone; read-only.<br>`src/ZZZClaimRouter.sol:19` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address,address)`<br>`constructor` nonpayable | `(address controller, address nftController, address royaltyLedger)` → `()` | `constructor(CONTROLLER_ADDRESS, NFT_CONTROLLER_ADDRESS, ROYALTY_LEDGER_ADDRESS)` | Deploy bound implementation | Deployment only; required creator/controller/parent checks apply before this instance can be bound/sealed.<br>`src/ZZZClaimRouter.sol:35` |


## Primary mint and sale stages

### ZZZSeaDropMint

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `configure((uint16,uint16,uint16,uint16,uint8,uint48,uint48,uint48,uint48,uint48,uint48,bool,bytes32,address,bytes32),uint128,bytes32)`<br>`0x95907c01` nonpayable | `((uint16 teamAllocation, uint16 allowlistAllocation, uint16 publicWalletLimit, uint16 feeBps, uint8 maxBatch, uint48 teamStart, uint48 teamEnd, uint48 allowlistStart, uint48 allowlistEnd, uint48 publicStart, uint48 publicEnd, bool releaseUnusedTeamToPublic, bytes32 merkleRoot, address feeRecipient, bytes32 allowedPayersHash) next, uint128 expectedMintPrice, bytes32 reviewHash)` → `()` | `configure(["20", "500", "PUBLIC_LIFETIME_WALLET_LIMIT", "REVIEWED_PRIMARY_FEE_BPS", "CONFIGURED_MAX_MINT_BATCH", "TEAM_START_UNIX", "TEAM_END_UNIX", "ALLOWLIST_START_UNIX", "ALLOWLIST_END_UNIX", "PUBLIC_START_UNIX", "PUBLIC_END_UNIX", false, "REVIEWED_TEAM_ALLOWLIST_ROOT", "REVIEWED_PLATFORM_FEE_RECIPIENT_ADDRESS", "REVIEWED_SORTED_PAYERS_ARRAY_HASH"], REVIEWED_MINT_PRICE_WEI, SOURCE_BOUND_MANIFEST_REVIEW_HASH)` | Configure reviewed mint stages | Governance only after seal; bootstrap before seal. Operating/canonical/terminal-exit guards apply.<br>`onlyGovernance operating principalOperating`<br>`src/ZZZSeaDropMint.sol:96` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `ALLOWLIST()`<br>`0x1f3a6f04` view | `()` → `(uint8)` | `ALLOWLIST()` | Read allowlist phase code | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:29` |
| `R` `MAX_BATCH_ENGINEERING()`<br>`0xd74775e5` view | `()` → `(uint256)` | `MAX_BATCH_ENGINEERING()` | Read batch engineering ceiling | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:26` |
| `R` `MAX_PAYERS_ENGINEERING()`<br>`0xdfcfe8ac` view | `()` → `(uint256)` | `MAX_PAYERS_ENGINEERING()` | Read payer engineering ceiling | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:27` |
| `R` `MAX_SUPPLY()`<br>`0x32cb6b0c` view | `()` → `(uint256)` | `MAX_SUPPLY()` | Read fixed supply ceiling | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:25` |
| `R` `MINT_INTEGRATION_VERSION()`<br>`0x633ac7c3` view | `()` → `(uint256)` | `MINT_INTEGRATION_VERSION()` | Read mint integration version | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:24` |
| `R` `PUBLIC()`<br>`0xc1179a7f` view | `()` → `(uint8)` | `PUBLIC()` | Read public phase code | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:30` |
| `R` `TEAM()`<br>`0xcecdc6aa` view | `()` → `(uint8)` | `TEAM()` | Read free-team phase code | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:28` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read immutable authority controller | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `activeFingerprint()`<br>`0x51bf47f6` view | `()` → `(bytes32)` | `activeFingerprint()` | Read in-flight batch fingerprint | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:206` |
| `R` `activeRecipient()`<br>`0xc0d2af55` view | `()` → `(address)` | `activeRecipient()` | Read in-flight mint beneficiary | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:66` |
| `R` `allowlistMinted(address)`<br>`0xe81ed044` view | `(address)` → `(uint256)` | `allowlistMinted(ORIGINAL_MINT_RECIPIENT_ADDRESS)` | Read paid allowlist usage | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:62` |
| `R` `assertCanonicalCount()`<br>`0xe496a9a2` view | `()` → `()` | `assertCanonicalCount()` | Validate aggregate mint counts | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:219` |
| `R` `configurationHash()`<br>`0x183ccffa` view | `()` → `(bytes32)` | `configurationHash()` | Read local configuration hash | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:239` |
| `R` `configurationReviewHash()`<br>`0x7f069c1f` view | `()` → `(bytes32)` | `configurationReviewHash()` | Read manifest review commitment | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:57` |
| `R` `configurationValuesHash()`<br>`0x5f461fc2` view | `()` → `(bytes32)` | `configurationValuesHash()` | Read semantic settings hash | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:246` |
| `R` `configured()`<br>`0x8772a23a` view | `()` → `(bool)` | `configured()` | Read configuration presence | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:54` |
| `R` `currentPhase()`<br>`0x055ad42e` view | `()` → `(uint8)` | `currentPhase()` | Read current mint phase | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:230` |
| `R` `expectedPublicDrop()`<br>`0xd0432278` view | `()` → `((uint80 mintPrice, uint48 startTime, uint48 endTime, uint16 maxTotalMintableByWallet, uint16 feeBps, bool restrictFeeRecipients))` | `expectedPublicDrop()` | Read expected public terms | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:250` |
| `R` `lifetimeMinted(address)`<br>`0x92ad1428` view | `(address)` → `(uint256)` | `lifetimeMinted(ORIGINAL_MINT_RECIPIENT_ADDRESS)` | Read original lifetime issuance | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:61` |
| `R` `mintConfig()`<br>`0xe7cc7244` view | `()` → `((uint16 teamAllocation, uint16 allowlistAllocation, uint16 publicWalletLimit, uint16 feeBps, uint8 maxBatch, uint48 teamStart, uint48 teamEnd, uint48 allowlistStart, uint48 allowlistEnd, uint48 publicStart, uint48 publicEnd, bool releaseUnusedTeamToPublic, bytes32 merkleRoot, address feeRecipient, bytes32 allowedPayersHash))` | `mintConfig()` | Read reviewed mint settings | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:83` |
| `R` `mintStage(uint256)`<br>`0x5554533a` view | `(uint256)` → `(uint8)` | `mintStage(SOURCE_MINT_ORDINAL)` | Read ordinal issuance phase | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:64` |
| `R` `mintStats(address)`<br>`0xa8d759e2` view | `(address recipient)` → `(uint256, uint256, uint256)` | `mintStats(ORIGINAL_MINT_RECIPIENT_ADDRESS)` | Read complete issuance statistics | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:225` |
| `R` `minting()`<br>`0x7dc2268c` view | `()` → `(bool)` | `minting()` | Read active batch flag | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:55` |
| `R` `nft()`<br>`0x47ccca02` view | `()` → `(address)` | `nft()` | Read fixed NFT caller | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:50` |
| `R` `originalMintRecipient(uint256)`<br>`0x6f8a1e58` view | `(uint256)` → `(address)` | `originalMintRecipient(SOURCE_MINT_ORDINAL)` | Read ordinal original recipient | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:63` |
| `R` `phaseMinted(uint8)`<br>`0x0c7f8b93` view | `(uint8)` → `(uint256)` | `phaseMinted(3)` | Read phase issuance total | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:60` |
| `R` `reviewedMintPrice()`<br>`0xab5bd30b` view | `()` → `(uint128)` | `reviewedMintPrice()` | Read reviewed paid mint price | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:58` |
| `R` `revision()`<br>`0x7cc96380` view | `()` → `(uint64)` | `revision()` | Read mint configuration revision | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:56` |
| `R` `seaDrop()`<br>`0x8d8a5aef` view | `()` → `(address)` | `seaDrop()` | Read fixed mint singleton | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:51` |
| `R` `seaDropCodeHash()`<br>`0x15d85488` view | `()` → `(bytes32)` | `seaDropCodeHash()` | Read singleton runtime hash | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:52` |
| `R` `totalMinted()`<br>`0xa2309ff8` view | `()` → `(uint256)` | `totalMinted()` | Read lifetime issued total | Anyone; read-only.<br>`src/ZZZSeaDropMint.sol:59` |
| `R` `validateBinding()`<br>`0x3a5a7f01` view | `()` → `()` | `validateBinding()` | Validate empty binding handshake | Fixed NFT only; guarded read during its one-time binding.<br>`onlyNFT`<br>`src/ZZZSeaDropMint.sol:87` |
| `R` `validateMintReview(bytes32)`<br>`0x2ddc9aac` view | `(bytes32 fingerprint)` → `(address)` | `validateMintReview(ACTIVE_BATCH_FINGERPRINT)` | Read authenticated active beneficiary | Fixed NFT only; guarded read, not an operator review generator.<br>`onlyNFT`<br>`src/ZZZSeaDropMint.sol:201` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `beginMint(address,address,uint256)`<br>`0xe466296d` nonpayable | `(address caller, address recipient, uint256 quantity)` → `(uint256 firstOrdinal, bytes32 fingerprint, uint8 phase)` | `beginMint(FIXED_SEADROP_ADDRESS, ORIGINAL_MINT_RECIPIENT_ADDRESS, 1)` | Reserve complete authenticated batch | Fixed NFT only; internal parent workflow, never an operator transaction.<br>`onlyNFT live operating principalOperating`<br>`src/ZZZSeaDropMint.sol:162` |
| `M` `finishMint(bytes32)`<br>`0xf0f9ef19` nonpayable | `(bytes32 fingerprint)` → `()` | `finishMint(ACTIVE_BATCH_FINGERPRINT)` | Finish authenticated NFT callback | Fixed NFT only; internal parent workflow, never an operator transaction.<br>`onlyNFT live operating principalOperating`<br>`src/ZZZSeaDropMint.sol:192` |
| `M` `prepareUpdate(address,bytes)`<br>`0x10845ce5` nonpayable | `(address caller, bytes originalData)` → `(bytes encoded)` | `prepareUpdate(FORWARDED_GOVERNANCE_ADDRESS, EXACT_TYPED_NFT_SETTER_CALLDATA)` | Prepare fixed typed setter | Fixed NFT only; internal parent workflow, never an operator transaction.<br>`onlyNFT operating principalOperating`<br>`src/ZZZSeaDropMint.sol:124` |
| `M` `restoreMint(uint256,address,uint8)`<br>`0x73774cee` nonpayable | `(uint256 ordinal, address recipient, uint8 phase)` → `()` | `restoreMint(SOURCE_MINT_ORDINAL, ORIGINAL_MINT_RECIPIENT_ADDRESS, SOURCE_MINT_STAGE)` | Restore original issuance books | Fixed NFT only while importing state2; not an operator repair/reset endpoint.<br>`onlyNFT`<br>`src/ZZZSeaDropMint.sol:210` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address,address,bytes32)`<br>`constructor` nonpayable | `(address controller, address collection, address seaDropImplementation, bytes32 expectedCodeHash)` → `()` | `constructor(CONTROLLER_ADDRESS, EMPTY_NFT_ADDRESS, VERIFIED_SEADROP_ADDRESS, VERIFIED_SEADROP_RUNTIME_HASH)` | Deploy fixed mint policy | Deployment only; exact collection/controller, empty issued supply, policy and reviewed singleton code required.<br>`ZZZModule`<br>`src/ZZZSeaDropMint.sol:72` |


## Parking, holder return and canonical replacement

### ZZZMigration

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `allocatePrincipal(uint256)`<br>`0x5bf6d407` nonpayable | `(uint256 maximum)` → `()` | `allocatePrincipal(MAXIMUM)` | Allocate terminal holder principal | Governance only; after seal current governance via canConfigure, canonical operating/no preparation. Requires Allocating phase; ordinary pause does not block this governed terminal step.<br>`onlyGovernance operating nonReentrant`<br>`src/ZZZMigration.sol:247` |
| `G` `beginCollectiveExit(bytes32)`<br>`0x47b39f03` nonpayable | `(bytes32 reviewHash)` → `()` | `beginCollectiveExit(REVIEW_HASH)` | Start irreversible holder return | Current governance through controller; sealed, paused, canonical operating and not preparing.<br>`onlyGovernance operating nonReentrant`<br>`src/ZZZMigration.sol:180` |
| `G` `closeBucket(uint256,uint256,uint256,uint256)`<br>`0xea959059` nonpayable | `(uint256 bucket, uint256 minimumETH, uint256 minimumZZZ, uint256 deadline)` → `()` | `closeBucket(BUCKET_ID, MINIMUM_ETH_WEI, MINIMUM_ZZZ, UNIX_DEADLINE)` | Close terminal principal bucket | Current governance; terminal exit in Closing, paused and canonical operating.<br>`onlyGovernance operating nonReentrant`<br>`src/ZZZMigration.sol:217` |
| `G` `closeResidual((uint256,bytes32,uint256,uint256,uint256,uint64,uint64,address,address,uint128,uint128,uint256,bytes32,bytes32))`<br>`0x5bb46586` nonpayable | `((uint256 bucketId, bytes32 poolId, uint256 lpTokenId, uint256 totalShares, uint256 depositUSD, uint64 custodyEpoch, uint64 nonce, address token0, address token1, uint128 minimum0, uint128 minimum1, uint256 deadline, bytes32 reviewHash, bytes32 portfolioHash) r)` → `()` | `closeResidual(["BUCKET_ID", "POOL_ID", "LP_TOKEN_ID", "TOTAL_SHARES", "DEPOSIT_USD", "CUSTODY_EPOCH", "CURRENT_NONCE", "0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "MINIMUM0", "MINIMUM1", "UNIX_DEADLINE", "REVIEW_HASH", "PORTFOLIO_HASH"])` | Close residual; retain main | Selected governance only; sealed/globally paused, operating canonical lifecycle without preparation or terminal LP exit; nonreentrant.<br>`onlyGovernance operating principalOperating nonReentrant`<br>`src/ZZZMigration.sol:361` |
| `B` `configureZZZ(address,bytes32,bytes32)`<br>`0x6f571c8a` nonpayable | `(address token, bytes32 codeHash, bytes32 reviewHash)` → `()` | `configureZZZ(ZZZ_ADDRESS, CODE_HASH, REVIEW_HASH)` | Bind fixed ZZZ identity | Only the current bootstrap before sealing; unavailable after sealing. A distinct governance wallet is not the bootstrap. Additional guards: nonReentrant, unset fixed ZZZ identity matching source admission, Rewards and immutable Buyback.<br>`onlyGovernance nonReentrant`<br>`src/ZZZMigration.sol:169` |
| `G` `consolidateResidual((uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32),bool)`<br>`0x573f99e1` nonpayable | `((uint256 bucket, bytes32 custodyHash, uint8 checks, int24 lower, int24 upper, bytes32 swapPool, bool zeroForOne, uint128 amountIn, uint128 minimumOut, uint128 minimumLiquidity, uint256 deadline, bytes32 reviewHash) request, bool forced)` → `()` | `consolidateResidual(["BUCKET_ID", "CONSOLIDATION_CUSTODY_HASH", "14", "CURRENT_MAIN_LOWER_TICK", "CURRENT_MAIN_UPPER_TICK", "0x0000000000000000000000000000000000000000000000000000000000000000", false, "0", "0", "MINIMUM_ADDED_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"], false)` | Reinvest residual into same main | Current governance only; sealed/paused, operating, no preparation/canonical/terminal lock; nonreentrant and rechecked after callbacks.<br>`onlyGovernance operating principalOperating nonReentrant`<br>`src/ZZZMigration.sol:115` |
| `G` `distributePrincipal(uint256[])`<br>`0x114d5f3c` nonpayable | `(uint256[] ids)` → `(uint256 paid)` | `distributePrincipal(["NFT_ID"])` | Pay terminal current holders | Governance only; current governance rechecked after callbacks, canonical operating/no preparation. Requires Ready phase; ordinary pause does not block these owner payouts.<br>`onlyGovernance operating nonReentrant`<br>`src/ZZZMigration.sol:292` |
| `G` `emergencyRebalance((uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32))`<br>`0x42ef002c` nonpayable | `((uint256 bucket, bytes32 custodyHash, uint8 checks, int24 lower, int24 upper, bytes32 swapPool, bool zeroForOne, uint128 amountIn, uint128 minimumOut, uint128 minimumLiquidity, uint256 deadline, bytes32 reviewHash) request)` → `()` | `emergencyRebalance(["BUCKET_ID", "CUSTODY_HASH", "31", "LOWER_TICK", "UPPER_TICK", "SWAP_POOL", "ZERO_FOR_ONE", "AMOUNT_IN", "MINIMUM_OUT", "MINIMUM_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"])` | Force reviewed emergency consolidation | Current governance only; sealed/paused, operating, no canonical preparation/import/retirement or terminal LP exit. Nonreentrant; not a keeper fallback.<br>`onlyGovernance operating principalOperating nonReentrant`<br>`src/ZZZMigration.sol:104` |
| `G` `invalidateParking(uint256)`<br>`0x54fcf38b` nonpayable | `(uint256 id)` → `()` | `invalidateParking(BUCKET_ID)` | Invalidate reviewed parking nonce | Drain-authorized governance before irreversible LP exit.<br>`onlyDrainGovernance principalOperating`<br>`src/ZZZMigration.sol:373` |
| `G` `moveFunds(uint256,bytes32,uint128,uint256)`<br>`0x06779aa4` nonpayable | `(uint256 id, bytes32 pool, uint128 minimum, uint256 deadline)` → `()` | `moveFunds(BUCKET_ID, POOL_ID, MINIMUM, UNIX_DEADLINE)` | Move LP between admitted pools | Current governance; live and before irreversible LP exit.<br>`onlyGovernance live principalOperating nonReentrant`<br>`src/ZZZMigration.sol:339` |
| `G` `park((uint256,bytes32,uint256,uint256,uint256,uint64,uint64,address,address,uint128,uint128,uint256,bytes32,bytes32))`<br>`0xa4ff29f8` nonpayable | `((uint256 bucketId, bytes32 poolId, uint256 lpTokenId, uint256 totalShares, uint256 depositUSD, uint64 custodyEpoch, uint64 nonce, address token0, address token1, uint128 minimum0, uint128 minimum1, uint256 deadline, bytes32 reviewHash, bytes32 portfolioHash) r)` → `()` | `park(["BUCKET_ID", "POOL_ID", "LP_TOKEN_ID", "TOTAL_SHARES", "DEPOSIT_USD", "CUSTODY_EPOCH", "CURRENT_NONCE", "0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "MINIMUM0", "MINIMUM1", "UNIX_DEADLINE", "REVIEW_HASH", "PORTFOLIO_HASH"])` | Close LP into attributed idle | Drain-authorized governance while globally paused,before terminal exit; nonreentrant.<br>`onlyDrainGovernance principalOperating nonReentrant`<br>`src/ZZZMigration.sol:347` |
| `G` `resume(uint256,bytes32,uint128,uint256)`<br>`0x87ff232e` nonpayable | `(uint256 id, bytes32 pool, uint128 minimum, uint256 deadline)` → `()` | `resume(BUCKET_ID, POOL_ID, MINIMUM, UNIX_DEADLINE)` | Redeploy parked LP principal | Current governance; live and before irreversible LP exit.<br>`onlyGovernance live principalOperating nonReentrant`<br>`src/ZZZMigration.sol:343` |

**User and public calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `H` `claimPrincipal(uint256,address)`<br>`0xf400c743` nonpayable | `(uint256 id, address recipient)` → `()` | `claimPrincipal(NFT_ID, RECIPIENT_ADDRESS)` | Claim unpaid exit principal | Actual current NFT owner only, not ERC721 approvals; Ready phase and canonical operating lifecycle, not preparing.<br>`operating nonReentrant`<br>`src/ZZZMigration.sol:311` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `CUSTODY_VERSION()`<br>`0x1c329fae` view | `()` → `(uint8)` | `CUSTODY_VERSION()` | Read custody version | Anyone; read-only.<br>`src/ZZZMigration.sol:32` |
| `R` `EMERGENCY_REBALANCE_VERSION()`<br>`0xf2fb9fa7` view | `()` → `(uint256)` | `EMERGENCY_REBALANCE_VERSION()` | Read emergency rebalance version | Anyone; read-only.<br>`src/ZZZMigration.sol:33` |
| `R` `MAX_BATCH()`<br>`0x950bff9f` view | `()` → `(uint256)` | `MAX_BATCH()` | Read max batch | Anyone; read-only.<br>`src/ZZZMigration.sol:36` |
| `R` `RESIDUAL_EXIT_VERSION()`<br>`0x59d509f7` view | `()` → `(uint256)` | `RESIDUAL_EXIT_VERSION()` | Read residual exit version | Anyone; read-only.<br>`src/ZZZMigration.sol:34` |
| `R` `RESIDUAL_REINVEST_VERSION()`<br>`0x168da54f` view | `()` → `(uint256)` | `RESIDUAL_REINVEST_VERSION()` | Read residual reinvest capability | Anyone; read-only.<br>`src/ZZZMigration.sol:35` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `activePlan(uint256)`<br>`0x068e3489` pure | `(uint256)` → `(bytes32)` | `activePlan(BUCKET_ID)` | Read active plan | Anyone; read-only.<br>`src/ZZZMigration.sol:162` |
| `R` `allocationCursor()`<br>`0xc7ba6f9d` view | `()` → `(uint256)` | `allocationCursor()` | Read allocation cursor | Anyone; read-only.<br>`src/ZZZMigration.sol:63` |
| `R` `bucketSettlement(uint256)`<br>`0xfeae9a2a` view | `(uint256)` → `(uint256 totalShares, uint256 ethAmount, uint256 zzzAmount, uint256 allocatedShares, uint256 allocatedETH, uint256 allocatedZZZ, bool closed)` | `bucketSettlement(BUCKET_ID)` | Read bucket settlement | Anyone; read-only.<br>`src/ZZZMigration.sol:68` |
| `R` `claimablePrincipal(uint256)`<br>`0xd01fdf4e` view | `(uint256 id)` → `(uint256 ethAmount, uint256 zzzAmount)` | `claimablePrincipal(NFT_ID)` | Read claimable principal | Anyone; read-only.<br>`src/ZZZMigration.sol:284` |
| `R` `consolidationActive()`<br>`0xa171ba2a` view | `()` → `(bool)` | `consolidationActive()` | Read transient consolidation context | Anyone; read-only.<br>`src/ZZZMigration.sol:74` |
| `R` `consolidationCustodyHash(uint256)`<br>`0x37b0dd95` view | `(uint256 bucket)` → `(bytes32)` | `consolidationCustodyHash(BUCKET_ID)` | Read consolidation custody hash | Anyone; read-only.<br>`src/ZZZMigration.sol:157` |
| `R` `currentZZZ()`<br>`0x8f9e60ca` view | `()` → `(address)` | `currentZZZ()` | Read current zzz | Anyone; read-only.<br>`src/ZZZMigration.sol:58` |
| `R` `custodyEpoch(uint256)`<br>`0xc335fc00` view | `(uint256)` → `(uint64)` | `custodyEpoch(BUCKET_ID)` | Read custody epoch | Anyone; read-only.<br>`src/ZZZMigration.sol:70` |
| `R` `emergencyCustodyHash(uint256)`<br>`0x7b1c561a` view | `(uint256 bucket)` → `(bytes32)` | `emergencyCustodyHash(BUCKET_ID)` | Read emergency custody identity | Anyone; read-only.<br>`src/ZZZMigration.sol:154` |
| `R` `emergencyFingerprint()`<br>`0x4a0f2c44` view | `()` → `(bytes32 result)` | `emergencyFingerprint()` | Read emergency fingerprint | Only the actual Vault-owned Budget during a validated emergency context.<br>`src/ZZZMigration.sol:143` |
| `R` `emergencyRequest()`<br>`0x18ef3e12` view | `()` → `((uint256 bucket, bytes32 custodyHash, uint8 checks, int24 lower, int24 upper, bytes32 swapPool, bool zeroForOne, uint128 amountIn, uint128 minimumOut, uint128 minimumLiquidity, uint256 deadline, bytes32 reviewHash))` | `emergencyRequest()` | Read emergency request | Anyone; read-only.<br>`src/ZZZMigration.sol:150` |
| `R` `emergencyTarget()`<br>`0x7adb96c9` view | `()` → `(int24, int24)` | `emergencyTarget()` | Read emergency target | Anyone; read-only.<br>`src/ZZZMigration.sol:151` |
| `R` `exitMintedCount()`<br>`0xa7cd2cd1` view | `()` → `(uint256)` | `exitMintedCount()` | Read exit minted count | Anyone; read-only.<br>`src/ZZZMigration.sol:62` |
| `R` `exitPhase()`<br>`0xc66c0d03` view | `()` → `(uint8)` | `exitPhase()` | Read exit phase | Anyone; read-only.<br>`src/ZZZMigration.sol:60` |
| `R` `exitReviewHash()`<br>`0x6dd045a4` view | `()` → `(bytes32)` | `exitReviewHash()` | Read exit review hash | Anyone; read-only.<br>`src/ZZZMigration.sol:61` |
| `R` `outstandingCount()`<br>`0xddd1f8b8` pure | `()` → `(uint256)` | `outstandingCount()` | Read outstanding count | Anyone; read-only.<br>`src/ZZZMigration.sol:163` |
| `R` `parkingNonce(uint256)`<br>`0x16b56d71` view | `(uint256)` → `(uint64)` | `parkingNonce(BUCKET_ID)` | Read parking nonce | Anyone; read-only.<br>`src/ZZZMigration.sol:71` |
| `R` `principalOf(uint256)`<br>`0x908de6c2` view | `(uint256)` → `(uint256 ethAmount, uint256 zzzAmount, bool allocated, bool paid)` | `principalOf(NFT_ID)` | Read principal of | Anyone; read-only.<br>`src/ZZZMigration.sol:69` |
| `R` `remainingBuckets()`<br>`0x0086f638` view | `()` → `(uint256)` | `remainingBuckets()` | Read remaining buckets | Anyone; read-only.<br>`src/ZZZMigration.sol:64` |
| `R` `remainingETH()`<br>`0x2c7acf8c` view | `()` → `(uint256)` | `remainingETH()` | Read remaining eth | Anyone; read-only.<br>`src/ZZZMigration.sol:65` |
| `R` `remainingZZZ()`<br>`0x936eec58` view | `()` → `(uint256)` | `remainingZZZ()` | Read remaining zzz | Anyone; read-only.<br>`src/ZZZMigration.sol:66` |
| `R` `settlementBucketAt(uint256)`<br>`0x26e0e721` view | `(uint256 index)` → `(uint256)` | `settlementBucketAt(0)` | Read settlement bucket at | Anyone; read-only.<br>`src/ZZZMigration.sol:165` |
| `R` `settlementBucketCount()`<br>`0xa1bf0291` view | `()` → `(uint256)` | `settlementBucketCount()` | Read settlement bucket count | Anyone; read-only.<br>`src/ZZZMigration.sol:164` |
| `R` `validation()`<br>`0xae4b37e4` view | `()` → `(address)` | `validation()` | Read validation | Anyone; read-only.<br>`src/ZZZMigration.sol:72` |
| `R` `zzzCodeHash()`<br>`0xa84da5b1` view | `()` → `(bytes32)` | `zzzCodeHash()` | Read zzz code hash | Anyone; read-only.<br>`src/ZZZMigration.sol:59` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `payCurrentOwner(uint256)`<br>`0x46f9f278` nonpayable | `(uint256 id)` → `()` | `payCurrentOwner(NFT_ID)` | Pay authenticated current owner | Only this Migration contract calling itself from the bounded distribution path.<br>`src/ZZZMigration.sol:304` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address controller)` → `()` | `constructor(CONTROLLER_ADDRESS)` | Deploy bound implementation | Deployment only; binding/seal admission remains separate.<br>`ZZZModule`<br>`src/ZZZMigration.sol:89` |
| `M` `receive()`<br>`receive` payable | `()` → `()` | `receive() value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement | Only the fixed Vault.<br>`src/ZZZMigration.sol:92` |

### ZZZCanonicalHandoff

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `abort()`<br>`0x35a063b4` nonpayable | `()` → `()` | `abort()` | Abort canonical replacement | Selected source governance wallet directly, with the function's exact sealed/canonical phase and backing guards.<br>`governance nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:447` |
| `G` `commit()`<br>`0x3c7a3aff` nonpayable | `()` → `()` | `commit()` | Commit canonical replacement atomically | Selected source governance wallet directly, with the function's exact sealed/canonical phase and backing guards.<br>`governance nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:408` |
| `G` `finishAbort()`<br>`0xbec41192` nonpayable | `()` → `()` | `finishAbort()` | Finish fully funded abort | Selected source governance wallet directly, with the function's exact sealed/canonical phase and backing guards.<br>`governance nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:492` |
| `G` `freeze()`<br>`0x62a5af3b` nonpayable | `()` → `()` | `freeze()` | Freeze canonical ownership accounting | Selected source governance wallet directly, with the function's exact sealed/canonical phase and backing guards.<br>`governance nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:216` |
| `B` `prepareImport(address)`<br>`0xebf85929` nonpayable | `(address sourceController)` → `()` | `prepareImport(SOURCE_CONTROLLER_ADDRESS)` | Prepare successor import binding | That deployment’s bootstrap before sealing.<br>`nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:200` |
| `G` `recoverCancelledRoyalties(address,bytes32)`<br>`0x65650e07` nonpayable | `(address asset, bytes32 reviewHash)` → `(uint256 amount)` | `recoverCancelledRoyalties(ADMITTED_ROYALTY_ASSET, REVIEW_HASH)` | Recover cancelled royalty currency | Current governance of the verified active target only; sealed, unpaused, operating; cancelled source fully restored.<br>`nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:550` |

**User and public calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `P` `advanceCancelledRoyaltyReturn()`<br>`0x5e90f1a2` nonpayable | `()` → `()` | `advanceCancelledRoyaltyReturn()` | Advance verified return hop | Anyone; cancelled importer only after original source restoration.<br>`nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:526` |
| `P` `completeImport()`<br>`0x62aa4c1c` nonpayable | `()` → `()` | `completeImport()` | Complete authenticated row import | Permissionless after complete source-authenticated import.<br>`nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:349` |
| `P` `exportRows(uint8,uint256)`<br>`0xf1e4d8e7` nonpayable | `(uint8 slot, uint256 count)` → `()` | `exportRows(SLOT, 1)` | Export authenticated canonical rows | Permissionless in the export phase.<br>`nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:308` |
| `P` `fund(uint8,uint256)`<br>`0x42d4d4b8` nonpayable | `(uint8 slot, uint256 index)` → `()` | `fund(SLOT, 0)` | Transfer authenticated canonical backing | Permissionless in funding phase after completed import.<br>`nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:371` |
| `P` `importRows(uint8,bytes[])`<br>`0x92b01a2d` nonpayable | `(uint8 slot, bytes[] records)` → `()` | `importRows(SLOT, ["RECORDS"])` | Import authenticated canonical rows | Permissionless relay in importer phase.<br>`nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:330` |
| `P` `returnFunds(uint8,uint256)`<br>`0x8c8100aa` nonpayable | `(uint8 slot, uint256 index)` → `()` | `returnFunds(SLOT, 0)` | Restore selected source backing | Permissionless during source abort, exact funded/unreturned leg.<br>`nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:466` |
| `P` `settle(uint8)`<br>`0x28cc1b78` nonpayable | `(uint8 slot)` → `()` | `settle(SLOT)` | Settle next canonical step | Permissionless with the exact phase/cursor.<br>`nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:281` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `MAX_ROWS()`<br>`0xe67953ea` view | `()` → `(uint256)` | `MAX_ROWS()` | Read max rows | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:51` |
| `R` `SCHEMA()`<br>`0xb4a8b1b8` view | `()` → `(bytes32)` | `SCHEMA()` | Verify canonical V12 identity | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:52` |
| `R` `SLOTS()`<br>`0x9696ef66` view | `()` → `(uint256)` | `SLOTS()` | Read slots | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:50` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:75` |
| `R` `assetCount(uint256)`<br>`0xae5905f9` view | `(uint256)` → `(uint256)` | `assetCount(0)` | Read asset count | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:86` |
| `R` `cancelledRoyaltyReturnController()`<br>`0x7c57084b` view | `()` → `(address)` | `cancelledRoyaltyReturnController()` | Read verified return controller | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:509` |
| `R` `deploymentCommitment()`<br>`0x6b7ce48c` view | `()` → `(bytes32 result)` | `deploymentCommitment()` | Read deployment commitment | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:153` |
| `R` `destinationController()`<br>`0x6535313f` view | `()` → `(address)` | `destinationController()` | Read destination controller | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:81` |
| `R` `exportCursor(uint256)`<br>`0x5d5e5f73` view | `(uint256)` → `(uint256)` | `exportCursor(0)` | Read export cursor | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:87` |
| `R` `exportRoot(uint256)`<br>`0xdaa4b7ca` view | `(uint256)` → `(bytes32)` | `exportRoot(0)` | Read export root | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:89` |
| `R` `funded(uint8,uint256)`<br>`0x9a6662b4` view | `(uint8, uint256)` → `(bool)` | `funded(0, 0)` | Read funded | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:91` |
| `R` `handoffId()`<br>`0x63149158` view | `()` → `(bytes32)` | `handoffId()` | Read handoff id | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:82` |
| `R` `importComplete()`<br>`0x1329a88f` view | `()` → `(bool)` | `importComplete()` | Read import complete | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:84` |
| `R` `importCursor(uint256)`<br>`0x7375fe32` view | `(uint256)` → `(uint256)` | `importCursor(0)` | Read import cursor | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:88` |
| `R` `importRoot(uint256)`<br>`0xd0e5d153` view | `(uint256)` → `(bytes32)` | `importRoot(0)` | Read import root | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:90` |
| `R` `incomingFunded(uint8,uint256)`<br>`0x8f172623` view | `(uint8, uint256)` → `(bool)` | `incomingFunded(0, 0)` | Read incoming funded | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:92` |
| `R` `incomingSource()`<br>`0xdb9f259b` view | `()` → `(address)` | `incomingSource()` | Read incoming source | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:80` |
| `R` `moduleAt(uint8)`<br>`0x85cdfc5b` view | `(uint8 slot)` → `(address)` | `moduleAt(SLOT)` | Read module at | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:127` |
| `R` `phase()`<br>`0xb1c9fe6e` view | `()` → `(uint8)` | `phase()` | Read phase | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:78` |
| `R` `recordCount(uint256)`<br>`0xdbc9cc53` view | `(uint256)` → `(uint256)` | `recordCount(0)` | Read record count | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:85` |
| `R` `returned(uint8,uint256)`<br>`0xa4b539fd` view | `(uint8, uint256)` → `(bool)` | `returned(0, 0)` | Read returned | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:93` |
| `R` `settlementCursor()`<br>`0xeb82265e` view | `()` → `(uint8)` | `settlementCursor()` | Read settlement cursor | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:79` |
| `R` `stateRoot()`<br>`0x9588eca2` view | `()` → `(bytes32)` | `stateRoot()` | Read state root | Anyone; read-only.<br>`src/ZZZCanonicalHandoff.sol:83` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `acceptFunding(uint8,uint256)`<br>`0x4ca3e653` nonpayable | `(uint8 slot, uint256 index)` → `()` | `acceptFunding(SLOT, 0)` | Acknowledge authenticated funding | Only the authenticated source coordinator.<br>`nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:390` |
| `M` `activate()`<br>`0x0f15f4c0` nonpayable | `()` → `()` | `activate()` | Activate authenticated successor deployment | Only the authenticated source coordinator after its terminal retirement.<br>`nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:425` |
| `M` `bindFrozen(bytes32)`<br>`0x936bd8ef` nonpayable | `(bytes32 id)` → `()` | `bindFrozen(ID)` | Bind frozen source snapshot | Only the authenticated source coordinator.<br>`src/ZZZCanonicalHandoff.sol:291` |
| `M` `cancelImport()`<br>`0xd2693c45` nonpayable | `()` → `()` | `cancelImport()` | Cancel authenticated import | Only source coordinator in its abort phase.<br>`nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:454` |
| `M` `returnFunding(uint8,uint256)`<br>`0x539da71d` nonpayable | `(uint8 slot, uint256 index)` → `()` | `returnFunding(SLOT, 0)` | Return authenticated abort funding | Only authenticated source coordinator during abort.<br>`nonReentrant`<br>`src/ZZZCanonicalHandoff.sol:482` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address controller)` → `()` | `constructor(CONTROLLER_ADDRESS)` | Deploy bound implementation | Deployment only; required creator/controller/parent checks apply before this instance can be bound/sealed.<br>`src/ZZZCanonicalHandoff.sol:119` |


## NFTs, contributions and metadata

### ZZZNFT

**Setup and management**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `G` `addRoyaltyAsset(address)`<br>`0x1de17b5a` nonpayable | `(address token)` → `()` | `addRoyaltyAsset(ROYALTY_TOKEN_ADDRESS)` | Admit royalty payment currency | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration.<br>`onlyGovernance`<br>`src/ZZZNFT.sol:161` |
| `G` `increaseRoyaltyAssetCapacity(uint8,bytes32)`<br>`0xbab87a59` nonpayable | `(uint8 capacity, bytes32 reviewHash)` → `()` | `increaseRoyaltyAssetCapacity(32, CAPACITY_REVIEW_HASH)` | Increase reviewed currency capacity | Before sealing: bootstrap. After sealing: current governance; pre/post canConfigure checks.<br>`onlyGovernance`<br>`src/ZZZNFT.sol:102` |
| `B` `setBaseURI(string)`<br>`0x55f804b3` nonpayable | `(string baseURI)` → `()` | `setBaseURI(IPFS_BASE_URI)` | Bind permanent artwork base | Only the current bootstrap before sealing; unavailable after sealing. A distinct governance wallet is not the bootstrap. Additional guards: empty/unconfigured base and valid nonempty IPFS/Arweave root.<br>`onlyGovernance`<br>`src/ZZZNFT.sol:210` |
| `G` `setMintEnd(uint64)`<br>`0xd45e41d8` nonpayable | `(uint64 end)` → `()` | `setMintEnd(OFFICIAL_MINT_END_UNIX_SECONDS)` | Set official sale end | Before sealing: bootstrap. After sealing: current governance; pre/post canConfigure checks.<br>`onlyGovernance`<br>`src/ZZZNFT.sol:97` |
| `G` `setMintPaused(bool)`<br>`0xb6935501` nonpayable | `(bool state)` → `()` | `setMintPaused(true)` | Pause or resume minting | Before sealing: only the current bootstrap address, not a distinct governance wallet. After sealing: only current governance with canonicalState=0 and no preparation. No waiting period; ordinary pause alone does not block configuration.<br>`onlyGovernance`<br>`src/ZZZNFT.sol:90` |
| `B` `setSeaDropMint(address)`<br>`0xd9ceb934` nonpayable | `(address helper)` → `()` | `setSeaDropMint(REVIEWED_MINT_HELPER_ADDRESS)` | Bind reviewed mint helper | Bootstrap only before sealing; empty NFT/helper required. The governance address alone is not the bootstrap.<br>`onlyGovernance`<br>`src/base/ZZZSeaDropToken.sol:25` |
| `G` `updateAllowList(address,(bytes32,string[],string))`<br>`0x3680620d` nonpayable | `(address, (bytes32 merkleRoot, string[] publicKeyURIs, string allowListURI))` → `()` | `updateAllowList(FIXED_SEADROP_ADDRESS, ["REVIEWED_TEAM_ALLOWLIST_ROOT", ["REVIEWED_PUBLIC_KEY_URI"], "SOURCE_BOUND_PROOF_MANIFEST_URI"])` | Synchronize reviewed proof root | Governance only after seal; bootstrap before seal. Operating/canonical/terminal-exit guards apply.<br>`src/base/ZZZSeaDropToken.sol:58` |
| `G` `updateAllowedFeeRecipient(address,address,bool)`<br>`0x48a4c101` nonpayable | `(address, address, bool)` → `()` | `updateAllowedFeeRecipient(FIXED_SEADROP_ADDRESS, REVIEWED_PLATFORM_FEE_RECIPIENT_ADDRESS, true)` | Admit reviewed platform recipient | Governance only after seal; bootstrap before seal. Operating/canonical/terminal-exit guards apply.<br>`src/base/ZZZSeaDropToken.sol:67` |
| `G` `updateCreatorPayoutAddress(address,address)`<br>`0x66251b69` nonpayable | `(address, address)` → `()` | `updateCreatorPayoutAddress(FIXED_SEADROP_ADDRESS, ACCEPTED_PRIMARY_MINT_RECIPIENT_ADDRESS)` | Synchronize accepted mint payee | Governance only after seal; bootstrap before seal. Operating/canonical/terminal-exit guards apply.<br>`src/base/ZZZSeaDropToken.sol:64` |
| `G` `updateDropURI(address,string)`<br>`0x7a05bc82` nonpayable | `(address, string)` → `()` | `updateDropURI(FIXED_SEADROP_ADDRESS, REVIEWED_DROP_URI)` | Emit reviewed drop URI | Governance only after seal; bootstrap before seal. Operating/canonical/terminal-exit guards apply.<br>`src/base/ZZZSeaDropToken.sol:61` |
| `G` `updatePayer(address,address,bool)`<br>`0xcb743ba8` nonpayable | `(address, address, bool)` → `()` | `updatePayer(FIXED_SEADROP_ADDRESS, REVIEWED_THIRD_PARTY_PAYER_ADDRESS, true)` | Admit reviewed third-party payer | Governance only after seal; bootstrap before seal. Operating/canonical/terminal-exit guards apply.<br>`src/base/ZZZSeaDropToken.sol:70` |
| `G` `updatePublicDrop(address,(uint80,uint48,uint48,uint16,uint16,bool))`<br>`0x1b73593c` nonpayable | `(address, (uint80 mintPrice, uint48 startTime, uint48 endTime, uint16 maxTotalMintableByWallet, uint16 feeBps, bool restrictFeeRecipients))` → `()` | `updatePublicDrop(FIXED_SEADROP_ADDRESS, ["REVIEWED_MINT_PRICE_WEI", "PUBLIC_START_UNIX", "PUBLIC_END_UNIX", "PUBLIC_LIFETIME_WALLET_LIMIT", "REVIEWED_PRIMARY_FEE_BPS", true])` | Synchronize public mint terms | Governance only after seal; bootstrap before seal. Operating/canonical/terminal-exit guards apply.<br>`src/base/ZZZSeaDropToken.sol:55` |

**User and public calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `H` `approve(address,uint256)`<br>`0x095ea7b3` nonpayable | `(address to, uint256 tokenId)` → `()` | `approve(TO_ADDRESS, NFT_ID)` | Approve one NFT transfer | NFT owner or owner-approved transfer operator.<br>`node_modules/@openzeppelin/contracts/token/ERC721/ERC721.sol:93` |
| `P` `refreshMetadata(uint256)`<br>`0xd95ba42f` nonpayable | `(uint256 id)` → `()` | `refreshMetadata(NFT_ID)` | Refresh one NFT metadata | Anyone; no NFT ownership required.<br>`src/ZZZNFT.sol:193` |
| `P` `refreshMetadataRange(uint256,uint256)`<br>`0x96f817b4` nonpayable | `(uint256 firstOrdinal, uint256 lastOrdinal)` → `()` | `refreshMetadataRange(1, LAST_ORDINAL)` | Refresh bounded metadata range | Anyone.<br>`src/ZZZNFT.sol:197` |
| `H` `safeTransferFrom(address,address,uint256)`<br>`0x42842e0e` nonpayable | `(address from, address to, uint256 tokenId)` → `()` | `safeTransferFrom(FROM_ADDRESS, TO_ADDRESS, NFT_ID)` | Safely transfer NFT ownership | Owner, token-approved address or approved-for-all operator; canonical accounting must be operating.<br>`node_modules/@openzeppelin/contracts/token/ERC721/ERC721.sol:128` |
| `H` `safeTransferFrom(address,address,uint256,bytes)`<br>`0xb88d4fde` nonpayable | `(address from, address to, uint256 tokenId, bytes data)` → `()` | `safeTransferFrom(FROM_ADDRESS, TO_ADDRESS, NFT_ID, 0x)` | Safely transfer NFT ownership | Owner, token-approved address or approved-for-all operator; canonical accounting must be operating.<br>`canonicalAccounting`<br>`src/ZZZNFT.sol:220` |
| `H` `setApprovalForAll(address,bool)`<br>`0xa22cb465` nonpayable | `(address operator, bool approved)` → `()` | `setApprovalForAll(OPERATOR_ADDRESS, false)` | Set NFT operator approval | NFT owner acting for own holdings.<br>`node_modules/@openzeppelin/contracts/token/ERC721/ERC721.sol:105` |
| `H` `transferFrom(address,address,uint256)`<br>`0x23b872dd` nonpayable | `(address from, address to, uint256 tokenId)` → `()` | `transferFrom(FROM_ADDRESS, TO_ADDRESS, NFT_ID)` | Transfer NFT ownership | Owner, token-approved address or approved-for-all operator; canonical accounting must be operating.<br>`canonicalAccounting`<br>`src/ZZZNFT.sol:217` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `MAX_METADATA_REFRESH_BATCH()`<br>`0xa165db15` view | `()` → `(uint256)` | `MAX_METADATA_REFRESH_BATCH()` | Read max metadata refresh batch | Anyone; read-only.<br>`src/ZZZNFT.sol:28` |
| `R` `MAX_SUPPLY()`<br>`0x32cb6b0c` view | `()` → `(uint256)` | `MAX_SUPPLY()` | Read max supply | Anyone; read-only.<br>`src/ZZZNFT.sol:27` |
| `R` `MINT_ARTWORK_PROFILE()`<br>`0xb2351c59` view | `()` → `(uint8)` | `MINT_ARTWORK_PROFILE()` | Read fixed mint profile | Public read.<br>`src/ZZZNFT.sol:29` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `artworkAtOrdinal(uint256)`<br>`0xe55ed044` pure | `(uint256 ordinal)` → `(uint8 rarity, uint8 palette, uint8 pattern, uint8 color)` | `artworkAtOrdinal(1)` | Preview fixed ordinal traits | Public read.<br>`src/ZZZNFT.sol:62` |
| `R` `artworkBaseURI()`<br>`0x8cf6392c` view | `()` → `(string)` | `artworkBaseURI()` | Read artwork base uri | Anyone; read-only.<br>`src/ZZZNFT.sol:207` |
| `R` `artworkOrderHash()`<br>`0xb117dd2e` pure | `()` → `(bytes32)` | `artworkOrderHash()` | Check immutable artwork order | Public read.<br>`src/ZZZNFT.sol:57` |
| `R` `balanceOf(address)`<br>`0x70a08231` view | `(address owner)` → `(uint256)` | `balanceOf(OWNER_ADDRESS)` | Read balance of | Anyone; read-only.<br>`node_modules/@openzeppelin/contracts/token/ERC721/ERC721.sol:53` |
| `R` `baseURI()`<br>`0x6c0360eb` view | `()` → `(string)` | `baseURI()` | Read prepared artwork root | Anyone; read-only.<br>`src/base/ZZZSeaDropToken.sol:82` |
| `R` `canonicalModule()`<br>`0x05819b68` view | `()` → `(address)` | `canonicalModule()` | Read canonical module | Anyone; read-only.<br>`src/ZZZNFT.sol:233` |
| `R` `canonicalSuccessor()`<br>`0xe3769c61` view | `()` → `(address controller, address replacementNFT)` | `canonicalSuccessor()` | Read canonical successor | Anyone; read-only.<br>`src/ZZZNFT.sol:251` |
| `R` `claimRouter()`<br>`0xbc1bc485` view | `()` → `(address)` | `claimRouter()` | Read claim router | Anyone; read-only.<br>`src/ZZZNFT.sol:25` |
| `R` `colorOf(uint256)`<br>`0x23994729` view | `(uint256 id)` → `(uint8)` | `colorOf(NFT_ID)` | Read primary color index | Anyone; read-only.<br>`src/ZZZNFT.sol:74` |
| `R` `currentLPValue(uint256)`<br>`0x4ccc76d9` view | `(uint256 id)` → `(bool available, uint256 valueUSD)` | `currentLPValue(NFT_ID)` | Read current lpvalue | Anyone; read-only.<br>`src/ZZZNFT.sol:177` |
| `R` `evolution(uint256)`<br>`0x81462350` view | `(uint256 id)` → `(bool available, uint8 stage)` | `evolution(NFT_ID)` | Read evolution | Anyone; read-only.<br>`src/ZZZNFT.sol:182` |
| `R` `getApproved(uint256)`<br>`0x081812fc` view | `(uint256 tokenId)` → `(address)` | `getApproved(NFT_ID)` | Read get approved | Anyone; read-only.<br>`node_modules/@openzeppelin/contracts/token/ERC721/ERC721.sol:98` |
| `R` `getMintStats(address)`<br>`0x840e15d4` view | `(address minter)` → `(uint256, uint256, uint256)` | `getMintStats(ORIGINAL_MINT_RECIPIENT_ADDRESS)` | Read original issuance counts | Anyone; read-only.<br>`src/base/ZZZSeaDropToken.sol:33` |
| `R` `isApprovedForAll(address,address)`<br>`0xe985e9c5` view | `(address owner, address operator)` → `(bool)` | `isApprovedForAll(OWNER_ADDRESS, OPERATOR_ADDRESS)` | Read is approved for all | Anyone; read-only.<br>`node_modules/@openzeppelin/contracts/token/ERC721/ERC721.sol:110` |
| `R` `maxSupply()`<br>`0xd5abeb01` pure | `()` → `(uint256)` | `maxSupply()` | Read fixed supply ceiling | Anyone; read-only.<br>`src/base/ZZZSeaDropToken.sol:80` |
| `R` `metadataRenderer()`<br>`0x70319970` view | `()` → `(address)` | `metadataRenderer()` | Read metadata renderer | Anyone; read-only.<br>`src/ZZZNFT.sol:26` |
| `R` `mintOrdinalOf(uint256)`<br>`0xaa439cf7` view | `(uint256)` → `(uint256)` | `mintOrdinalOf(NFT_ID)` | Read mint ordinal of | Anyone; read-only.<br>`src/ZZZNFT.sol:31` |
| `R` `mintPaused()`<br>`0x7e4831d3` view | `()` → `(bool)` | `mintPaused()` | Read mint paused | Anyone; read-only.<br>`src/ZZZNFT.sol:36` |
| `R` `mintStageOf(uint256)`<br>`0xcba76a1c` view | `(uint256 id)` → `(uint8)` | `mintStageOf(NFT_ID)` | Read original issuance stage | Anyone; read-only.<br>`src/ZZZNFT.sol:126` |
| `R` `mintedCount()`<br>`0xcf721b15` view | `()` → `(uint256)` | `mintedCount()` | Read minted count | Anyone; read-only.<br>`src/ZZZNFT.sol:30` |
| `R` `name()`<br>`0x06fdde03` view | `()` → `(string)` | `name()` | Read name | Anyone; read-only.<br>`node_modules/@openzeppelin/contracts/token/ERC721/ERC721.sol:66` |
| `R` `originalMintRecipient(uint256)`<br>`0x6f8a1e58` view | `(uint256)` → `(address)` | `originalMintRecipient(NFT_ID)` | Read original mint recipient | Anyone; read-only.<br>`src/ZZZNFT.sol:33` |
| `R` `ownerOf(uint256)`<br>`0x6352211e` view | `(uint256 tokenId)` → `(address)` | `ownerOf(NFT_ID)` | Read current NFT owner | Anyone; read-only.<br>`node_modules/@openzeppelin/contracts/token/ERC721/ERC721.sol:61` |
| `R` `paletteOf(uint256)`<br>`0x1497faa4` view | `(uint256 id)` → `(uint8)` | `paletteOf(NFT_ID)` | Read fixed palette index | Anyone; read-only.<br>`src/ZZZNFT.sol:72` |
| `R` `patternOf(uint256)`<br>`0x959e6b7a` view | `(uint256 id)` → `(uint8)` | `patternOf(NFT_ID)` | Read fixed pattern index | Anyone; read-only.<br>`src/ZZZNFT.sol:73` |
| `R` `rarityOf(uint256)`<br>`0xdd3b5f9a` view | `(uint256 id)` → `(uint8)` | `rarityOf(NFT_ID)` | Read assigned rarity index | Anyone; read-only.<br>`src/ZZZNFT.sol:71` |
| `R` `royaltyInfo(uint256,uint256)`<br>`0x2a55205a` view | `(uint256, uint256 salePrice)` → `(address receiver, uint256 royaltyAmount)` | `royaltyInfo(NFT_ID, 1000000000000000000)` | Read requested royalty payment | Anyone; read-only.<br>`src/ZZZNFT.sol:165` |
| `R` `royaltyRewards()`<br>`0x338ca652` view | `()` → `(address)` | `royaltyRewards()` | Read royalty rewards | Anyone; read-only.<br>`src/ZZZNFT.sol:24` |
| `R` `seaDropMint()`<br>`0xbdb624b9` view | `()` → `(address)` | `seaDropMint()` | Read fixed mint helper | Anyone; read-only.<br>`src/base/ZZZSeaDropToken.sol:17` |
| `R` `seaDropMintRecipient(bytes32)`<br>`0x03e2d2fd` view | `(bytes32 review)` → `(address)` | `seaDropMintRecipient(ACTIVE_BATCH_FINGERPRINT)` | Read in-flight mint beneficiary | Only fixed VaultCanonical; guarded read inside the same active NFT callback.<br>`src/base/ZZZSeaDropToken.sol:38` |
| `R` `setMaxSupply(uint256)`<br>`0x6f8b44b0` pure | `(uint256)` → `()` | `setMaxSupply(1000)` | Reject supply changes | Anyone; pure compatibility entry point that ALWAYS reverts. No transaction or configuration action is available.<br>`src/base/ZZZSeaDropToken.sol:81` |
| `R` `supportsInterface(bytes4)`<br>`0x01ffc9a7` view | `(bytes4 interfaceId)` → `(bool)` | `supportsInterface(0x2a55205a)` | Read supports interface | Anyone; read-only.<br>`src/ZZZNFT.sol:170` |
| `R` `symbol()`<br>`0x95d89b41` view | `()` → `(string)` | `symbol()` | Read symbol | Anyone; read-only.<br>`node_modules/@openzeppelin/contracts/token/ERC721/ERC721.sol:71` |
| `R` `tokenAtOrdinal(uint256)`<br>`0x64d406ce` view | `(uint256)` → `(uint256)` | `tokenAtOrdinal(1)` | Read token at ordinal | Anyone; read-only.<br>`src/ZZZNFT.sol:32` |
| `R` `tokenURI(uint256)`<br>`0xc87b56dd` view | `(uint256 id)` → `(string)` | `tokenURI(NFT_ID)` | Read token uri | Anyone; read-only.<br>`src/ZZZNFT.sol:187` |
| `R` `traitsReady(uint256)`<br>`0x87b96e43` view | `(uint256 id)` → `(bool)` | `traitsReady(NFT_ID)` | Check artwork assignment | Anyone; read-only.<br>`src/ZZZNFT.sol:70` |
| `R` `updateAllowedSeaDrop(address[])`<br>`0x60c308b6` pure | `(address[])` → `()` | `updateAllowedSeaDrop(["FIXED_SEADROP_ADDRESS"])` | Reject singleton rotation | Anyone; pure compatibility entry point that ALWAYS reverts. No transaction or configuration action is available.<br>`src/base/ZZZSeaDropToken.sol:52` |
| `R` `updateSignedMintValidationParams(address,address,(uint80,uint24,uint40,uint40,uint40,uint16,uint16))`<br>`0x511aa644` pure | `(address, address, (uint80 minMintPrice, uint24 maxMaxTotalMintableByWallet, uint40 minStartTime, uint40 maxEndTime, uint40 maxMaxTokenSupplyForStage, uint16 minFeeBps, uint16 maxFeeBps))` → `()` | `updateSignedMintValidationParams(FIXED_SEADROP_ADDRESS, UNSUPPORTED_SIGNER_ADDRESS, ["UNSUPPORTED_MIN_MINT_WEI", "UNSUPPORTED_WALLET_LIMIT", "UNSUPPORTED_MIN_START_UNIX", "UNSUPPORTED_MAX_END_UNIX", "UNSUPPORTED_STAGE_SUPPLY", "UNSUPPORTED_MIN_FEE_BPS", "UNSUPPORTED_MAX_FEE_BPS"])` | Reject signed mint configuration | Anyone; pure compatibility entry point that ALWAYS reverts. No transaction or configuration action is available.<br>`src/base/ZZZSeaDropToken.sol:77` |
| `R` `updateTokenGatedDrop(address,address,(uint80,uint16,uint48,uint48,uint8,uint32,uint16,bool))`<br>`0x7bc2be76` pure | `(address, address, (uint80 mintPrice, uint16 maxTotalMintableByWallet, uint48 startTime, uint48 endTime, uint8 dropStageIndex, uint32 maxTokenSupplyForStage, uint16 feeBps, bool restrictFeeRecipients))` → `()` | `updateTokenGatedDrop(FIXED_SEADROP_ADDRESS, UNSUPPORTED_GATING_TOKEN_ADDRESS, ["UNSUPPORTED_MINT_PRICE_WEI", "UNSUPPORTED_WALLET_LIMIT", "UNSUPPORTED_START_UNIX", "UNSUPPORTED_END_UNIX", "UNSUPPORTED_STAGE_INDEX", "UNSUPPORTED_STAGE_SUPPLY", "UNSUPPORTED_FEE_BPS", true])` | Reject token-gated mint configuration | Anyone; pure compatibility entry point that ALWAYS reverts. No transaction or configuration action is available.<br>`src/base/ZZZSeaDropToken.sol:74` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `canonicalRetire()`<br>`0x5a55af53` nonpayable | `()` → `()` | `canonicalRetire()` | Retire source NFT authority | Bound canonical handoff only, canonical state 3.<br>`onlyHandoff`<br>`src/ZZZNFT.sol:256` |
| `M` `canonicalWriteHeader(uint256)`<br>`0xbd99a332` nonpayable | `(uint256 count)` → `()` | `canonicalWriteHeader(MINTED_COUNT)` | Restore total minted count | Only the NFT canonical companion during import.<br>`onlyCanonicalWriter`<br>`src/ZZZNFT.sol:238` |
| `M` `canonicalWriteRecord(uint256,(uint256,address,address,uint8))`<br>`0xa9246bab` nonpayable | `(uint256 row, (uint256 id, address owner, address originalRecipient, uint8 mintStage) value)` → `()` | `canonicalWriteRecord(ORDINAL, ["NFT_ID", "CURRENT_OWNER", "ORIGINAL_MINT_RECIPIENT", "MINT_STAGE"])` | Restore ownership and mint identity | Only the NFT canonical companion during import.<br>`onlyCanonicalWriter`<br>`src/ZZZNFT.sol:242` |
| `M` `mint(address,uint256)`<br>`0x40c10f19` nonpayable | `(address to, uint256 id)` → `()` | `mint(TO_ADDRESS, NFT_ID)` | Mint unbound fixture only | Bound Vault module only and no SeaDrop helper; not the production/OpenSea primary mint path.<br>`onlyModule operating principalOperating nonReentrant`<br>`src/ZZZNFT.sol:106` |
| `M` `mintSeaDrop(address,uint256)`<br>`0x64869dad` payable | `(address minter, uint256 quantity)` → `()` | `mintSeaDrop(ORIGINAL_MINT_RECIPIENT_ADDRESS, 1) value=0 wei` | Receive authenticated SeaDrop mint | Fixed reviewed SeaDrop through the bound helper only; sealed/live/operating/nonterminal and nonReentrant.<br>`live operating principalOperating nonReentrant`<br>`src/ZZZNFT.sol:114` |
| `M` `notifyContribution(uint256)`<br>`0x4eb57e5f` nonpayable | `(uint256 id)` → `()` | `notifyContribution(NFT_ID)` | Register successful contribution rights | Bound Vault only; internal contribution completion endpoint.<br>`onlyModule operating`<br>`src/ZZZNFT.sol:154` |
| `M` `policyMetadataChanged()`<br>`0xa08db682` nonpayable | `()` → `()` | `policyMetadataChanged()` | Announce changed display policy | Only the bound ProtocolPolicy, Access controller or fixed Migration module. Not a governance EOA call; permissionless refreshMetadata/refreshMetadataRange remain separate.<br>`src/ZZZNFT.sol:82` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,string,address)`<br>`constructor` nonpayable | `(address controller, string baseURI, address renderer)` → `()` | `constructor(CONTROLLER_ADDRESS, IPFS_BASE_URI, PREDEPLOYED_METADATA_RENDERER_ADDRESS)` | Deploy fixed NFT collection | Deployment only; reviewed matching controller/factory and renderer required.<br>`ERC721 ZZZSeaDropToken`<br>`src/ZZZNFT.sol:44` |

### ZZZActivationEntry

**User and public calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `H` `executeReviewed((uint256,bytes32,address,uint256,uint128,uint256,bool),uint16,bytes32)`<br>`0x6169e438` payable | `((uint256 nftId, bytes32 poolId, address sourceAsset, uint256 amountIn, uint128 minimumLiquidity, uint256 deadline, bool increase) request, uint16 maximumLossBps, bytes32 expectedContributionPolicy)` → `()` | `executeReviewed(["NFT_ID", "POOL_ID", "0x0000000000000000000000000000000000000000", "ETH_INPUT_WEI", "MINIMUM_LIQUIDITY", "UNIX_DEADLINE", false], 300, EXPECTED_CONTRIBUTION_POLICY) value=ETH_INPUT_WEI wei` | Activate or grow attached LP | Current NFT owner only, sealed/live/operating and nonReentrant. Exact source policy, dual-price context and fixed Vault call must validate; NFT operator approval is not funding authority.<br>`live operating principalOperating nonReentrant`<br>`src/ZZZActivationEntry.sol:98` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `ENTRY_ROUTING_VERSION()`<br>`0xde05d684` view | `()` → `(uint256)` | `ENTRY_ROUTING_VERSION()` | Read entry routing version | Anyone; read-only.<br>`src/ZZZActivationEntry.sol:23` |
| `R` `REVIEW_POLICY_VERSION()`<br>`0x96b09228` view | `()` → `(uint256)` | `REVIEW_POLICY_VERSION()` | Read review policy version | Anyone; read-only.<br>`src/ZZZActivationEntry.sol:25` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `activationAssets()`<br>`0x5b703199` view | `()` → `(address)` | `activationAssets()` | Read activation assets | Anyone; read-only.<br>`src/ZZZActivationEntry.sol:27` |
| `R` `pricingContext(uint256,bytes32,uint256,uint256)`<br>`0x265ac85d` view | `(uint256 id, bytes32 pool, uint256 packed, uint256 gross)` → `(bool)` | `pricingContext(NFT_ID, POOL_ID, PACKED, GROSS)` | Read pricing context | Current Oracle-created ContributionPricing only; internal view endpoint.<br>`src/ZZZActivationEntry.sol:88` |
| `R` `registry()`<br>`0x7b103999` view | `()` → `(address)` | `registry()` | Read registry | Anyone; read-only.<br>`src/ZZZActivationEntry.sol:26` |
| `R` `sourceValue(bytes32,uint256,uint256)`<br>`0x7c986ced` view | `(bytes32 poolId, uint256 amount0, uint256 amount1)` → `(uint256)` | `sourceValue(POOL_ID, AMOUNT0, AMOUNT1)` | Read source value | Fixed Registry only; internal view endpoint.<br>`src/ZZZActivationEntry.sol:75` |
| `R` `validateOwner(uint256,bytes32)`<br>`0x299045a8` view | `(uint256 id, bytes32 vaultCallHash)` → `()` | `validateOwner(NFT_ID, VAULT_CALL_HASH)` | Read validate owner | Bound current Vault only; internal view endpoint.<br>`src/ZZZActivationEntry.sol:68` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address,address)`<br>`constructor` nonpayable | `(address controller, address poolRegistry, address assets)` → `()` | `constructor(CONTROLLER_ADDRESS, POOL_REGISTRY_ADDRESS, ASSETS_ADDRESS)` | Deploy bound implementation | Fixed Registry constructor only; no arbitrary child replacement.<br>`ZZZModule`<br>`src/ZZZActivationEntry.sol:51` |

### ZZZNFTMetadata

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `METADATA_LIFECYCLE_VERSION()`<br>`0x2c143659` view | `()` → `(uint256)` | `METADATA_LIFECYCLE_VERSION()` | Read metadata capability | Anyone; read-only.<br>`src/ZZZNFTMetadata.sol:47` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/ZZZNFTMetadata.sol:46` |
| `R` `artworkItem(uint8,uint256)`<br>`0x509e415e` pure | `(uint8 rarity, uint256 item)` → `(uint8 palette, uint8 pattern, uint8 color)` | `artworkItem(RARITY, 0)` | Read artwork item | Anyone; pure lookup.<br>`src/ZZZNFTMetadata.sol:73` |
| `R` `currentValue(uint256)`<br>`0x2367ce52` view | `(uint256 id)` → `(uint256 valueUSD)` | `currentValue(NFT_ID)` | Read current value | Anyone; read-only.<br>`src/ZZZNFTMetadata.sol:80` |
| `R` `evolutionOf(uint256)`<br>`0x09a83eef` view | `(uint256 id)` → `(bool available, uint8 stage)` | `evolutionOf(NFT_ID)` | Read canonical artwork stage | Anyone; read-only.<br>`src/ZZZNFTMetadata.sol:110` |
| `R` `markedValue(uint256)`<br>`0xe103002e` view | `(uint256 id)` → `(bool available, uint256 valueUSD)` | `markedValue(NFT_ID)` | Read marked NFT liquidity | Anyone; read-only.<br>`src/ZZZNFTMetadata.sol:104` |
| `R` `metadataLifecycleFingerprint(uint256)`<br>`0x23598800` view | `(uint256 id)` → `(bytes32)` | `metadataLifecycleFingerprint(ACTUAL_NFT_ID)` | Read lifecycle change hash | Anyone; requires an existing NFT and correctly bound fixed lifecycle companion.<br>`src/ZZZNFTMetadata.sol:139` |
| `R` `render((uint256,uint8,uint8,uint8,uint8,bool,bool,uint256,uint8,string))`<br>`0x87fa0d74` pure | `((uint256 id, uint8 rarity, uint8 palette, uint8 pattern, uint8 stage, bool traitsReady, bool valuationAvailable, uint256 valueUSD, uint8 royaltyWeight, string baseURI) input)` → `(string)` | `render(["ID", "RARITY", "PALETTE", "PATTERN", "STAGE", "TRAITS_READY", "VALUATION_AVAILABLE", "VALUE_USD", "ROYALTY_WEIGHT", "IPFS_BASE_URI"])` | Read render | Anyone; pure helper, not a canonical state assertion.<br>`src/ZZZNFTMetadata.sol:213` |
| `R` `tokenMetadata(uint256)`<br>`0x6914db60` view | `(uint256 id)` → `(string)` | `tokenMetadata(NFT_ID)` | Read canonical NFT metadata | Anyone; read-only.<br>`src/ZZZNFTMetadata.sol:120` |
| `R` `validateBaseURI(string)`<br>`0x16ec3b94` pure | `(string uri)` → `()` | `validateBaseURI(REVIEWED_ARTWORK_ROOT_URI)` | Validate artwork root syntax | Anyone; pure read that can revert.<br>`src/ZZZNFTMetadata.sol:61` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address controller)` → `()` | `constructor(CONTROLLER_ADDRESS)` | Deploy bound implementation | Deployment only; pass this reviewed instance to the NFT constructor. No later renderer setter.<br>`src/ZZZNFTMetadata.sol:58` |


## Bound modules, helpers and factories

### ZZZContributionPricing

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `ENTRY_REVIEW_VERSION()`<br>`0x49de0529` view | `()` → `(uint256)` | `ENTRY_REVIEW_VERSION()` | Read entry review version | Anyone; read-only.<br>`src/ZZZContributionPricing.sol:33` |
| `R` `EXECUTION_PRICE_VERSION()`<br>`0x6c52d989` view | `()` → `(uint256)` | `EXECUTION_PRICE_VERSION()` | Read execution pricing version | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZContributionPricing.sol:35` |
| `R` `RESIDUAL_REINVEST_VERSION()`<br>`0x168da54f` view | `()` → `(uint256)` | `RESIDUAL_REINVEST_VERSION()` | Read residual reinvest capability | Anyone; read-only.<br>`src/ZZZContributionPricing.sol:34` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/ZZZContributionPricing.sol:36` |
| `R` `active()`<br>`0x02fb0c5e` view | `()` → `(bool)` | `active()` | Read active | Anyone; read-only.<br>`src/ZZZContributionPricing.sol:87` |
| `R` `assertDeployed(uint256,uint16)`<br>`0x80f15474` view | `(uint256 bucket, uint16 maxIdleBps)` → `()` | `assertDeployed(BUCKET_ID, MAX_IDLE_BPS)` | Read assert deployed | Actual current Vault MigrationBudget only; read-only integration helper, not a human-callable management operation.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:106` |
| `R` `assertPortfolioUtilization(uint256,uint256,uint256,uint256,uint256)`<br>`0xd7e97f8d` view | `(uint256 bucket, uint256 price0, uint256 price1, uint256 scale0, uint256 scale1)` → `()` | `assertPortfolioUtilization(BUCKET_ID, PRICE0, PRICE1, SCALE0, SCALE1)` | Read assert portfolio utilization | Only actual current Vault Budget; stateless read.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:173` |
| `R` `checkMaintenance(uint256,uint256,uint256,uint256,uint256,uint256,uint16,uint16,bytes32)`<br>`0xd79092e6` view | `(uint256 bucket, uint256 beforeValue, uint256 price0, uint256 price1, uint256 scale0, uint256 scale1, uint16 lossBps, uint16 maxIdleBps, bytes32 expectedMaintenancePolicy)` → `(uint256 deployed, uint256 idle, bytes32 poolId)` | `checkMaintenance(BUCKET_ID, BEFORE_VALUE, PRICE0, PRICE1, SCALE0, SCALE1, LOSS_BPS, MAX_IDLE_BPS, EXPECTED_MAINTENANCE_POLICY)` | Read check maintenance | Actual current Vault MigrationBudget only; read-only integration helper, not a human-callable management operation.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:114` |
| `R` `compoundReady(uint256)`<br>`0x589f63d4` view | `(uint256 bucket)` → `(bool)` | `compoundReady(BUCKET_ID)` | Read compound ready | Actual Vault-owned Budget only; stateless read.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:120` |
| `R` `entryIdleLimit(uint256)`<br>`0x8579360a` view | `(uint256 bucket)` → `(uint16)` | `entryIdleLimit(BUCKET_ID)` | Read entry idle limit | Actual current Vault MigrationBudget only; read-only integration helper, not a human-callable management operation.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:102` |
| `R` `historicalValue(uint256)`<br>`0xb9216e7b` view | `(uint256 bucket)` → `(uint256 value)` | `historicalValue(BUCKET_ID)` | Read zero compatibility sentinel | Anyone; read-only.<br>`src/ZZZContributionPricing.sol:366` |
| `R` `idleValue(uint256)`<br>`0x5152ce47` view | `(uint256 bucket)` → `(uint256)` | `idleValue(BUCKET_ID)` | Read idle value | Actual current Vault MigrationBudget only; read-only integration helper, not a human-callable management operation.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:346` |
| `R` `nav(uint256)`<br>`0x1caa4ef8` view | `(uint256 bucket)` → `(uint256 deployed, uint256 idle)` | `nav(BUCKET_ID)` | Read nav | Anyone; read-only.<br>`src/ZZZContributionPricing.sol:336` |
| `R` `oracle()`<br>`0x7dc0d1d0` view | `()` → `(address)` | `oracle()` | Read oracle | Anyone; read-only.<br>`src/ZZZContributionPricing.sol:37` |
| `R` `validateRebalance(uint256,uint128,bool,uint8)`<br>`0xfb657a8e` view | `(uint256 bucket, uint128 minimumLiquidity, bool emergency, uint8 checks)` → `()` | `validateRebalance(BUCKET_ID, MINIMUM_LIQUIDITY, EMERGENCY_ACTIVE, RETAINED_CHECKS)` | Validate public rebalance timing | Only fixed Vault-owned Budget; read-only.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:90` |
| `R` `validateResidualClose(uint256,bool)`<br>`0x11263485` view | `(uint256 bucket, bool busy)` → `()` | `validateResidualClose(BUCKET_ID, BUDGET_BUSY)` | Validate raw residual closure | Only fixed Vault-owned Budget; read-only.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:96` |
| `R` `valueBucket(uint256,uint256,uint256)`<br>`0xa426e13d` view | `(uint256 bucket, uint256 amount0, uint256 amount1)` → `(uint256)` | `valueBucket(BUCKET_ID, AMOUNT0, AMOUNT1)` | Read value bucket | Anyone; read-only.<br>`src/ZZZContributionPricing.sol:326` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `begin(uint256,uint256,uint256,uint256,uint32)`<br>`0xb43bfc27` nonpayable | `(uint256 nft, uint256 bucket, uint256 packed, uint256 inputUSD, uint32 limits)` → `()` | `begin(NFT_ID, BUCKET_ID, PACKED, INPUT_USD, LIMITS)` | Begin contribution pricing | Only the Vault migrationBudget companion; sealed, active, unpaused canonical state.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:290` |
| `M` `beginEntryReviewed(uint256,bytes32,address,uint256,uint16,bytes32)`<br>`0xd94f4ae2` nonpayable | `(uint256 nft, bytes32 pool, address source, uint256 amount, uint16 maximumLossBps, bytes32 expectedContributionPolicy)` → `(uint256 lowerUSD)` | `beginEntryReviewed(NFT_ID, POOL_ID, SOURCE_ADDRESS, AMOUNT, MAXIMUM_LOSS_BPS, EXPECTED_CONTRIBUTION_POLICY)` | Capture reviewed contribution context | Only the bound Registry activation Entry, with sealed, active, unpaused canonical state and no existing pricing operation.<br>`src/ZZZContributionPricing.sol:272` |
| `M` `contributionNav(uint256)`<br>`0x3293cf67` nonpayable | `(uint256 bucket)` → `(uint256 deployed, uint256 idle)` | `contributionNav(BUCKET_ID)` | Measure incumbent attributed NAV | Only the Vault migrationBudget companion in the matching active pricing phase.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:355` |
| `M` `emergencyExecution(uint256,bool)`<br>`0xd15941b0` nonpayable | `(uint256 bucket, bool opening)` → `()` | `emergencyExecution(BUCKET_ID, OPENING_SCOPE)` | Manage priced manual scope | Only the immutable Vault migrationBudget companion. Its fixed nonreentrant begin/end wrappers validate the active manual authority/lifecycle; this helper preserves bucket exclusivity and Oracle scope ownership.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:154` |
| `M` `endEntry()`<br>`0xbc215880` nonpayable | `()` → `()` | `endEntry()` | Close reviewed entry context | Only the bound activation Entry after a successfully finished Entry-based contribution; no holder/governance bypass.<br>`src/ZZZContributionPricing.sol:415` |
| `M` `endMaintenance(uint256)`<br>`0x841ebc4f` nonpayable | `(uint256 bucket)` → `()` | `endMaintenance(BUCKET_ID)` | End maintenance pricing scope | Only the immutable Vault migrationBudget companion; matching active normal maintenance scope is required.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:145` |
| `M` `finish(uint256,uint256,uint256,uint256,uint256,uint256,uint256,uint32)`<br>`0x4153978a` nonpayable | `(uint256 bucket, uint256 inputUSD, uint256 supply, uint256 incumbentNAV, uint256 incumbentDeployed, uint256 deployed, uint256 idle, uint32 limits)` → `(uint256 issued, uint256 netUSD)` | `finish(BUCKET_ID, INPUT_USD, SUPPLY, INCUMBENT_NAV, INCUMBENT_DEPLOYED, DEPLOYED, IDLE, LIMITS)` | Finish contribution pricing context | Only the Vault migrationBudget companion at the matching final measurement phase.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:388` |
| `M` `markMaintenance(uint256)`<br>`0x48f40cdb` nonpayable | `(uint256 bucket)` → `((uint256 value, uint256 price0, uint256 price1, uint256 scale0, uint256 scale1, uint256 idle0, uint256 idle1, uint16 maxIdleBps, bytes32 maintenancePolicy) mark)` | `markMaintenance(BUCKET_ID)` | Begin captured maintenance scope | Only the fixed Vault migrationBudget companion. State-changing noncustodial scope capture, not a stateless or operator-callable read.<br>`onlyBudget`<br>`src/ZZZContributionPricing.sol:125` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address)`<br>`constructor` nonpayable | `(address controller, address priceOracle)` → `()` | `constructor(CONTROLLER_ADDRESS, PRICE_ORACLE_ADDRESS)` | Deploy bound implementation | Deploying caller must equal priceOracle; controller must have deployed code.<br>`src/ZZZContributionPricing.sol:75` |

### ZZZLiquidityManager

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `EMERGENCY_REBALANCE_VERSION()`<br>`0xf2fb9fa7` view | `()` → `(uint256)` | `EMERGENCY_REBALANCE_VERSION()` | Read emergency rebalance version | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:40` |
| `R` `EXECUTION_PRICE_VERSION()`<br>`0x6c52d989` view | `()` → `(uint256)` | `EXECUTION_PRICE_VERSION()` | Read execution pricing version | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLiquidityManager.sol:36` |
| `R` `EXECUTION_QUALITY_VERSION()`<br>`0xdefb0ea2` view | `()` → `(uint256)` | `EXECUTION_QUALITY_VERSION()` | Read execution quality version | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:39` |
| `R` `LP_ROUTING_VERSION()`<br>`0x7577040b` view | `()` → `(uint256)` | `LP_ROUTING_VERSION()` | Read lp routing version | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:35` |
| `R` `PORTFOLIO_VERSION()`<br>`0xcb5842c1` view | `()` → `(uint256)` | `PORTFOLIO_VERSION()` | Read portfolio version | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:37` |
| `R` `RESIDUAL_EXIT_VERSION()`<br>`0x59d509f7` view | `()` → `(uint256)` | `RESIDUAL_EXIT_VERSION()` | Read residual exit version | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:38` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `activeSecondaryCount()`<br>`0x6d0b812b` view | `()` → `(uint256)` | `activeSecondaryCount()` | Read active secondary count | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:183` |
| `R` `amounts(uint256)`<br>`0x45f0a44f` view | `(uint256 id)` → `(uint256, uint256)` | `amounts(LP_TOKEN_ID)` | Read amounts | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:191` |
| `R` `balanceContext(bytes32)`<br>`0x9bad9714` view | `(bytes32 targetPool)` → `(bytes32)` | `balanceContext(POOL_ID)` | Read balance context | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:77` |
| `R` `balancingRouter()`<br>`0x7e6e55c0` view | `()` → `(address)` | `balancingRouter()` | Read balancing router | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:41` |
| `R` `executionConfig(bytes32,bool)`<br>`0xa9a79ee8` view | `(bytes32 pool, bool ops)` → `(((address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, bool depositsEnabled, bool operationsEnabled, uint16 rangeBps, uint16 triggerBps, uint16 maxSpotDeviationBps, uint16 maxSlippageBps, uint32 minRebalanceInterval, uint256 minDepositUSD, uint256 maxPositionUSD))` | `executionConfig(POOL_ID, OPS)` | Read execution config | Only immutable positionOperator child; read-only.<br>`onlyPositionExecutor`<br>`src/ZZZLiquidityManager.sol:195` |
| `R` `executionHybridReplacement(bytes32)`<br>`0x2a274fbd` view | `(bytes32 pool)` → `(bool)` | `executionHybridReplacement(POOL_ID)` | Read execution hybrid replacement | Only immutable positionOperator child; read-only.<br>`onlyPositionExecutor`<br>`src/ZZZLiquidityManager.sol:200` |
| `R` `executionOrdinaryReplacement()`<br>`0x007861df` view | `()` → `(bool)` | `executionOrdinaryReplacement()` | Read execution ordinary replacement | Only the immutable typed position executor; read-only callback context, not an operator trigger.<br>`onlyPositionExecutor`<br>`src/ZZZLiquidityManager.sol:199` |
| `R` `executionPortfolioFingerprint(uint256)`<br>`0x68a5d7a9` view | `(uint256 main)` → `(bytes32)` | `executionPortfolioFingerprint(LP_TOKEN_ID)` | Read execution portfolio fingerprint | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:185` |
| `R` `executionSpot(bytes32)`<br>`0x354b6721` view | `(bytes32 pool)` → `(uint160)` | `executionSpot(POOL_ID)` | Read execution spot | Only immutable positionOperator child; read-only.<br>`onlyPositionExecutor`<br>`src/ZZZLiquidityManager.sol:196` |
| `R` `executionStrategy()`<br>`0x701a9c0d` view | `()` → `(address)` | `executionStrategy()` | Read execution arithmetic helper | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLiquidityManager.sol:75` |
| `R` `permit2()`<br>`0x12261ee7` view | `()` → `(address)` | `permit2()` | Read permit2 | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:46` |
| `R` `poolManager()`<br>`0xdc4c90d3` view | `()` → `(address)` | `poolManager()` | Read pool manager | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:45` |
| `R` `portfolioAmounts(uint256)`<br>`0x23e1c621` view | `(uint256 main)` → `(uint256, uint256)` | `portfolioAmounts(LP_TOKEN_ID)` | Read portfolio amounts | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:190` |
| `R` `portfolioFingerprint(uint256)`<br>`0x929eb9a3` view | `(uint256 main)` → `(bytes32)` | `portfolioFingerprint(LP_TOKEN_ID)` | Read physical portfolio identity | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:184` |
| `R` `positionManager()`<br>`0x791b98bc` view | `()` → `(address)` | `positionManager()` | Read position manager | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:73` |
| `R` `positionOperator()`<br>`0x3646f36a` view | `()` → `(address)` | `positionOperator()` | Read position operator | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:181` |
| `R` `secondaryId(uint256)`<br>`0x57f32c71` view | `(uint256 main)` → `(uint256)` | `secondaryId(LP_TOKEN_ID)` | Read secondary id | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:182` |
| `R` `spot(bytes32)`<br>`0x48c85c39` view | `(bytes32 poolId)` → `(uint160 priceX96)` | `spot(POOL_ID)` | Read spot | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:134` |
| `R` `stateView()`<br>`0x4c4a3c25` view | `()` → `(address)` | `stateView()` | Read state view | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:44` |
| `R` `ticks(uint256)`<br>`0x534cb30d` view | `(uint256 id)` → `(int24, int24)` | `ticks(LP_TOKEN_ID)` | Read ticks | Anyone; read-only.<br>`src/ZZZLiquidityManager.sol:192` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `balance(bytes32,uint256,uint256,uint256,uint256)`<br>`0xdcd87610` payable | `(bytes32 targetPool, uint256 existingLpId, uint256 amount0, uint256 amount1, uint256 deadline)` → `(uint256 balanced0, uint256 balanced1)` | `balance(POOL_ID, LP_TOKEN_ID, AMOUNT0, AMOUNT1, UNIX_DEADLINE) value=SETTLEMENT_WEI wei` | Balance attributed token inventory | Only the sealed fixed Vault; exact current module, short deadline and structural native admission. Operations-enabled remains mandatory for ordinary execution or retained emergency bit8. No arbitrary recipient.<br>`onlyModule nonReentrant`<br>`src/ZZZLiquidityManager.sol:268` |
| `M` `beginEmergency()`<br>`0x756b01b6` nonpayable | `()` → `()` | `beginEmergency()` | Begin reviewed emergency context | Actual sealed Vault module only; no prior Manager context and a valid paused Budget emergency. Nonreentrant.<br>`onlyModule nonReentrant`<br>`src/ZZZLiquidityManager.sol:96` |
| `M` `close(bytes32,uint256,uint256)`<br>`0xeca0ee3c` nonpayable | `(bytes32 pool, uint256 id, uint256 deadline)` → `()` | `close(POOL_ID, LP_TOKEN_ID, UNIX_DEADLINE)` | Close registered main LP | Only fixed Vault.<br>`onlyModule nonReentrant`<br>`src/ZZZLiquidityManager.sol:220` |
| `M` `closeSecondary(bytes32,uint256,uint256)`<br>`0xab3f7196` nonpayable | `(bytes32 pool, uint256 main, uint256 deadline)` → `()` | `closeSecondary(POOL_ID, LP_TOKEN_ID, UNIX_DEADLINE)` | Close registered residual LP | Only the sealed fixed Vault while globally paused; nonreentrant, pause rechecked after callbacks.<br>`onlyModule nonReentrant`<br>`src/ZZZLiquidityManager.sol:223` |
| `M` `collect(bytes32,uint256,uint256)`<br>`0xd6ff49a1` nonpayable | `(bytes32 pool, uint256 id, uint256 deadline)` → `()` | `collect(POOL_ID, LP_TOKEN_ID, UNIX_DEADLINE)` | Harvest actual position fees | Only fixed Vault.<br>`onlyModule nonReentrant`<br>`src/ZZZLiquidityManager.sol:219` |
| `M` `endEmergency()`<br>`0x3f1b3f8f` nonpayable | `()` → `()` | `endEmergency()` | Close emergency operation context | Actual Vault module only; valid scoped paused Budget context. Nonreentrant.<br>`onlyModule nonReentrant`<br>`src/ZZZLiquidityManager.sol:102` |
| `M` `increase(bytes32,uint256,uint256,uint256,uint128,uint256)`<br>`0x3ccf9ccb` payable | `(bytes32 pool, uint256 id, uint256 a0, uint256 a1, uint128 minL, uint256 deadline)` → `(uint256, uint256)` | `increase(POOL_ID, LP_TOKEN_ID, A0, A1, MIN_L, UNIX_DEADLINE) value=SETTLEMENT_WEI wei` | Grow existing attached LP | Only fixed Vault.<br>`onlyModule nonReentrant`<br>`src/ZZZLiquidityManager.sol:212` |
| `M` `mint(bytes32,int24,int24,uint256,uint256,uint128,uint256)`<br>`0x42d01368` payable | `(bytes32 pool, int24 lower, int24 upper, uint256 a0, uint256 a1, uint128 minL, uint256 deadline)` → `(uint256 id, uint256 spent0, uint256 spent1)` | `mint(POOL_ID, LOWER_TICK, UPPER_TICK, A0, A1, MIN_L, UNIX_DEADLINE) value=SETTLEMENT_WEI wei` | Mint authenticated NFT position | Only the fixed Vault.<br>`onlyModule nonReentrant`<br>`src/ZZZLiquidityManager.sol:201` |
| `M` `swap(bytes32,bool,uint256,uint256,uint256)`<br>`0x2dbde84f` payable | `(bytes32 poolId, bool zeroForOne, uint256 amountIn, uint256 minimumOut, uint256 deadline)` → `(uint256 amountOut)` | `swap(POOL_ID, ZERO_FOR_ONE, AMOUNT_IN, MINIMUM_OUT, UNIX_DEADLINE) value=SETTLEMENT_WEI wei` | Execute authenticated bounded swap | Only the sealed fixed Vault or Buyback module.<br>`nonReentrant`<br>`src/ZZZLiquidityManager.sol:229` |
| `C` `unlockCallback(bytes)`<br>`0x91dd7346` nonpayable | `(bytes data)` → `(bytes)` | `unlockCallback(0x)` | Settle authenticated core callback | Only bound PoolManager with the matching one-time pending payload hash.<br>`src/ZZZLiquidityManager.sol:347` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address,address,address,address,address)`<br>`constructor` nonpayable | `(address controller, address positionManager_, address stateView_, address poolManager_, address permit2_, address balancer_)` → `()` | `constructor(CONTROLLER_ADDRESS, POSITION_MANAGER_ADDRESS, STATE_VIEW_ADDRESS, POOL_MANAGER_ADDRESS, PERMIT2_ADDRESS, BALANCER_ADDRESS)` | Deploy bound implementation | Deployment only; controller binding/seal fixes canonical Manager authority.<br>`ZZZModule`<br>`src/ZZZLiquidityManager.sol:53` |
| `M` `receive()`<br>`receive` payable | `()` → `()` | `receive() value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement | Only the currently authenticated nativeSender set by the typed operation.<br>`src/ZZZLiquidityManager.sol:69` |

### ZZZLPPositionExecutor

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `EXECUTION_PRICE_VERSION()`<br>`0x6c52d989` view | `()` → `(uint256)` | `EXECUTION_PRICE_VERSION()` | Read execution pricing version | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPPositionExecutor.sol:29` |
| `R` `LP_POSITION_EXECUTOR_VERSION()`<br>`0x2f20e269` view | `()` → `(uint256)` | `LP_POSITION_EXECUTOR_VERSION()` | Read lp position executor version | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:28` |
| `R` `RESIDUAL_EXIT_VERSION()`<br>`0x59d509f7` view | `()` → `(uint256)` | `RESIDUAL_EXIT_VERSION()` | Read residual exit version | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:30` |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `activeSecondaryCount()`<br>`0x6d0b812b` view | `()` → `(uint256)` | `activeSecondaryCount()` | Read active secondary count | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:41` |
| `R` `amounts(uint256)`<br>`0x45f0a44f` view | `(uint256 id)` → `(uint256 amount0, uint256 amount1)` | `amounts(LP_TOKEN_ID)` | Read amounts | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:329` |
| `R` `balancingRouter()`<br>`0x7e6e55c0` view | `()` → `(address)` | `balancingRouter()` | Read balancing router | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:36` |
| `R` `liquidityManager()`<br>`0x33827438` view | `()` → `(address)` | `liquidityManager()` | Read liquidity manager | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:31` |
| `R` `permit2()`<br>`0x12261ee7` view | `()` → `(address)` | `permit2()` | Read permit2 | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:35` |
| `R` `poolManager()`<br>`0xdc4c90d3` view | `()` → `(address)` | `poolManager()` | Read pool manager | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:34` |
| `R` `portfolioAmounts(uint256)`<br>`0x23e1c621` view | `(uint256 mainId)` → `(uint256 amount0, uint256 amount1)` | `portfolioAmounts(LP_TOKEN_ID)` | Read portfolio amounts | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:110` |
| `R` `portfolioFingerprint(uint256)`<br>`0x929eb9a3` view | `(uint256 mainId)` → `(bytes32)` | `portfolioFingerprint(LP_TOKEN_ID)` | Read physical portfolio identity | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:95` |
| `R` `positionManager()`<br>`0x791b98bc` view | `()` → `(address)` | `positionManager()` | Read position manager | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:59` |
| `R` `secondaryId(uint256)`<br>`0x57f32c71` view | `(uint256)` → `(uint256)` | `secondaryId(LP_TOKEN_ID)` | Read secondary id | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:39` |
| `R` `stateView()`<br>`0x4c4a3c25` view | `()` → `(address)` | `stateView()` | Read state view | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:33` |
| `R` `ticks(uint256)`<br>`0x534cb30d` view | `(uint256 id)` → `(int24 lower, int24 upper)` | `ticks(LP_TOKEN_ID)` | Read ticks | Anyone; read-only.<br>`src/ZZZLPPositionExecutor.sol:324` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `close(bytes32,uint256,uint256)`<br>`0xeca0ee3c` nonpayable | `(bytes32 poolId, uint256 id, uint256 deadline)` → `()` | `close(POOL_ID, LP_TOKEN_ID, UNIX_DEADLINE)` | Close registered main LP | Only sealed current immutable Manager; nonreentrant.<br>`onlyManager nonReentrant`<br>`src/ZZZLPPositionExecutor.sol:287` |
| `M` `closeSecondary(bytes32,uint256,uint256)`<br>`0xab3f7196` nonpayable | `(bytes32 poolId, uint256 main, uint256 deadline)` → `()` | `closeSecondary(POOL_ID, LP_TOKEN_ID, UNIX_DEADLINE)` | Close registered residual LP | Only its immutable current sealed Manager while globally paused; nonreentrant, pause rechecked after callbacks.<br>`onlyManager nonReentrant`<br>`src/ZZZLPPositionExecutor.sol:312` |
| `M` `collect(bytes32,uint256,uint256)`<br>`0xd6ff49a1` nonpayable | `(bytes32 poolId, uint256 id, uint256 deadline)` → `()` | `collect(POOL_ID, LP_TOKEN_ID, UNIX_DEADLINE)` | Harvest actual position fees | Only sealed current immutable Manager; nonreentrant.<br>`onlyManager nonReentrant`<br>`src/ZZZLPPositionExecutor.sol:261` |
| `M` `increase(bytes32,uint256,uint256,uint256,uint128,uint256)`<br>`0x3ccf9ccb` payable | `(bytes32 poolId, uint256 id, uint256 amount0, uint256 amount1, uint128 minimumLiquidity, uint256 deadline)` → `(uint256 spent0, uint256 spent1)` | `increase(POOL_ID, LP_TOKEN_ID, AMOUNT0, AMOUNT1, MINIMUM_LIQUIDITY, UNIX_DEADLINE) value=SETTLEMENT_WEI wei` | Grow existing attached LP | Only sealed current immutable Manager; nonreentrant.<br>`onlyManager nonReentrant`<br>`src/ZZZLPPositionExecutor.sol:253` |
| `M` `mint(bytes32,int24,int24,uint256,uint256,uint128,uint256)`<br>`0x42d01368` payable | `(bytes32 poolId, int24 lower, int24 upper, uint256 amount0, uint256 amount1, uint128 minimumLiquidity, uint256 deadline)` → `(uint256 tokenId, uint256 spent0, uint256 spent1)` | `mint(POOL_ID, LOWER_TICK, UPPER_TICK, AMOUNT0, AMOUNT1, MINIMUM_LIQUIDITY, UNIX_DEADLINE) value=SETTLEMENT_WEI wei` | Mint authenticated NFT position | Only immutable creating Manager while sealed current LIQUIDITY module; nonreentrant.<br>`onlyManager nonReentrant`<br>`src/ZZZLPPositionExecutor.sol:247` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address,address,address,address,address)`<br>`constructor` nonpayable | `(address controller, address positionManager_, address stateView_, address poolManager_, address permit2_, address balancer_)` → `()` | `constructor(CONTROLLER_ADDRESS, POSITION_MANAGER_ADDRESS, STATE_VIEW_ADDRESS, POOL_MANAGER_ADDRESS, PERMIT2_ADDRESS, BALANCER_ADDRESS)` | Deploy bound implementation | Normally created by reviewed Manager constructor; liquidityManager is immutable constructor msg.sender, unlike controller-derived Budget/Balancer parents.<br>`ZZZModule`<br>`src/ZZZLPPositionExecutor.sol:47` |
| `M` `receive()`<br>`receive` payable | `()` → `()` | `receive() value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement | Only currently armed nativeSender; otherwise revert.<br>`src/ZZZLPPositionExecutor.sol:56` |

### ZZZLPBalanceMath

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `EXECUTION_PRICE_VERSION()`<br>`0x6c52d989` view | `()` → `(uint256)` | `EXECUTION_PRICE_VERSION()` | Read execution pricing version | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:38` |
| `R` `LP_BALANCE_MATH_VERSION()`<br>`0xa03ee120` view | `()` → `(uint256)` | `LP_BALANCE_MATH_VERSION()` | Read lp balance math version | Anyone; read-only.<br>`src/ZZZLPBalanceMath.sol:37` |
| `R` `assertPortfolioUtilization(uint256,uint256,uint256,uint256,uint256)`<br>`0xd7e97f8d` view | `(uint256 bucket, uint256 price0, uint256 price1, uint256 scale0, uint256 scale1)` → `()` | `assertPortfolioUtilization(BUCKET_ID, ETH_PRICE_USD18, ZZZ_PRICE_USD18, ETH_RAW_SCALE, ZZZ_RAW_SCALE)` | Check main residual allocation | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:178` |
| `R` `balancer()`<br>`0xe563037e` view | `()` → `(address)` | `balancer()` | Read balancer | Anyone; read-only.<br>`src/ZZZLPBalanceMath.sol:39` |
| `R` `checkMaintenance(uint256,uint256,uint256,uint256,uint256,uint256,uint16,uint16,bytes32)`<br>`0xd79092e6` view | `(uint256 bucket, uint256 beforeValue, uint256 price0, uint256 price1, uint256 scale0, uint256 scale1, uint16 lossBps, uint16 maxIdleBps, bytes32 expectedPolicy)` → `(uint256 deployed, uint256 idle, bytes32 poolId)` | `checkMaintenance(BUCKET_ID, STARTING_USD18, ETH_PRICE_USD18, ZZZ_PRICE_USD18, ETH_RAW_SCALE, ZZZ_RAW_SCALE, MAINTENANCE_LOSS_BPS, MAX_IDLE_BPS, MAINTENANCE_POLICY_HASH)` | Check maintenance value budget | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:166` |
| `R` `compoundReady(uint256,address)`<br>`0x467e613d` view | `(uint256 bucket, address budget)` → `(bool)` | `compoundReady(BUCKET_ID, VAULT_BUDGET_ADDRESS)` | Check compound eligibility | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:204` |
| `R` `deploymentAmounts(uint160,int24,int24,uint256,uint256)`<br>`0xa9b306f3` pure | `(uint160 current, int24 lower, int24 upper, uint256 amount0, uint256 amount1)` → `(uint128 liquidity, uint256 nativeDebt)` | `deploymentAmounts(CURRENT, LOWER_TICK, UPPER_TICK, AMOUNT0, AMOUNT1)` | Read deployment amounts | Anyone; read-only.<br>`src/ZZZLPBalanceMath.sol:216` |
| `R` `deploymentDebts(uint160,int24,int24,uint128)`<br>`0x6988d6be` pure | `(uint160 current, int24 lower, int24 upper, uint128 liquidity)` → `(uint256 amount0, uint256 amount1)` | `deploymentDebts(CURRENT, LOWER_TICK, UPPER_TICK, LIQUIDITY)` | Read deployment debts | Anyone; read-only.<br>`src/ZZZLPBalanceMath.sol:223` |
| `R` `evaluate((bytes32,uint160,uint160,uint160,uint256,uint256,(uint256,uint256,uint256,uint256,uint256,uint160,uint16),uint16,uint256[4]),uint160,uint256,uint256)`<br>`0xb371f4d7` pure | `((bytes32 target, uint160 spot, uint160 lower, uint160 upper, uint256 amount0, uint256 amount1, (uint256 lower0, uint256 upper0, uint256 lower1, uint256 upper1, uint256 scale1, uint160 referenceX96, uint16 extraLoss) prices, uint16 mainFloor, uint256[4] marks) x, uint160 price, uint256 a0, uint256 a1)` → `((uint256 deployed, uint256 retained, uint256 imbalance, bool excess0) e)` | `evaluate(["TARGET", "SPOT", "LOWER", "UPPER", "AMOUNT0", "AMOUNT1", ["LOWER0", "UPPER0", "LOWER1", "UPPER1", "SCALE1", "REFERENCE_X96", "EXTRA_LOSS"], "MAIN_FLOOR", ["MARKS", "MARKS", "MARKS", "MARKS"]], PRICE, A0, A1)` | Read evaluate | Anyone; read-only.<br>`src/ZZZLPBalanceMath.sol:255` |
| `R` `executionMinimumOutput(bytes32,bool,uint256)`<br>`0x32baa380` view | `(bytes32 pool, bool direction, uint256 amount)` → `(uint256)` | `executionMinimumOutput(EXECUTION_POOL_ID, DIRECTION, INPUT_RAW)` | Calculate guarded execution minimum | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:123` |
| `R` `executionMinimumOutputForExit(bytes32,bool,uint256)`<br>`0xd75dd78f` view | `(bytes32 pool, bool direction, uint256 amount)` → `(uint256)` | `executionMinimumOutputForExit(POOL_ID, ZERO_FOR_ONE, EXACT_INPUT)` | Read guarded manual output | Anyone; read-only helper. Does not waive caller floors, Manager permissions or the separately retained emergency checks.<br>`src/ZZZLPBalanceMath.sol:128` |
| `R` `executionPrices(address)`<br>`0xcfb09fb3` view | `(address token)` → `((uint256 lower0, uint256 upper0, uint256 lower1, uint256 upper1, uint256 scale1, uint160 referenceX96, uint16 extraLoss) p)` | `executionPrices(ZZZ_ADDRESS)` | Read execution price vector | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:115` |
| `R` `executionTarget(bytes32)`<br>`0x9b7894ec` view | `(bytes32 pool)` → `(int24 lower, int24 upper, uint160 referenceX96)` | `executionTarget(LP_DESTINATION_POOL_ID)` | Read captured target geometry | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:69` |
| `R` `executionValidateExitPrice(bytes32)`<br>`0x73ac2e75` view | `(bytes32 pool)` → `(uint160 spot)` | `executionValidateExitPrice(POOL_ID)` | Validate manual spot band | Anyone; read-only helper. Manager separately enforces authority, structural admission and the retained safeguard mask.<br>`src/ZZZLPBalanceMath.sol:104` |
| `R` `executionValidatePrice(bytes32)`<br>`0xb34f9338` view | `(bytes32 pool)` → `(uint160 spot)` | `executionValidatePrice(POOL_ID)` | Validate captured venue price | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:99` |
| `R` `fixedZZZ()`<br>`0x7e3c5c2d` view | `()` → `(address zzz)` | `fixedZZZ()` | Read fixed ZZZ identity | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:51` |
| `R` `maintenanceValues(uint256,uint256,uint256,uint256,uint256)`<br>`0x5d9b8476` view | `(uint256 bucket, uint256 price0, uint256 price1, uint256 scale0, uint256 scale1)` → `(uint256 deployed, uint256 idle)` | `maintenanceValues(BUCKET_ID, ETH_PRICE_USD18, ZZZ_PRICE_USD18, ETH_RAW_SCALE, ZZZ_RAW_SCALE)` | Value maintenance principal | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:157` |
| `R` `minimumOutput((uint256,uint256,uint256,uint256,uint256,uint160,uint16),bool,uint256,uint16,uint256)`<br>`0x8d5a4253` pure | `((uint256 lower0, uint256 upper0, uint256 lower1, uint256 upper1, uint256 scale1, uint160 referenceX96, uint16 extraLoss) p, bool direction, uint256 amount, uint16 loss, uint256 fee)` → `(uint256)` | `minimumOutput(["ETH_LOWER_USD18", "ETH_UPPER_USD18", "ZZZ_LOWER_USD18", "ZZZ_UPPER_USD18", "ZZZ_RAW_SCALE", "REFERENCE_SQRT_PRICE_X96", "ADDITIONAL_LOSS_BPS"], DIRECTION, INPUT_RAW, GROSS_LOSS_BPS, DIRECTIONAL_FEE_PPM)` | Calculate fee-aware output minimum | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:150` |
| `R` `nativeConfig(bytes32,bool)`<br>`0x249fe4f9` view | `(bytes32 pool, bool requireOperations)` → `(((address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, bool depositsEnabled, bool operationsEnabled, uint16 rangeBps, uint16 triggerBps, uint16 maxSpotDeviationBps, uint16 maxSlippageBps, uint32 minRebalanceInterval, uint256 minDepositUSD, uint256 maxPositionUSD) c)` | `nativeConfig(POOL_ID, REQUIRE_OPERATIONS)` | Validate native pool configuration | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:61` |
| `R` `policyFingerprint(bytes32,bytes32)`<br>`0x0603cc23` view | `(bytes32 target, bytes32 venue)` → `(bytes32)` | `policyFingerprint(LP_DESTINATION_POOL_ID, EXECUTION_POOL_ID_OR_ZERO)` | Read execution policy commitment | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:82` |
| `R` `principalAmounts(address,address,uint256)`<br>`0x74d49c6e` view | `(address positionManager, address state, uint256 id)` → `(uint256 amount0, uint256 amount1)` | `principalAmounts(POSITION_MANAGER_ADDRESS, STATE_ADDRESS, LP_TOKEN_ID)` | Read principal amounts | Anyone; read-only.<br>`src/ZZZLPBalanceMath.sol:229` |
| `R` `seed((bytes32,uint160,uint160,uint160,uint256,uint256,(uint256,uint256,uint256,uint256,uint256,uint160,uint16),uint16,uint256[4]),bool,uint256)`<br>`0xb072ec9b` pure | `((bytes32 target, uint160 spot, uint160 lower, uint160 upper, uint256 amount0, uint256 amount1, (uint256 lower0, uint256 upper0, uint256 lower1, uint256 upper1, uint256 scale1, uint160 referenceX96, uint16 extraLoss) prices, uint16 mainFloor, uint256[4] marks) x, bool direction, uint256 fee)` → `(uint256 input, uint256 residual)` | `seed(["TARGET", "SPOT", "LOWER", "UPPER", "AMOUNT0", "AMOUNT1", ["LOWER0", "UPPER0", "LOWER1", "UPPER1", "SCALE1", "REFERENCE_X96", "EXTRA_LOSS"], "MAIN_FLOOR", ["MARKS", "MARKS", "MARKS", "MARKS"]], DIRECTION, FEE)` | Read seed | Anyone; read-only.<br>`src/ZZZLPBalanceMath.sol:269` |
| `R` `validSpot(uint160,uint160,uint16)`<br>`0xe5c631be` pure | `(uint160 price, uint160 referencePrice, uint16 deviation)` → `(bool)` | `validSpot(SPOT_SQRT_PRICE_X96, REFERENCE_SQRT_PRICE_X96, MAX_DEVIATION_BPS)` | Check spot deviation band | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:140` |
| `R` `validateRebalance(uint256,uint128,bool,uint8)`<br>`0xfb657a8e` view | `(uint256 bucket, uint128 minimumLiquidity, bool emergency, uint8 checks)` → `()` | `validateRebalance(BUCKET_ID, MINIMUM_LIQUIDITY, EMERGENCY_MODE, RETAINED_CHECKS_MASK)` | Check rebalance prerequisites | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:198` |
| `R` `validateResidualClose(uint256,bool)`<br>`0x11263485` view | `(uint256 bucket, bool busy)` → `()` | `validateResidualClose(BUCKET_ID, ACTUAL_BUDGET_BUSY)` | Check residual close prerequisites | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZLPBalanceMath.sol:193` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor()`<br>`constructor` nonpayable | `()` → `()` | `constructor()` | Deploy bound implementation | Deployment only; normally created by the reviewed Balancer constructor.<br>`src/ZZZLPBalanceMath.sol:47` |

### ZZZV4RouteExecutor

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `NATIVE_ASSET_CODE_HASH()`<br>`0xae2793f7` view | `()` → `(bytes32)` | `NATIVE_ASSET_CODE_HASH()` | Read native asset code hash | Anyone; read-only.<br>`src/ZZZV4RouteExecutor.sol:29` |
| `R` `ROUTE_DOMAIN()`<br>`0x00edb3c5` view | `()` → `(bytes32)` | `ROUTE_DOMAIN()` | Read route domain | Anyone; read-only.<br>`src/ZZZV4RouteExecutor.sol:30` |
| `R` `parent()`<br>`0x60f96a8f` view | `()` → `(address)` | `parent()` | Read parent | Anyone; read-only.<br>`src/ZZZV4RouteExecutor.sol:28` |
| `R` `route(bytes32)`<br>`0x95bc81be` view | `(bytes32 id)` → `((address source, address output, (address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, address poolManager, address stateView, bytes32 sourceCodeHash, bytes32 outputCodeHash, bytes32 poolManagerCodeHash, bytes32 stateViewCodeHash, bytes32 reviewHash))` | `route(REVIEWED_ROUTE_ID)` | Read route | Anyone; read-only.<br>`src/ZZZV4RouteExecutor.sol:67` |
| `R` `routeEnabled(bytes32)`<br>`0x2e59691a` view | `(bytes32)` → `(bool)` | `routeEnabled(REVIEWED_ROUTE_ID)` | Read route enabled | Anyone; read-only.<br>`src/ZZZV4RouteExecutor.sol:33` |
| `R` `routeExists(bytes32)`<br>`0x1ea6d003` view | `(bytes32)` → `(bool)` | `routeExists(REVIEWED_ROUTE_ID)` | Read route exists | Anyone; read-only.<br>`src/ZZZV4RouteExecutor.sol:32` |
| `R` `validate(bytes32)`<br>`0x2e012698` view | `(bytes32 id)` → `((address source, address output, (address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, address poolManager, address stateView, bytes32 sourceCodeHash, bytes32 outputCodeHash, bytes32 poolManagerCodeHash, bytes32 stateViewCodeHash, bytes32 reviewHash))` | `validate(REVIEWED_ROUTE_ID)` | Read validate | Anyone; read-only.<br>`src/ZZZV4RouteExecutor.sol:70` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `addRoute((address,address,(address,address,uint24,int24,address),address,address,bytes32,bytes32,bytes32,bytes32,bytes32))`<br>`0x6cda829c` nonpayable | `((address source, address output, (address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, address poolManager, address stateView, bytes32 sourceCodeHash, bytes32 outputCodeHash, bytes32 poolManagerCodeHash, bytes32 stateViewCodeHash, bytes32 reviewHash) policy)` → `(bytes32 id)` | `addRoute(["SOURCE_ADDRESS", "OUTPUT_ADDRESS", ["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], "POOL_MANAGER_ADDRESS", "STATE_VIEW_ADDRESS", "SOURCE_CODE_HASH", "OUTPUT_CODE_HASH", "POOL_MANAGER_CODE_HASH", "STATE_VIEW_CODE_HASH", "REVIEW_HASH"])` | Admit reviewed swap route | Only immutable parent; nonreentrant.<br>`onlyParent nonReentrant`<br>`src/ZZZV4RouteExecutor.sol:55` |
| `M` `execute(bytes32,uint256,uint256,uint256)`<br>`0x6e0cc40b` payable | `(bytes32 id, uint256 amountIn, uint256 minimumOut, uint256 deadline)` → `(uint256 amountOut)` | `execute(REVIEWED_ROUTE_ID, AMOUNT_IN, MINIMUM_OUT, UNIX_DEADLINE) value=SETTLEMENT_WEI wei` | Execute authenticated conversion route | Only immutable parent, enabled validated route, nonreentrant.<br>`onlyParent nonReentrant`<br>`src/ZZZV4RouteExecutor.sol:103` |
| `M` `setRouteEnabled(bytes32,bool)`<br>`0xf15f48d4` nonpayable | `(bytes32 id, bool enabled)` → `()` | `setRouteEnabled(REVIEWED_ROUTE_ID, false)` | Enable or disable reviewed route | Only immutable parent; existing route; nonreentrant.<br>`onlyParent nonReentrant`<br>`src/ZZZV4RouteExecutor.sol:62` |
| `C` `unlockCallback(bytes)`<br>`0x91dd7346` nonpayable | `(bytes payload)` → `(bytes)` | `unlockCallback(PAYLOAD)` | Settle authenticated core callback | Only the exact temporarily recorded PoolManager with matching pending payload hash; not an operator-callable swap API.<br>`src/ZZZV4RouteExecutor.sol:135` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor()`<br>`constructor` nonpayable | `()` → `()` | `constructor()` | Deploy bound implementation | Created by its intended Entry/converter parent; no later parent setter.<br>`src/ZZZV4RouteExecutor.sol:48` |
| `M` `receive()`<br>`receive` payable | `()` → `()` | `receive() value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement | Only the temporarily recorded nonzero nativeSender; arbitrary donations revert.<br>`src/ZZZV4RouteExecutor.sol:50` |

### ZZZCustodyValidation

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/ZZZCustodyValidation.sol:27` |
| `R` `captureConsolidation((uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32),bool)`<br>`0x5bf8a425` view | `((uint256 bucket, bytes32 custodyHash, uint8 checks, int24 lower, int24 upper, bytes32 swapPool, bool zeroForOne, uint128 amountIn, uint128 minimumOut, uint128 minimumLiquidity, uint256 deadline, bytes32 reviewHash) r, bool forced)` → `((bytes32 mainHash, uint128 liquidity, uint256 secondary, uint256 count) s)` | `captureConsolidation(["BUCKET_ID", "CONSOLIDATION_CUSTODY_HASH", "14", "CURRENT_MAIN_LOWER_TICK", "CURRENT_MAIN_UPPER_TICK", "0x0000000000000000000000000000000000000000000000000000000000000000", false, "0", "0", "MINIMUM_ADDED_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"], false)` | Capture same-main consolidation proof | Only immutable creating Migration; read-only.<br>`src/ZZZCustodyValidation.sol:102` |
| `R` `captureResidualClose(bytes)`<br>`0xa3cec7e0` view | `(bytes encoded)` → `((bytes32 mainHash, uint256 idle0, uint256 idle1, uint256 secondary) s)` | `captureResidualClose(ENCODED_PARKING_REQUEST)` | Capture raw residual-close proof | Only immutable creating Migration; read-only.<br>`src/ZZZCustodyValidation.sol:214` |
| `R` `consolidationCustodyHash(uint256)`<br>`0x37b0dd95` view | `(uint256 bucket)` → `(bytes32)` | `consolidationCustodyHash(BUCKET_ID)` | Read consolidation custody hash | Only immutable creating Migration; read-only. Use the Migration facade from a wallet.<br>`src/ZZZCustodyValidation.sol:74` |
| `R` `consolidationEmergencyFingerprint((uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32))`<br>`0xb086b5ba` view | `((uint256 bucket, bytes32 custodyHash, uint8 checks, int24 lower, int24 upper, bytes32 swapPool, bool zeroForOne, uint128 amountIn, uint128 minimumOut, uint128 minimumLiquidity, uint256 deadline, bytes32 reviewHash) request)` → `(bytes32)` | `consolidationEmergencyFingerprint(["BUCKET_ID", "CONSOLIDATION_CUSTODY_HASH", "14", "CURRENT_MAIN_LOWER_TICK", "CURRENT_MAIN_UPPER_TICK", "0x0000000000000000000000000000000000000000000000000000000000000000", false, "0", "0", "MINIMUM_ADDED_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"])` | Read forced consolidation context | Only immutable creating Migration; read-only.<br>`src/ZZZCustodyValidation.sol:155` |
| `R` `emergencyCustodyHash(uint256)`<br>`0x7b1c561a` view | `(uint256 bucket)` → `(bytes32)` | `emergencyCustodyHash(BUCKET_ID)` | Read emergency custody identity | Only immutable creating Migration; read-only.<br>`src/ZZZCustodyValidation.sol:62` |
| `R` `emergencyFingerprint((uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32))`<br>`0x5fd57f63` view | `((uint256 bucket, bytes32 custodyHash, uint8 checks, int24 lower, int24 upper, bytes32 swapPool, bool zeroForOne, uint128 amountIn, uint128 minimumOut, uint128 minimumLiquidity, uint256 deadline, bytes32 reviewHash) request)` → `(bytes32 result)` | `emergencyFingerprint(["BUCKET_ID", "CUSTODY_HASH", "31", "LOWER_TICK", "UPPER_TICK", "SWAP_POOL", "ZERO_FOR_ONE", "AMOUNT_IN", "MINIMUM_OUT", "MINIMUM_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"])` | Read emergency fingerprint | Only creating Migration; parent authenticates Budget and active emergency context.<br>`src/ZZZCustodyValidation.sol:149` |
| `R` `migration()`<br>`0x1705a3bd` view | `()` → `(address)` | `migration()` | Read migration | Anyone; read-only.<br>`src/ZZZCustodyValidation.sol:26` |
| `R` `residualMainFingerprint(uint256)`<br>`0x23842a9f` view | `(uint256 bucket)` → `(bytes32)` | `residualMainFingerprint(BUCKET_ID)` | Read residual main fingerprint | Only immutable creating Migration; read-only.<br>`src/ZZZCustodyValidation.sol:178` |
| `R` `validReservationIdentity(bytes32,uint256)`<br>`0xb0fc58bb` view | `(bytes32 pool, uint256 bucket)` → `(bool)` | `validReservationIdentity(POOL_ID, BUCKET_ID)` | Test bucket identity only | Anyone; read-only. Cannot reserve capacity, authorize a caller or move funds.<br>`src/ZZZCustodyValidation.sol:40` |
| `R` `validateEmergency((uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32))`<br>`0x375654b5` view | `((uint256 bucket, bytes32 custodyHash, uint8 checks, int24 lower, int24 upper, bytes32 swapPool, bool zeroForOne, uint128 amountIn, uint128 minimumOut, uint128 minimumLiquidity, uint256 deadline, bytes32 reviewHash) r)` → `()` | `validateEmergency(["BUCKET_ID", "CUSTODY_HASH", "31", "LOWER_TICK", "UPPER_TICK", "SWAP_POOL", "ZERO_FOR_ONE", "AMOUNT_IN", "MINIMUM_OUT", "MINIMUM_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"])` | Validate full emergency request | Only immutable creating Migration; read-only.<br>`src/ZZZCustodyValidation.sol:89` |
| `R` `validateParking(bytes)`<br>`0xaa2cf165` view | `(bytes encoded)` → `()` | `validateParking(ENCODED)` | Read validate parking | Only its deploying fixed Migration; read-only.<br>`src/ZZZCustodyValidation.sol:195` |
| `R` `validateZZZ(address,bytes32,bytes32)`<br>`0xe104558e` view | `(address token, bytes32 codeHash, bytes32 reviewHash)` → `()` | `validateZZZ(FIXED_ZZZ_ADDRESS, TOKEN_CODE_HASH, REVIEW_HASH)` | Validate fixed ZZZ binding | Only immutable creating Migration; read-only.<br>`src/ZZZCustodyValidation.sol:50` |
| `R` `verifyConsolidation((uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32),bool,(bytes32,uint128,uint256,uint256))`<br>`0x01cda21d` view | `((uint256 bucket, bytes32 custodyHash, uint8 checks, int24 lower, int24 upper, bytes32 swapPool, bool zeroForOne, uint128 amountIn, uint128 minimumOut, uint128 minimumLiquidity, uint256 deadline, bytes32 reviewHash) r, bool forced, (bytes32 mainHash, uint128 liquidity, uint256 secondary, uint256 count) beforeState)` → `()` | `verifyConsolidation(["BUCKET_ID", "CONSOLIDATION_CUSTODY_HASH", "14", "CURRENT_MAIN_LOWER_TICK", "CURRENT_MAIN_UPPER_TICK", "0x0000000000000000000000000000000000000000000000000000000000000000", false, "0", "0", "MINIMUM_ADDED_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"], false, ["CAPTURED_MAIN_HASH", "CAPTURED_MAIN_LIQUIDITY", "CAPTURED_SECONDARY_ID", "CAPTURED_RESIDUAL_COUNT"])` | Verify same-main consolidation result | Only immutable creating Migration; read-only.<br>`src/ZZZCustodyValidation.sol:114` |
| `R` `verifyResidualClose(bytes,(bytes32,uint256,uint256,uint256))`<br>`0xa2c50f52` view | `(bytes encoded, (bytes32 mainHash, uint256 idle0, uint256 idle1, uint256 secondary) beforeState)` → `(uint256 amount0, uint256 amount1)` | `verifyResidualClose(ENCODED_PARKING_REQUEST, ["CAPTURED_MAIN_HASH", "PREVIOUS_IDLE_ETH", "PREVIOUS_IDLE_ZZZ", "RESIDUAL_ID"])` | Verify raw residual-close receipts | Only immutable creating Migration; read-only.<br>`src/ZZZCustodyValidation.sol:222` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address controller)` → `()` | `constructor(CONTROLLER_ADDRESS)` | Deploy bound implementation | Deployment only; required creator/controller/parent checks apply before this instance can be bound/sealed.<br>`src/ZZZCustodyValidation.sol:36` |

### ZZZFeesCanonical

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `canonicalAssetCount()`<br>`0x2c814968` view | `()` → `(uint256)` | `canonicalAssetCount()` | Read canonical asset count | Anyone; read-only.<br>`src/ZZZFeesCanonical.sol:111` |
| `R` `canonicalBacking(uint256)`<br>`0x2f06c56e` view | `(uint256 index)` → `(address asset, uint256 amount)` | `canonicalBacking(0)` | Read canonical backing | Anyone; read-only.<br>`src/ZZZFeesCanonical.sol:112` |
| `R` `canonicalCount()`<br>`0xb01a5f0c` view | `()` → `(uint256)` | `canonicalCount()` | Read canonical count | Anyone; read-only.<br>`src/ZZZFeesCanonical.sol:74` |
| `R` `canonicalExport(uint256)`<br>`0xf41c9cb8` view | `(uint256 row)` → `(bytes)` | `canonicalExport(0)` | Read canonical export | Anyone; read-only.<br>`src/ZZZFeesCanonical.sol:75` |
| `R` `canonicalValidate()`<br>`0x22c06b41` view | `()` → `()` | `canonicalValidate()` | Validate imported classified backing | Anyone; read-only assertion.<br>`src/ZZZFeesCanonical.sol:134` |
| `R` `fees()`<br>`0x9af1d35a` view | `()` → `(address)` | `fees()` | Read fees | Anyone; read-only.<br>`src/ZZZFeesCanonical.sol:13` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `canonicalAccept(uint256,address)`<br>`0x8ab2198f` payable | `(uint256 index, address)` → `()` | `canonicalAccept(0, TARGET_ADDRESS) value=0 wei` | Accept authenticated classified backing | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZFeesCanonical.sol:126` |
| `M` `canonicalActivate()`<br>`0xc16d9d6a` nonpayable | `()` → `()` | `canonicalActivate()` | Activate imported ledger state | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZFeesCanonical.sol:138` |
| `M` `canonicalCapture()`<br>`0x05a42a44` nonpayable | `()` → `()` | `canonicalCapture()` | Capture classified ledger backing | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZFeesCanonical.sol:41` |
| `M` `canonicalImport(uint256,bytes)`<br>`0x546c94fc` nonpayable | `(uint256 row, bytes record)` → `()` | `canonicalImport(0, RECORD)` | Import authenticated accounting row | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZFeesCanonical.sol:86` |
| `M` `canonicalRelease(uint256,address)`<br>`0x583659e4` nonpayable | `(uint256 index, address destination)` → `()` | `canonicalRelease(0, DESTINATION_ADDRESS)` | Release authenticated classified backing | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZFeesCanonical.sol:113` |
| `M` `canonicalRestore(uint256,address)`<br>`0x40c52d64` payable | `(uint256 index, address)` → `()` | `canonicalRestore(0, TARGET_ADDRESS) value=0 wei` | Restore captured source backing | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZFeesCanonical.sol:130` |
| `M` `canonicalSettle()`<br>`0xb3660c24` nonpayable | `()` → `()` | `canonicalSettle()` | Settle captured reward indexes | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZFeesCanonical.sol:63` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address)`<br>`constructor` nonpayable | `(address controller, address feeController)` → `()` | `constructor(CONTROLLER_ADDRESS, FEE_CONTROLLER_ADDRESS)` | Deploy bound implementation | Deployment only; required creator/controller/parent checks apply before this instance can be bound/sealed.<br>`ZZZModule`<br>`src/ZZZFeesCanonical.sol:25` |
| `M` `receive()`<br>`receive` payable | `()` → `()` | `receive() value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement | Permissionless raw ETH receipt; later sends remain handoff-authenticated.<br>`src/ZZZFeesCanonical.sol:29` |

### ZZZRewardsCanonical

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read fixed access controller | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `canonicalAssetCount()`<br>`0x2c814968` view | `()` → `(uint256)` | `canonicalAssetCount()` | Read canonical asset count | Anyone; read-only.<br>`src/ZZZRewardsCanonical.sol:206` |
| `R` `canonicalBacking(uint256)`<br>`0x2f06c56e` view | `(uint256 index)` → `(address, uint256)` | `canonicalBacking(0)` | Read canonical backing | Anyone; read-only.<br>`src/ZZZRewardsCanonical.sol:207` |
| `R` `canonicalCount()`<br>`0xb01a5f0c` view | `()` → `(uint256)` | `canonicalCount()` | Read canonical count | Anyone; read-only.<br>`src/ZZZRewardsCanonical.sol:128` |
| `R` `canonicalExport(uint256)`<br>`0xf41c9cb8` view | `(uint256 row)` → `(bytes)` | `canonicalExport(0)` | Read canonical export | Anyone; read-only.<br>`src/ZZZRewardsCanonical.sol:131` |
| `R` `canonicalValidate()`<br>`0x22c06b41` view | `()` → `()` | `canonicalValidate()` | Validate imported classified backing | Anyone; read-only.<br>`src/ZZZRewardsCanonical.sol:229` |
| `R` `rewards()`<br>`0x9ec5a894` view | `()` → `(address)` | `rewards()` | Read fixed ledger parent | Anyone; read-only.<br>`src/ZZZRewardsCanonical.sol:31` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `canonicalAccept(uint256,address)`<br>`0x8ab2198f` payable | `(uint256 index, address)` → `()` | `canonicalAccept(0, TARGET_ADDRESS) value=0 wei` | Accept authenticated classified backing | Only the fixed controller-bound CanonicalHandoff coordinator, in the stated canonical phase.<br>`onlyHandoff nonReentrant`<br>`src/ZZZRewardsCanonical.sol:222` |
| `M` `canonicalActivate()`<br>`0xc16d9d6a` nonpayable | `()` → `()` | `canonicalActivate()` | Activate imported ledger state | Only the fixed controller-bound CanonicalHandoff coordinator, in the stated canonical phase.<br>`onlyHandoff`<br>`src/ZZZRewardsCanonical.sol:236` |
| `M` `canonicalCapture()`<br>`0x05a42a44` nonpayable | `()` → `()` | `canonicalCapture()` | Capture classified ledger backing | Only the fixed controller-bound CanonicalHandoff coordinator, in the stated canonical phase.<br>`onlyHandoff nonReentrant`<br>`src/ZZZRewardsCanonical.sol:97` |
| `M` `canonicalImport(uint256,bytes)`<br>`0x546c94fc` nonpayable | `(uint256 row, bytes record)` → `()` | `canonicalImport(NEXT_LP_CANONICAL_ROW, SOURCE_AUTHENTICATED_RECORD_BYTES)` | Import authenticated accounting row | Only the fixed controller-bound CanonicalHandoff coordinator, in the stated canonical phase.<br>`onlyHandoff nonReentrant`<br>`src/ZZZRewardsCanonical.sol:164` |
| `M` `canonicalRelease(uint256,address)`<br>`0x583659e4` nonpayable | `(uint256 index, address destination)` → `()` | `canonicalRelease(0, DESTINATION_ADDRESS)` | Release authenticated classified backing | Only the fixed controller-bound CanonicalHandoff coordinator, in the stated canonical phase.<br>`onlyHandoff nonReentrant`<br>`src/ZZZRewardsCanonical.sol:208` |
| `M` `canonicalRestore(uint256,address)`<br>`0x40c52d64` payable | `(uint256 index, address)` → `()` | `canonicalRestore(0, TARGET_ADDRESS) value=0 wei` | Restore captured source backing | Only the fixed controller-bound CanonicalHandoff coordinator, in the stated canonical phase.<br>`onlyHandoff nonReentrant`<br>`src/ZZZRewardsCanonical.sol:225` |
| `M` `canonicalSettle()`<br>`0xb3660c24` nonpayable | `()` → `()` | `canonicalSettle()` | Settle captured reward indexes | Only the fixed controller-bound CanonicalHandoff coordinator, in the stated canonical phase.<br>`onlyHandoff`<br>`src/ZZZRewardsCanonical.sol:125` |
| `M` `creditCutoff(address,uint256)`<br>`0x99f1b55a` nonpayable | `(address token, uint256 amount)` → `()` | `creditCutoff(0x0000000000000000000000000000000000000000, ACTUAL_CUTOFF_RECEIPT_WEI)` | Extend captured LP backing | Only immutable Rewards, frozen state1 with settling enabled and capture complete.<br>`nonReentrant`<br>`src/ZZZRewardsCanonical.sol:117` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address)`<br>`constructor` nonpayable | `(address controller)` → `()` | `constructor(ACCESS_CONTROLLER_ADDRESS)` | Construct fixed LP codec | Automatically created by the intended Rewards constructor. Anyone may deploy an unrelated instance, which cannot replace the immutable official child; do not deploy it separately.<br>`ZZZModule`<br>`src/ZZZRewardsCanonical.sol:49` |
| `P` `receive()`<br>`receive` payable | `()` → `()` | `receive() value=AUTHENTICATED_INCOMING_WEI wei` | Receive ETH without allocation | Anyone may transfer ETH; only authenticated coordinator funding is accepted as backing.<br>`src/ZZZRewardsCanonical.sol:54` |

### ZZZNFTCanonical

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/base/ZZZModule.sol:6` |
| `R` `canonicalAssetCount()`<br>`0x2c814968` pure | `()` → `(uint256)` | `canonicalAssetCount()` | Read canonical asset count | Anyone; read-only.<br>`src/ZZZNFTCanonical.sol:191` |
| `R` `canonicalCount()`<br>`0xb01a5f0c` view | `()` → `(uint256)` | `canonicalCount()` | Read canonical count | Anyone; read-only.<br>`src/ZZZNFTCanonical.sol:147` |
| `R` `canonicalExport(uint256)`<br>`0xf41c9cb8` view | `(uint256 row)` → `(bytes)` | `canonicalExport(0)` | Read canonical export | Anyone; read-only.<br>`src/ZZZNFTCanonical.sol:149` |
| `R` `canonicalValidate()`<br>`0x22c06b41` view | `()` → `()` | `canonicalValidate()` | Validate imported classified backing | Anyone; read-only assertion.<br>`src/ZZZNFTCanonical.sol:208` |
| `R` `deploymentConfigurationCommitment()`<br>`0xb1f0b7e4` view | `()` → `(bytes32)` | `deploymentConfigurationCommitment()` | Read deployment policy commitment | Anyone; read-only.<br>`src/ZZZNFTCanonical.sol:193` |
| `R` `metadataLifecycleContext(uint256)`<br>`0xe7175621` view | `(uint256 id)` → `(bytes context, string label, uint256 flags, uint256 ethAmount, uint256 zzzAmount)` | `metadataLifecycleContext(ACTUAL_NFT_ID)` | Read lifecycle JSON fragment | Anyone; same fixed bindings and coherence checks as metadataLifecycleState.<br>`src/ZZZNFTCanonical.sol:59` |
| `R` `metadataLifecycleState(uint256)`<br>`0x54a66ff4` view | `(uint256 id)` → `(uint256 flags, uint256 ethAmount, uint256 zzzAmount, address successorController, address successorNFT)` | `metadataLifecycleState(ACTUAL_NFT_ID)` | Read lifecycle settlement flags | Anyone; requires existing owner, current NFT/controller binding and coherent lifecycle books.<br>`src/ZZZNFTCanonical.sol:53` |
| `R` `nft()`<br>`0x47ccca02` view | `()` → `(address)` | `nft()` | Read nft | Anyone; read-only.<br>`src/ZZZNFTCanonical.sol:42` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `canonicalActivate()`<br>`0xc16d9d6a` nonpayable | `()` → `()` | `canonicalActivate()` | Activate imported ledger state | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZNFTCanonical.sol:213` |
| `M` `canonicalCapture()`<br>`0x05a42a44` nonpayable | `()` → `()` | `canonicalCapture()` | Capture classified ledger backing | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZNFTCanonical.sol:141` |
| `M` `canonicalImport(uint256,bytes)`<br>`0x546c94fc` nonpayable | `(uint256 row, bytes record)` → `()` | `canonicalImport(0, RECORD)` | Import authenticated accounting row | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZNFTCanonical.sol:171` |
| `M` `canonicalSettle()`<br>`0xb3660c24` nonpayable | `()` → `()` | `canonicalSettle()` | Settle captured reward indexes | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZNFTCanonical.sol:146` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address)`<br>`constructor` nonpayable | `(address controller, address collection)` → `()` | `constructor(CONTROLLER_ADDRESS, COLLECTION_ADDRESS)` | Deploy bound implementation | Deployment only; required creator/controller/parent checks apply before this instance can be bound/sealed.<br>`ZZZModule`<br>`src/ZZZNFTCanonical.sol:44` |

### ZZZVaultCanonical

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:52` |
| `R` `aliasBucket(bytes32)`<br>`0xa0f078bb` view | `(bytes32)` → `(uint256)` | `aliasBucket(POOL_ID)` | Read alias bucket | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:57` |
| `R` `aliases(uint256)`<br>`0x6a0e97c3` view | `(uint256)` → `(bytes32)` | `aliases(0)` | Read aliases | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:56` |
| `R` `bucketIdentity(bytes32)`<br>`0x92a97dae` view | `(bytes32 pool)` → `(uint256)` | `bucketIdentity(POOL_ID)` | Read bucket identity | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:162` |
| `R` `canonicalAssetCount()`<br>`0x2c814968` view | `()` → `(uint256)` | `canonicalAssetCount()` | Read canonical asset count | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:290` |
| `R` `canonicalBacking(uint256)`<br>`0x2f06c56e` view | `(uint256 index)` → `(address asset, uint256 amount)` | `canonicalBacking(0)` | Read canonical backing | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:291` |
| `R` `canonicalCount()`<br>`0xb01a5f0c` view | `()` → `(uint256)` | `canonicalCount()` | Read canonical count | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:203` |
| `R` `canonicalExport(uint256)`<br>`0xf41c9cb8` view | `(uint256 row)` → `(bytes)` | `canonicalExport(0)` | Read canonical export | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:206` |
| `R` `canonicalValidate()`<br>`0x22c06b41` view | `()` → `()` | `canonicalValidate()` | Validate imported classified backing | Anyone; read-only assertion.<br>`src/ZZZVaultCanonical.sol:322` |
| `R` `mintIdentity(uint256)`<br>`0x681624a9` view | `(uint256 ordinal)` → `(uint256)` | `mintIdentity(1)` | Read mint identity | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:129` |
| `R` `mintPolicyFingerprint()`<br>`0x1eae20e6` view | `()` → `(bytes32)` | `mintPolicyFingerprint()` | Read current mint policy | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:140` |
| `R` `mintPrice()`<br>`0x6817c76c` view | `()` → `(uint256)` | `mintPrice()` | Read mint price | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:132` |
| `R` `mintProceedsRecipient()`<br>`0x782467ca` view | `()` → `(address)` | `mintProceedsRecipient()` | Read mint proceeds recipient | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:135` |
| `R` `originChain()`<br>`0xb87331c8` view | `()` → `(uint256)` | `originChain()` | Read origin chain | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:54` |
| `R` `originVault()`<br>`0xe4cb7575` view | `()` → `(address)` | `originVault()` | Read origin vault | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:55` |
| `R` `validateCancelledRoyaltyHop()`<br>`0xd6de664f` view | `()` → `(address next)` | `validateCancelledRoyaltyHop()` | Validate fixed return hop | Fixed canonical coordinator only; read-only.<br>`onlyHandoff`<br>`src/ZZZVaultCanonical.sol:349` |
| `R` `validateContribution(uint256,uint256,uint256,uint256,uint128,bool)`<br>`0x96c82d15` view | `(uint256 id, uint256 bucket, uint256 inputUSD, uint256 inputTotal, uint128 minimumLiquidity, bool activation)` → `(address, address, uint16)` | `validateContribution(NFT_ID, BUCKET_ID, INPUT_USD, INPUT_TOTAL, MINIMUM_LIQUIDITY, ACTIVATION)` | Read validate contribution | Only actual fixed Vault Budget; read-only.<br>`onlyBudget`<br>`src/ZZZVaultCanonical.sol:104` |
| `R` `validateHolderExit(uint256,address)`<br>`0x6a1d238c` view | `(uint256 id, address migrationCaller)` → `(address token0, address token1)` | `validateHolderExit(BUCKET_ID, MIGRATION_CALLER_ADDRESS)` | Read validate holder exit | Only this fixed Vault's Budget; read-only.<br>`onlyBudget`<br>`src/ZZZVaultCanonical.sol:119` |
| `R` `validateMint(address,uint256,uint256,bytes32)`<br>`0x36208aee` view | `(address caller, uint256 value, uint256 ordinal, bytes32 expectedPolicy)` → `(uint256, address)` | `validateMint(FIXED_NFT_ADDRESS, 0, NEXT_MINT_ORDINAL, ACTIVE_BATCH_FINGERPRINT)` | Read authenticated mint identity | Only fixed Vault; guarded read, not an operator mint endpoint.<br>`onlyVault`<br>`src/ZZZVaultCanonical.sol:150` |
| `R` `validateOwner(uint256,address,bool,bool)`<br>`0xc684283b` view | `(uint256 id, address caller, bool minted, bool activation)` → `(address entry)` | `validateOwner(NFT_ID, CALLER_ADDRESS, MINTED, ACTIVATION)` | Read validate owner | Only the actual fixed Vault migrationBudget helper; read-only.<br>`onlyBudget`<br>`src/ZZZVaultCanonical.sol:96` |
| `R` `vault()`<br>`0xfbfa77cf` view | `()` → `(address)` | `vault()` | Read vault | Anyone; read-only.<br>`src/ZZZVaultCanonical.sol:53` |

**Bound calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `M` `canonicalAccept(uint256,address)`<br>`0x8ab2198f` payable | `(uint256 index, address)` → `()` | `canonicalAccept(0, TARGET_ADDRESS) value=0 wei` | Accept authenticated classified backing | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZVaultCanonical.sol:300` |
| `M` `canonicalActivate()`<br>`0xc16d9d6a` nonpayable | `()` → `()` | `canonicalActivate()` | Activate imported ledger state | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZVaultCanonical.sol:335` |
| `M` `canonicalCapture()`<br>`0x05a42a44` nonpayable | `()` → `()` | `canonicalCapture()` | Capture classified ledger backing | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZVaultCanonical.sol:170` |
| `M` `canonicalImport(uint256,bytes)`<br>`0x546c94fc` nonpayable | `(uint256 row, bytes record)` → `()` | `canonicalImport(0, RECORD)` | Import authenticated accounting row | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZVaultCanonical.sol:228` |
| `M` `canonicalRelease(uint256,address)`<br>`0x583659e4` nonpayable | `(uint256 index, address destination)` → `()` | `canonicalRelease(0, DESTINATION_ADDRESS)` | Release authenticated classified backing | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZVaultCanonical.sol:294` |
| `M` `canonicalRestore(uint256,address)`<br>`0x40c52d64` payable | `(uint256 index, address)` → `()` | `canonicalRestore(0, TARGET_ADDRESS) value=0 wei` | Restore captured source backing | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZVaultCanonical.sol:305` |
| `M` `canonicalSettle()`<br>`0xb3660c24` nonpayable | `()` → `()` | `canonicalSettle()` | Settle captured reward indexes | Only fixed CanonicalHandoff.<br>`onlyHandoff`<br>`src/ZZZVaultCanonical.sol:202` |
| `M` `registerAlias(bytes32,uint256)`<br>`0x1bb65a3c` nonpayable | `(bytes32 pool, uint256 bucket)` → `()` | `registerAlias(POOL_ID, BUCKET_ID)` | Register authenticated local alias | Only fixed Vault.<br>`onlyVault`<br>`src/ZZZVaultCanonical.sol:165` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,address,uint256)`<br>`constructor` nonpayable | `(address controller, address vaultController, uint256 chain)` → `()` | `constructor(CONTROLLER_ADDRESS, VAULT_CONTROLLER_ADDRESS, CHAIN)` | Deploy bound implementation | Deployment only; required creator/controller/parent checks apply before this instance can be bound/sealed.<br>`src/ZZZVaultCanonical.sol:75` |
| `M` `receive()`<br>`receive` payable | `()` → `()` | `receive() value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement | Permissionless raw ETH receipt; spending remains companion/handoff-authenticated.<br>`src/ZZZVaultCanonical.sol:84` |

### ZZZPythPriceFeed

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `MAX_CONFIDENCE_BPS()`<br>`0xc86bf203` view | `()` → `(uint16)` | `MAX_CONFIDENCE_BPS()` | Read max confidence bps | Anyone; read-only.<br>`src/ZZZPythPriceFeed.sol:19` |
| `R` `SOURCE_CALL_GAS()`<br>`0x00e6a635` view | `()` → `(uint256)` | `SOURCE_CALL_GAS()` | Read source call gas | Anyone; read-only.<br>`src/ZZZPythPriceFeed.sol:18` |
| `R` `core()`<br>`0xf2f4eb26` view | `()` → `(address)` | `core()` | Read core | Anyone; read-only.<br>`src/ZZZPythPriceFeed.sol:10` |
| `R` `decimals()`<br>`0x313ce567` view | `()` → `(uint8)` | `decimals()` | Read decimals | Anyone; read-only.<br>`src/ZZZPythPriceFeed.sol:17` |
| `R` `expectedCoreCodeHash()`<br>`0x00a5ae9e` view | `()` → `(bytes32)` | `expectedCoreCodeHash()` | Read expected core code hash | Anyone; read-only.<br>`src/ZZZPythPriceFeed.sol:11` |
| `R` `expectedExponent()`<br>`0x6c6703d7` view | `()` → `(int32)` | `expectedExponent()` | Read expected exponent | Anyone; read-only.<br>`src/ZZZPythPriceFeed.sol:14` |
| `R` `feedId()`<br>`0x4a643499` view | `()` → `(bytes32)` | `feedId()` | Read feed id | Anyone; read-only.<br>`src/ZZZPythPriceFeed.sol:12` |
| `R` `latestRoundData()`<br>`0xfeaf968c` view | `()` → `(uint80 roundId, int256 answer, uint256 startedAt, uint256 updatedAt, uint80 answeredInRound)` | `latestRoundData()` | Read latest round data | Anyone; read-only.<br>`src/ZZZPythPriceFeed.sol:42` |
| `R` `maxAge()`<br>`0x687043c5` view | `()` → `(uint32)` | `maxAge()` | Read max age | Anyone; read-only.<br>`src/ZZZPythPriceFeed.sol:15` |
| `R` `maxConfidenceBps()`<br>`0x267f99bf` view | `()` → `(uint16)` | `maxConfidenceBps()` | Read max confidence bps | Anyone; read-only.<br>`src/ZZZPythPriceFeed.sol:16` |
| `R` `reviewHash()`<br>`0xe85c29ff` view | `()` → `(bytes32)` | `reviewHash()` | Read review hash | Anyone; read-only.<br>`src/ZZZPythPriceFeed.sol:13` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(address,bytes32,bytes32,int32,uint32,uint16,bytes32)`<br>`constructor` nonpayable | `(address source, bytes32 codeHash, bytes32 id, int32 exponent, uint32 age, uint16 confidenceBps, bytes32 review)` → `()` | `constructor(SOURCE_ADDRESS, CODE_HASH, ID, EXPONENT, AGE, CONFIDENCE_BPS, REVIEW)` | Deploy bound implementation | Anyone may deploy; deployment does not admit it to Oracle or qualify upstream proxy/independence.<br>`src/ZZZPythPriceFeed.sol:25` |

### ZZZV4SpotPriceFeed

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `EXECUTION_SOURCE_VERSION()`<br>`0x2f1fdfce` view | `()` → `(uint256)` | `EXECUTION_SOURCE_VERSION()` | Read execution source version | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZV4SpotPriceFeed.sol:31` |
| `R` `SOURCE_CALL_GAS()`<br>`0x00e6a635` view | `()` → `(uint256)` | `SOURCE_CALL_GAS()` | Read upstream gas ceiling | Anyone; read-only.<br>`src/ZZZV4SpotPriceFeed.sol:32` |
| `R` `config()`<br>`0x79502c55` view | `()` → `((address core, bytes32 expectedCoreCodeHash, address stateView, bytes32 expectedStateViewCodeHash, (address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, bytes32 expectedPoolId, address zzz, bytes32 expectedZZZCodeHash, address ethUsdFeed, bytes32 expectedETHFeedCodeHash, uint32 maxETHAge, uint128 minimumLiquidity, bytes32 reviewHash))` | `config()` | Read fixed source configuration | Anyone; read-only.<br>`src/ZZZV4SpotPriceFeed.sol:58` |
| `R` `decimals()`<br>`0x313ce567` view | `()` → `(uint8)` | `decimals()` | Read USD answer precision | Anyone; read-only.<br>`src/ZZZV4SpotPriceFeed.sol:30` |
| `R` `ethFeedDecimals()`<br>`0x787547f8` view | `()` → `(uint8)` | `ethFeedDecimals()` | Read ETH source precision | Anyone; read-only.<br>`src/ZZZV4SpotPriceFeed.sol:29` |
| `R` `executionAsset()`<br>`0x3dbea385` view | `()` → `(address)` | `executionAsset()` | Read execution asset identity | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZV4SpotPriceFeed.sol:59` |
| `R` `executionMarket()`<br>`0xcfe421b2` view | `()` → `(address core, address stateView, bytes32 id, (uint160 sqrtPriceX96, int24 tick, uint24 protocolFee, uint24 lpFee, uint128 liquidity) state)` | `executionMarket()` | Read live reference market | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZV4SpotPriceFeed.sol:140` |
| `R` `executionProof((uint160,int24,uint24,uint24,uint128))`<br>`0x9493c2b8` view | `((uint160 sqrtPriceX96, int24 tick, uint24 protocolFee, uint24 lpFee, uint128 liquidity) captured)` → `(address core, address stateView, bytes32 id, bytes32 currentStateHash, bytes32 capturedRoundHash, uint80 roundId, int256 answer, uint256 startedAt, uint256 updatedAt, uint80 answeredInRound)` | `executionProof(["CAPTURED_SQRT_PRICE_X96", "CAPTURED_TICK", "PROTOCOL_FEE", "LP_FEE", "CAPTURED_LIQUIDITY"])` | Read captured live proof | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZV4SpotPriceFeed.sol:154` |
| `R` `latestRoundData()`<br>`0xfeaf968c` view | `()` → `(uint80, int256, uint256, uint256, uint80)` | `latestRoundData()` | Read composite spot observation | Anyone; read-only.<br>`src/ZZZV4SpotPriceFeed.sol:168` |
| `R` `poolId()`<br>`0x3e0dc34e` view | `()` → `(bytes32)` | `poolId()` | Read reference pool identity | Anyone; read-only.<br>`src/ZZZV4SpotPriceFeed.sol:27` |
| `R` `roundAt((uint160,int24,uint24,uint24,uint128))`<br>`0x041a5fac` view | `((uint160 sqrtPriceX96, int24 tick, uint24 protocolFee, uint24 lpFee, uint128 liquidity) state)` → `(uint80, int256, uint256, uint256, uint80)` | `roundAt(["CAPTURED_SQRT_PRICE_X96", "CAPTURED_TICK", "PROTOCOL_FEE", "LP_FEE", "CAPTURED_LIQUIDITY"])` | Read hypothetical captured round | Anyone; read-only. Public helper output grants no execution authority.<br>`src/ZZZV4SpotPriceFeed.sol:146` |
| `R` `zzzDecimals()`<br>`0xca441101` view | `()` → `(uint8)` | `zzzDecimals()` | Read fixed ZZZ precision | Anyone; read-only.<br>`src/ZZZV4SpotPriceFeed.sol:28` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor((address,bytes32,address,bytes32,(address,address,uint24,int24,address),bytes32,address,bytes32,address,bytes32,uint32,uint128,bytes32))`<br>`constructor` nonpayable | `((address core, bytes32 expectedCoreCodeHash, address stateView, bytes32 expectedStateViewCodeHash, (address currency0, address currency1, uint24 fee, int24 tickSpacing, address hooks) key, bytes32 expectedPoolId, address zzz, bytes32 expectedZZZCodeHash, address ethUsdFeed, bytes32 expectedETHFeedCodeHash, uint32 maxETHAge, uint128 minimumLiquidity, bytes32 reviewHash) c)` → `()` | `constructor(["REFERENCE_CORE_ADDRESS", "REFERENCE_CORE_CODE_HASH", "REFERENCE_STATE_VIEW_ADDRESS", "REFERENCE_STATE_VIEW_CODE_HASH", ["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "REFERENCE_FEE", "REFERENCE_TICK_SPACING", "0x0000000000000000000000000000000000000000"], "REFERENCE_POOL_ID", "ZZZ_ADDRESS", "ZZZ_CODE_HASH", "ETH_USD_FEED_ADDRESS", "ETH_USD_FEED_CODE_HASH", "MAX_ETH_AGE_SECONDS", "MINIMUM_ACTIVE_LIQUIDITY", "REVIEW_HASH"])` | Deploy reviewed spot reader | Anyone may deploy; governance alone may admit it through the existing Oracle policy setter.<br>`src/ZZZV4SpotPriceFeed.sol:41` |

### ZZZActivationAssetsFactory

**User and public calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `P` `create()`<br>`0xefc81a8c` nonpayable | `()` → `(address child)` | `create()` | Create caller-bound helper | Permissionless deployment paid by the caller; production Registry invokes it during construction. This gives no right to configure another Registry or move funds.<br>`src/ZZZActivationAssetsFactory.sol:13` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `access()`<br>`0x71907f17` view | `()` → `(address)` | `access()` | Read access | Read-only; any caller.<br>`src/ZZZActivationAssetsFactory.sol:9` |
| `R` `assetsOf(address)`<br>`0x2c62fa10` view | `(address)` → `(address)` | `assetsOf(TARGET_ADDRESS)` | Read assets of | Read-only; any caller.<br>`src/ZZZActivationAssetsFactory.sol:10` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor()`<br>`constructor` nonpayable | `()` → `()` | `constructor()` | Deploy bound implementation | Deployment only; the production AccessController constructor deploys this fixed factory.<br>`src/ZZZActivationAssetsFactory.sol:12` |

### ZZZRoyaltyFactory

**User and public calls**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `P` `create()`<br>`0xefc81a8c` nonpayable | `()` → `(address receiver)` | `create()` | Create caller-bound helper | Permissionless caller; normal NFT construction uses this path.<br>`src/ZZZRoyaltyFactory.sol:49` |

**Reads**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `R` `CODE_STORAGE_VERSION()`<br>`0x845f54d6` view | `()` → `(uint256)` | `CODE_STORAGE_VERSION()` | Read storage format | Anyone; read-only.<br>`src/ZZZRoyaltyFactory.sol:9` |
| `R` `controller()`<br>`0xf77c4791` view | `()` → `(address)` | `controller()` | Read controller | Anyone; read-only.<br>`src/ZZZRoyaltyFactory.sol:12` |
| `R` `creationCodeLength()`<br>`0x35d27608` view | `()` → `(uint256)` | `creationCodeLength()` | Read creation payload length | Anyone; read-only.<br>`src/ZZZRoyaltyFactory.sol:14` |
| `R` `part0()`<br>`0xb28b0241` view | `()` → `(address)` | `part0()` | Read first data child | Anyone; read-only.<br>`src/ZZZRoyaltyFactory.sol:15` |
| `R` `part0CodeHash()`<br>`0x6f4aa9d7` view | `()` → `(bytes32)` | `part0CodeHash()` | Read first data hash | Anyone; read-only.<br>`src/ZZZRoyaltyFactory.sol:17` |
| `R` `part1()`<br>`0xd83408fb` view | `()` → `(address)` | `part1()` | Read second data child | Anyone; read-only.<br>`src/ZZZRoyaltyFactory.sol:16` |
| `R` `part1CodeHash()`<br>`0x9e362be3` view | `()` → `(bytes32)` | `part1CodeHash()` | Read second data hash | Anyone; read-only.<br>`src/ZZZRoyaltyFactory.sol:18` |
| `R` `royaltyCodeHash()`<br>`0xfed1216b` view | `()` → `(bytes32)` | `royaltyCodeHash()` | Read fixed payload hash | Anyone; read-only.<br>`src/ZZZRoyaltyFactory.sol:13` |

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor()`<br>`constructor` nonpayable | `()` → `()` | `constructor()` | Deploy bound implementation | Deployment only; required creator/controller/parent checks apply before this instance can be bound/sealed.<br>`src/ZZZRoyaltyFactory.sol:21` |

### ZZZRoyaltyCodeData

**Construction and receiving**

| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |
| --- | --- | --- | --- | --- |
| `D` `constructor(bytes)`<br>`constructor` nonpayable | `(bytes data)` → `()` | `constructor(SOURCE_BOUND_CREATION_SLICE)` | Construct fixed code data | Deployment only; the typed Factory constructs both children from its own source bytes.<br>`src/ZZZRoyaltyCodeData.sol:9` |
