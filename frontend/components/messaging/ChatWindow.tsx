"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { MessageList } from "./MessageList";
import { MessageInput } from "./MessageInput";
import { TypingIndicator } from "./TypingIndicator";
import { Phone, Video, Info, MoreVertical, MessageCircle } from "lucide-react";

interface ChatWindowProps {
	contact: any;
	messages: any[];
	onSendMessage: (content: string, type?: "text" | "file") => void;
	currentUser: any;
}
const defaultAvatars = [
	"/avatars/default1.png",
	"/avatars/default2.png",
	"/avatars/default3.png",
];

const fallbackAvatar =
	defaultAvatars[Math.floor(Math.random() * defaultAvatars.length)];

export function ChatWindow({
	contact,
	messages,
	onSendMessage,
	currentUser,
}: ChatWindowProps) {
	const [isTyping, setIsTyping] = useState(false);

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

	return (
		<>
			{/* Chat Header */}
			<motion.div
				initial={{ y: -50 }}
				animate={{ y: 0 }}
				className="bg-white dark:bg-slate-800 border-b border-slate-200 dark:border-slate-700 p-4">
				<div className="flex items-center justify-between">
					<div className="flex items-center space-x-3">
						<div className="relative">
							<Avatar className="w-10 h-10">
								<AvatarImage
									src={contact?.profile_picture || "/dummy-avatar.png"} // ✅ Fallback logo
								/>
								<AvatarFallback className="bg-gradient-to-r from-blue-500 to-purple-600 text-white">
									{contact?.username?.substring(0, 2).toUpperCase() || "??"}
								</AvatarFallback>
							</Avatar>

							<div
								className={`absolute -bottom-1 -right-1 w-3 h-3 rounded-full border-2 border-white dark:border-slate-800 ${getStatusColor(
									contact?.status
								)}`}
							/>
						</div>
						<div>
							<h2 className="font-semibold text-slate-900 dark:text-white">
								{contact?.username || "Unknown User"}
							</h2>
							<p className="text-sm text-slate-600 dark:text-slate-400">
								{contact?.status === "online"
									? "Online"
									: `Last seen ${contact?.last_seen || "N/A"}`}
							</p>
						</div>
					</div>

					<div className="flex items-center space-x-2">
						<Button variant="ghost" size="sm" title="Voice Call">
							<Phone className="w-5 h-5" />
						</Button>
						<Button variant="ghost" size="sm" title="Video Call">
							<Video className="w-5 h-5" />
						</Button>
						<Button variant="ghost" size="sm" title="Contact Info">
							<Info className="w-5 h-5" />
						</Button>
						<Button variant="ghost" size="sm" title="More Options">
							<MoreVertical className="w-5 h-5" />
						</Button>
					</div>
				</div>
			</motion.div>

			{/* Messages Area */}
			{/* <div className="flex-1 overflow-y-auto bg-slate-50 dark:bg-slate-900">
				{messages.length === 0 ? (
					<div className="flex items-center justify-center h-full">
						<div className="text-center">
							<MessageCircle className="w-16 h-16 text-slate-400 mx-auto mb-4" />
							<p className="text-slate-600 dark:text-slate-400 mb-2">
								No messages yet
							</p>
							<p className="text-sm text-slate-500">
								Start a conversation with {contact?.username || "Unknown User"}
							</p>
						</div>
					</div>
				) : (
					<MessageList messages={messages} currentUser={currentUser} />
				)}
				{isTyping && <TypingIndicator />}
			</div> */}
			<div className="flex-1 overflow-y-auto bg-slate-50 dark:bg-slate-900">
				{(messages?.length ?? 0) === 0 ? (
					<div className="flex items-center justify-center h-full">
						<div className="text-center">
							<MessageCircle className="w-16 h-16 text-slate-400 mx-auto mb-4" />
							<p className="text-slate-600 dark:text-slate-400 mb-2">
								No messages yet
							</p>
							<p className="text-sm text-slate-500">
								Start a conversation with {contact?.username || "Unknown User"}
							</p>
						</div>
					</div>
				) : (
					<MessageList messages={messages} currentUser={currentUser} />
				)}
				{isTyping && <TypingIndicator />}
			</div>

			{/* Message Input */}
			<MessageInput onSendMessage={onSendMessage} />
		</>
	);
}
