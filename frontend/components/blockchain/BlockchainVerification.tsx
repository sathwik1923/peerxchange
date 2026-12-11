"use client";

import { useState, useEffect } from "react";
import {
	Card,
	CardContent,
	CardDescription,
	CardHeader,
	CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
	Shield,
	XCircle,
	Search,
	Activity,
	TrendingUp,
	Database,
	Network,
} from "lucide-react";
import { apiService } from "../../services/api";

interface BlockDetails {
	hash: string;
	previousHash: string;
	merkleRoot: string;
	timestamp: string;
	transactions: any[];
	nonce: number;
	difficulty: number;
}

interface MerkleProof {
	transactionId: string;
	proof: string[];
	isValid: boolean;
}

interface ChainMetrics {
	totalBlocks: number;
	totalTransactions: number;
	averageBlockTime: number;
	chainSize: number;
	networkHashRate: number;
	difficulty: number;
	lastBlockTime: string;
}

export default function BlockchainVerification() {
	const [blockDetails, setBlockDetails] = useState<BlockDetails | null>(null);
	const [merkleProof, setMerkleProof] = useState<MerkleProof | null>(null);
	const [chainMetrics, setChainMetrics] = useState<ChainMetrics | null>(null);
	const [loading, setLoading] = useState(false);
	const [error, setError] = useState<string | null>(null);
	const [blockHash, setBlockHash] = useState("");
	const [transactionId, setTransactionId] = useState("");

	useEffect(() => {
		loadChainMetrics();
	}, []);

	const loadChainMetrics = async () => {
		try {
			const metrics = await apiService.getChainMetrics();
			setChainMetrics(metrics);
		} catch (err) {
			console.error("Failed to load chain metrics:", err);
		}
	};

	const getBlockDetails = async () => {
		if (!blockHash) return;

		try {
			setLoading(true);
			setError(null);
			const details = await apiService.getBlockDetails(blockHash);
			setBlockDetails(details);
		} catch (err) {
			setError("Failed to get block details");
			console.error(err);
		} finally {
			setLoading(false);
		}
	};

	const getMerkleProof = async () => {
		if (!transactionId || !blockHash) return;

		try {
			setLoading(true);
			setError(null);
			const proof = await apiService.getMerkleProof(transactionId, blockHash);

			// Verify the proof
			const verification = await apiService.verifyTransaction(
				transactionId,
				proof.proof
			);

			setMerkleProof({
				transactionId,
				proof: proof.proof,
				isValid: verification.is_valid,
			});
		} catch (err) {
			setError("Failed to get Merkle proof");
			console.error(err);
		} finally {
			setLoading(false);
		}
	};

	const verifyBlockchain = async () => {
		try {
			setLoading(true);
			setError(null);
			const result = await apiService.verifyBlockchain();

			if (result.is_valid) {
				setError(null);
			} else {
				setError(
					`Blockchain verification failed: ${result.errors?.join(", ")}`
				);
			}
		} catch (err) {
			setError("Failed to verify blockchain");
			console.error(err);
		} finally {
			setLoading(false);
		}
	};

	return (
		<div className="space-y-6">
			<Card>
				<CardHeader>
					<CardTitle className="flex items-center gap-2">
						<Shield className="h-5 w-5" />
						Blockchain Verification Tools
					</CardTitle>
					<CardDescription>
						Advanced tools for blockchain verification and analysis
					</CardDescription>
				</CardHeader>
			</Card>

			{error && (
				<Alert variant="destructive">
					<XCircle className="h-4 w-4" />
					<AlertDescription>{error}</AlertDescription>
				</Alert>
			)}

			<Tabs defaultValue="metrics" className="space-y-4">
				<TabsList>
					<TabsTrigger value="metrics">Chain Metrics</TabsTrigger>
					<TabsTrigger value="blocks">Block Details</TabsTrigger>
					<TabsTrigger value="merkle">Merkle Proofs</TabsTrigger>
					<TabsTrigger value="verify">Full Verification</TabsTrigger>
				</TabsList>

				<TabsContent value="metrics" className="space-y-4">
					<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
						<Card>
							<CardContent className="p-4">
								<div className="flex items-center gap-2">
									<Database className="h-4 w-4 text-blue-500" />
									<div>
										<p className="text-sm text-muted-foreground">
											Total Blocks
										</p>
										<p className="text-2xl font-bold">
											{chainMetrics?.totalBlocks || 0}
										</p>
									</div>
								</div>
							</CardContent>
						</Card>

						<Card>
							<CardContent className="p-4">
								<div className="flex items-center gap-2">
									<Activity className="h-4 w-4 text-green-500" />
									<div>
										<p className="text-sm text-muted-foreground">
											Transactions
										</p>
										<p className="text-2xl font-bold">
											{chainMetrics?.totalTransactions || 0}
										</p>
									</div>
								</div>
							</CardContent>
						</Card>

						<Card>
							<CardContent className="p-4">
								<div className="flex items-center gap-2">
									<TrendingUp className="h-4 w-4 text-purple-500" />
									<div>
										<p className="text-sm text-muted-foreground">
											Avg Block Time
										</p>
										<p className="text-2xl font-bold">
											{chainMetrics?.averageBlockTime || 0}s
										</p>
									</div>
								</div>
							</CardContent>
						</Card>

						<Card>
							<CardContent className="p-4">
								<div className="flex items-center gap-2">
									<Network className="h-4 w-4 text-orange-500" />
									<div>
										<p className="text-sm text-muted-foreground">Difficulty</p>
										<p className="text-2xl font-bold">
											{chainMetrics?.difficulty || 0}
										</p>
									</div>
								</div>
							</CardContent>
						</Card>
					</div>

					<Card>
						<CardHeader>
							<CardTitle>Chain Statistics</CardTitle>
						</CardHeader>
						<CardContent>
							<div className="grid grid-cols-1 md:grid-cols-2 gap-4">
								<div>
									<p className="text-sm text-muted-foreground mb-1">
										Chain Size
									</p>
									<p className="text-lg font-semibold">
										{chainMetrics?.chainSize || 0} bytes
									</p>
								</div>
								<div>
									<p className="text-sm text-muted-foreground mb-1">
										Network Hash Rate
									</p>
									<p className="text-lg font-semibold">
										{chainMetrics?.networkHashRate || 0} H/s
									</p>
								</div>
								<div>
									<p className="text-sm text-muted-foreground mb-1">
										Last Block
									</p>
									<p className="text-lg font-semibold">
										{chainMetrics?.lastBlockTime
											? new Date(chainMetrics.lastBlockTime).toLocaleString()
											: "N/A"}
									</p>
								</div>
							</div>
						</CardContent>
					</Card>
				</TabsContent>

				<TabsContent value="blocks" className="space-y-4">
					<Card>
						<CardHeader>
							<CardTitle>Block Inspector</CardTitle>
							<CardDescription>
								Examine detailed information about specific blocks
							</CardDescription>
						</CardHeader>
						<CardContent className="space-y-4">
							<div className="flex items-center gap-2">
								<Input
									placeholder="Enter block hash..."
									value={blockHash}
									onChange={(e) => setBlockHash(e.target.value)}
									className="flex-1"
								/>
								<Button
									onClick={getBlockDetails}
									disabled={!blockHash || loading}>
									<Search className="h-4 w-4 mr-2" />
									Inspect Block
								</Button>
							</div>

							{blockDetails && (
								<div className="border rounded-lg p-4 space-y-4">
									<div className="flex items-center justify-between">
										<h3 className="font-medium">Block Details</h3>
										<Badge variant="outline">
											{blockDetails.transactions.length} transactions
										</Badge>
									</div>

									<div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
										<div>
											<p>
												<strong>Hash:</strong>
											</p>
											<p className="font-mono text-xs break-all">
												{blockDetails.hash}
											</p>
										</div>
										<div>
											<p>
												<strong>Previous Hash:</strong>
											</p>
											<p className="font-mono text-xs break-all">
												{blockDetails.previousHash}
											</p>
										</div>
										<div>
											<p>
												<strong>Merkle Root:</strong>
											</p>
											<p className="font-mono text-xs break-all">
												{blockDetails.merkleRoot}
											</p>
										</div>
										<div>
											<p>
												<strong>Timestamp:</strong>
											</p>
											<p>{new Date(blockDetails.timestamp).toLocaleString()}</p>
										</div>
										<div>
											<p>
												<strong>Nonce:</strong> {blockDetails.nonce}
											</p>
											<p>
												<strong>Difficulty:</strong> {blockDetails.difficulty}
											</p>
										</div>
									</div>

									<div>
										<h4 className="font-medium mb-2">Transactions</h4>
										<div className="space-y-2 max-h-60 overflow-y-auto">
											{blockDetails.transactions.map((tx, index) => (
												<div
													key={index}
													className="bg-gray-50 p-2 rounded text-xs">
													<p className="font-mono">{tx.id || tx.hash}</p>
												</div>
											))}
										</div>
									</div>
								</div>
							)}
						</CardContent>
					</Card>
				</TabsContent>

				<TabsContent value="merkle" className="space-y-4">
					<Card>
						<CardHeader>
							<CardTitle>Merkle Proof Verification</CardTitle>
							<CardDescription>
								Generate and verify Merkle proofs for transactions
							</CardDescription>
						</CardHeader>
						<CardContent className="space-y-4">
							<div className="grid grid-cols-1 md:grid-cols-2 gap-4">
								<Input
									placeholder="Transaction ID..."
									value={transactionId}
									onChange={(e) => setTransactionId(e.target.value)}
								/>
								<Input
									placeholder="Block hash..."
									value={blockHash}
									onChange={(e) => setBlockHash(e.target.value)}
								/>
							</div>

							<Button
								onClick={getMerkleProof}
								disabled={!transactionId || !blockHash || loading}
								className="w-full">
								<Shield className="h-4 w-4 mr-2" />
								Generate & Verify Proof
							</Button>

							{merkleProof && (
								<div className="border rounded-lg p-4 space-y-4">
									<div className="flex items-center justify-between">
										<h3 className="font-medium">Merkle Proof Result</h3>
										<Badge
											variant={merkleProof.isValid ? "default" : "destructive"}>
											{merkleProof.isValid ? "Valid" : "Invalid"}
										</Badge>
									</div>

									<div className="space-y-2">
										<div>
											<p className="text-sm font-medium">Transaction ID:</p>
											<p className="font-mono text-xs break-all">
												{merkleProof.transactionId}
											</p>
										</div>

										<div>
											<p className="text-sm font-medium">Proof Path:</p>
											<div className="space-y-1">
												{merkleProof.proof.map((hash, index) => (
													<div key={index} className="bg-gray-50 p-2 rounded">
														<span className="text-xs text-muted-foreground">
															Step {index + 1}:
														</span>
														<p className="font-mono text-xs break-all">
															{hash}
														</p>
													</div>
												))}
											</div>
										</div>
									</div>
								</div>
							)}
						</CardContent>
					</Card>
				</TabsContent>

				<TabsContent value="verify" className="space-y-4">
					<Card>
						<CardHeader>
							<CardTitle>Full Blockchain Verification</CardTitle>
							<CardDescription>
								Perform comprehensive blockchain integrity verification
							</CardDescription>
						</CardHeader>
						<CardContent className="space-y-4">
							<Button
								onClick={verifyBlockchain}
								disabled={loading}
								className="w-full"
								size="lg">
								<Shield className="h-4 w-4 mr-2" />
								{loading ? "Verifying..." : "Start Full Verification"}
							</Button>

							<div className="text-sm text-muted-foreground">
								<p>This will verify:</p>
								<ul className="list-disc list-inside ml-4 mt-2">
									<li>Block hash integrity</li>
									<li>Merkle tree consistency</li>
									<li>Transaction signatures</li>
									<li>Chain continuity</li>
									<li>Consensus rules compliance</li>
								</ul>
							</div>
						</CardContent>
					</Card>
				</TabsContent>
			</Tabs>
		</div>
	);
}
