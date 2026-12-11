"use client";

import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent } from "@/components/ui/card";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Search, X, UserPlus, Users } from "lucide-react";

interface SearchResult {
	peer_id: string;
	username: string;
	status: string;
	profile_picture?: string;
	connection_status: "not_connected" | "pending" | "connected";
}

interface PeerSearchProps {
	onClose: () => void;
	onConnect?: (peerId: string, username: string) => Promise<void>;
}

export function PeerSearch({ onClose, onConnect }: PeerSearchProps) {
	const [searchQuery, setSearchQuery] = useState("");
	const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
	const [searching, setSearching] = useState(false);
	const [connectingTo, setConnectingTo] = useState<string | null>(null);

	useEffect(() => {
		if (searchQuery.trim()) {
			handleSearch();
		} else {
			setSearchResults([]);
		}
	}, [searchQuery]);

	const handleSearch = async () => {
		setSearching(true);
		try {
			console.log("Searching for peers:", searchQuery);

			// Mock search results for demo
			const mockResults: SearchResult[] = [
				{
					peer_id: "peer_1",
					username: "john_doe",
					status: "online",
					profile_picture: undefined,
					connection_status: "not_connected",
				},
				{
					peer_id: "peer_2",
					username: "jane_smith",
					status: "away",
					profile_picture: undefined,
					connection_status: "pending",
				},
			].filter((peer) =>
				peer.username.toLowerCase().includes(searchQuery.toLowerCase())
			);

			setSearchResults(mockResults);
		} catch (error) {
			console.error("Search failed:", error);
		} finally {
			setSearching(false);
		}
	};

	const handleConnect = async (peerId: string, username: string) => {
		if (!onConnect) return;

		setConnectingTo(peerId);
		try {
			await onConnect(peerId, username);

			// Update the search result to show pending status
			setSearchResults((results) =>
				results.map((result) =>
					result.peer_id === peerId
						? { ...result, connection_status: "pending" }
						: result
				)
			);
		} catch (error) {
			console.error("Failed to send connection request:", error);
		} finally {
			setConnectingTo(null);
		}
	};

	const getStatusColor = (status: string) => {
		switch (status) {
			case "online":
				return "bg-green-500";
			case "away":
				return "bg-yellow-500";
			case "offline":
				return "bg-gray-400";
			default:
				return "bg-gray-400";
		}
	};

	const getConnectionButton = (peer: SearchResult) => {
		if (peer.connection_status === "connected") {
			return <Badge variant="secondary">Connected</Badge>;
		}

		if (peer.connection_status === "pending") {
			return <Badge variant="outline">Pending</Badge>;
		}

		return (
			<Button
				size="sm"
				onClick={() => handleConnect(peer.peer_id, peer.username)}
				disabled={connectingTo === peer.peer_id}
				className="bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700">
				{connectingTo === peer.peer_id ? (
					"Connecting..."
				) : (
					<>
						<UserPlus className="w-4 h-4 mr-1" />
						Connect
					</>
				)}
			</Button>
		);
	};

	return (
		<div className="h-full flex flex-col">
			<motion.div
				initial={{ opacity: 0, y: -20 }}
				animate={{ opacity: 1, y: 0 }}
				className="p-4 border-b border-slate-200 dark:border-slate-700">
				<div className="flex items-center justify-between mb-4">
					<h2 className="text-lg font-semibold text-slate-900 dark:text-white flex items-center">
						<Users className="w-5 h-5 mr-2" />
						Find Peers
					</h2>
					<Button variant="ghost" size="sm" onClick={onClose}>
						<X className="w-4 h-4" />
					</Button>
				</div>

				<div className="relative">
					<Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
					<Input
						placeholder="Search by username or peer ID..."
						className="pl-10"
						value={searchQuery}
						onChange={(e) => setSearchQuery(e.target.value)}
					/>
				</div>
			</motion.div>

			<div className="flex-1 overflow-y-auto p-4">
				{!searchQuery.trim() ? (
					<div className="text-center py-12">
						<Search className="w-16 h-16 text-slate-400 mx-auto mb-4" />
						<h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-2">
							Discover New Peers
						</h3>
						<p className="text-slate-600 dark:text-slate-400 mb-6">
							Search for peers by username or peer ID to expand your network
						</p>
					</div>
				) : searching ? (
					<div className="space-y-4">
						{[...Array(3)].map((_, i) => (
							<div key={i} className="animate-pulse">
								<div className="bg-slate-200 dark:bg-slate-700 rounded-lg h-20" />
							</div>
						))}
					</div>
				) : searchResults.length === 0 ? (
					<div className="text-center py-12">
						<Users className="w-16 h-16 text-slate-400 mx-auto mb-4" />
						<h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-2">
							No Peers Found
						</h3>
						<p className="text-slate-600 dark:text-slate-400">
							No peers found matching "{searchQuery}". Try a different search
							term.
						</p>
					</div>
				) : (
					<div className="space-y-3">
						{searchResults.map((peer, index) => (
							<motion.div
								key={peer.peer_id}
								initial={{ opacity: 0, y: 20 }}
								animate={{ opacity: 1, y: 0 }}
								transition={{ delay: index * 0.1 }}>
								<Card className="hover:shadow-md transition-shadow">
									<CardContent className="p-4">
										<div className="flex items-center space-x-4">
											<div className="relative">
												<Avatar className="w-12 h-12">
													<AvatarImage
														src={peer.profile_picture || "/placeholder.svg"}
													/>
													<AvatarFallback className="bg-gradient-to-r from-blue-500 to-purple-600 text-white">
														{peer.username.substring(0, 2).toUpperCase()}
													</AvatarFallback>
												</Avatar>
												<div
													className={`absolute -bottom-1 -right-1 w-4 h-4 rounded-full border-2 border-white dark:border-slate-800 ${getStatusColor(
														peer.status
													)}`}
												/>
											</div>

											<div className="flex-1 min-w-0">
												<h3 className="font-semibold text-slate-900 dark:text-white">
													{peer.username}
												</h3>
												<p className="text-sm text-slate-600 dark:text-slate-400">
													ID: {peer.peer_id.substring(0, 16)}...
												</p>
												<p className="text-xs text-slate-500 capitalize">
													{peer.status}
												</p>
											</div>

											<div className="flex items-center space-x-2">
												{getConnectionButton(peer)}
											</div>
										</div>
									</CardContent>
								</Card>
							</motion.div>
						))}
					</div>
				)}
			</div>
		</div>
	);
}
