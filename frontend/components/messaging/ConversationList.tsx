"use client";

import { motion } from "framer-motion";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { MessageCircle } from "lucide-react";

interface Peer {
	peer_id: string;
	username: string;
	status: string;
	profile_picture?: string;
	last_seen?: string;
}

interface Message {
	message_id: string;
	content: string;
	message_type: "text" | "file";
	timestamp: string;
	sender_id: string;
}

interface ConversationListProps {
	searchQuery?: string;
	selectedContact?: Peer | null;
	onContactSelect: (contact: Peer) => void;
	peers?: Peer[];
	messages?: { [peerId: string]: Message[] };
	unreadCounts?: { [peerId: string]: number };
}

export function ConversationList({
	searchQuery = "",
	selectedContact,
	onContactSelect,
	peers = [],
	messages = {},
	unreadCounts = {},
}: ConversationListProps) {
	const filteredPeers = peers.filter((peer) =>
		peer.username.toLowerCase().includes(searchQuery.toLowerCase())
	);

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

	if (filteredPeers.length === 0) {
		return (
			<div className="p-4 h-full flex items-center justify-center">
				<div className="text-center">
					<MessageCircle className="w-12 h-12 text-slate-400 mx-auto mb-4" />
					<p className="text-slate-600 dark:text-slate-400">
						{searchQuery ? "No conversations found" : "No conversations yet"}
					</p>
					<p className="text-sm text-slate-500">
						{searchQuery
							? "Try a different search term"
							: "Connect with peers to start chatting"}
					</p>
				</div>
			</div>
		);
	}

	return (
		<div className="p-4 space-y-2 h-full overflow-y-auto">
			{filteredPeers.map((contact, index) => {
				const unreadCount = unreadCounts[contact.peer_id] || 0;
				const lastMessage = messages[contact.peer_id]?.slice(-1)[0];

				return (
					<motion.div
						key={contact.peer_id}
						initial={{ opacity: 0, y: 20 }}
						animate={{ opacity: 1, y: 0 }}
						transition={{ delay: index * 0.05 }}
						onClick={() => onContactSelect(contact)}
						className={`p-3 rounded-lg cursor-pointer transition-all duration-200 ${
							selectedContact?.peer_id === contact.peer_id
								? "bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800"
								: "hover:bg-slate-50 dark:hover:bg-slate-700"
						}`}>
						<div className="flex items-center space-x-3">
							<div className="relative">
								<Avatar className="w-12 h-12">
									<AvatarImage
										src={contact.profile_picture || "/placeholder.svg"}
									/>
									<AvatarFallback className="bg-gradient-to-r from-blue-500 to-purple-600 text-white">
										{contact.username.substring(0, 2).toUpperCase()}
									</AvatarFallback>
								</Avatar>
								<div
									className={`absolute -bottom-1 -right-1 w-4 h-4 rounded-full border-2 border-white dark:border-slate-800 ${getStatusColor(
										contact.status
									)}`}
								/>
							</div>
							<div className="flex-1 min-w-0">
								<div className="flex items-center justify-between">
									<h3 className="font-semibold text-slate-900 dark:text-white truncate">
										{contact.username}
									</h3>
									<div className="flex items-center space-x-2">
										{lastMessage && (
											<span className="text-xs text-slate-500">
												{new Date(lastMessage.timestamp).toLocaleTimeString(
													[],
													{
														hour: "2-digit",
														minute: "2-digit",
													}
												)}
											</span>
										)}
										{unreadCount > 0 && (
											<Badge className="bg-blue-500 text-white text-xs px-2 py-1">
												{unreadCount}
											</Badge>
										)}
									</div>
								</div>
								<p className="text-sm text-slate-600 dark:text-slate-400 truncate">
									{lastMessage ? (
										lastMessage.message_type === "file" ? (
											<span className="flex items-center">
												📎 {lastMessage.content}
											</span>
										) : (
											lastMessage.content
										)
									) : (
										`${
											contact.status === "online"
												? "Online"
												: `Last seen ${contact.last_seen || "unknown"}`
										}`
									)}
								</p>
							</div>
						</div>
					</motion.div>
				);
			})}
		</div>
	);
}
