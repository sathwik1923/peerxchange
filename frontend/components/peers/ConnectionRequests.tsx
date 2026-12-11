"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Check, X, Bell, Clock } from "lucide-react";

interface ConnectionRequest {
	request_id: string;
	sender_username: string;
	sender_profile_picture?: string;
	created_at: string;
}

interface ConnectionRequestsProps {
	onClose: () => void;
	connectionRequests?: ConnectionRequest[];
	onAcceptRequest?: (
		requestId: string,
		senderUsername: string
	) => Promise<void>;
	onRejectRequest?: (
		requestId: string,
		senderUsername: string
	) => Promise<void>;
}

export function ConnectionRequests({
	onClose,
	connectionRequests = [],
	onAcceptRequest,
	onRejectRequest,
}: ConnectionRequestsProps) {
	const [processingRequest, setProcessingRequest] = useState<string | null>(
		null
	);

	const handleAcceptRequest = async (
		requestId: string,
		senderUsername: string
	) => {
		if (!onAcceptRequest) return;

		setProcessingRequest(requestId);
		try {
			await onAcceptRequest(requestId, senderUsername);
			console.log("Accepted connection request:", requestId);
		} catch (error) {
			console.error("Failed to accept connection request:", error);
		} finally {
			setProcessingRequest(null);
		}
	};

	const handleRejectRequest = async (
		requestId: string,
		senderUsername: string
	) => {
		if (!onRejectRequest) return;

		setProcessingRequest(requestId);
		try {
			await onRejectRequest(requestId, senderUsername);
			console.log("Rejected connection request:", requestId);
		} catch (error) {
			console.error("Failed to reject connection request:", error);
		} finally {
			setProcessingRequest(null);
		}
	};

	const formatTimeAgo = (timestamp: string) => {
		const now = new Date();
		const time = new Date(timestamp);
		const diffInMinutes = Math.floor(
			(now.getTime() - time.getTime()) / (1000 * 60)
		);

		if (diffInMinutes < 1) return "Just now";
		if (diffInMinutes < 60) return `${diffInMinutes}m ago`;
		if (diffInMinutes < 1440) return `${Math.floor(diffInMinutes / 60)}h ago`;
		return `${Math.floor(diffInMinutes / 1440)}d ago`;
	};

	return (
		<div className="h-full flex flex-col">
			<motion.div
				initial={{ opacity: 0, y: -20 }}
				animate={{ opacity: 1, y: 0 }}
				className="p-4 border-b border-slate-200 dark:border-slate-700">
				<div className="flex items-center justify-between">
					<h2 className="text-lg font-semibold text-slate-900 dark:text-white flex items-center">
						<Bell className="w-5 h-5 mr-2" />
						Connection Requests
						{connectionRequests.length > 0 && (
							<Badge className="ml-2 bg-blue-500">
								{connectionRequests.length}
							</Badge>
						)}
					</h2>
					<Button variant="ghost" size="sm" onClick={onClose}>
						<X className="w-4 h-4" />
					</Button>
				</div>
			</motion.div>

			<div className="flex-1 overflow-y-auto p-4">
				{connectionRequests.length === 0 ? (
					<div className="text-center py-12">
						<Bell className="w-16 h-16 text-slate-400 mx-auto mb-4" />
						<h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-2">
							No Connection Requests
						</h3>
						<p className="text-slate-600 dark:text-slate-400">
							You don't have any pending connection requests at the moment.
						</p>
					</div>
				) : (
					<div className="space-y-3">
						{connectionRequests.map((request, index) => (
							<motion.div
								key={request.request_id}
								initial={{ opacity: 0, y: 20 }}
								animate={{ opacity: 1, y: 0 }}
								transition={{ delay: index * 0.1 }}>
								<Card className="hover:shadow-md transition-shadow">
									<CardContent className="p-4">
										<div className="flex items-center space-x-4">
											<Avatar className="w-12 h-12">
												<AvatarImage
													src={
														request.sender_profile_picture || "/placeholder.svg"
													}
												/>
												<AvatarFallback className="bg-gradient-to-r from-blue-500 to-purple-600 text-white">
													{request.sender_username
														?.substring(0, 2)
														.toUpperCase() || "U"}
												</AvatarFallback>
											</Avatar>

											<div className="flex-1 min-w-0">
												<h3 className="font-semibold text-slate-900 dark:text-white">
													{request.sender_username}
												</h3>
												<p className="text-sm text-slate-600 dark:text-slate-400">
													wants to connect with you
												</p>
												<div className="flex items-center space-x-2 mt-1">
													<Clock className="w-3 h-3 text-slate-400" />
													<span className="text-xs text-slate-500">
														{formatTimeAgo(request.created_at)}
													</span>
												</div>
											</div>

											<div className="flex items-center space-x-2">
												<Button
													size="sm"
													onClick={() =>
														handleAcceptRequest(
															request.request_id,
															request.sender_username
														)
													}
													disabled={processingRequest === request.request_id}
													className="bg-green-500 hover:bg-green-600 text-white">
													{processingRequest === request.request_id ? (
														"Processing..."
													) : (
														<>
															<Check className="w-4 h-4 mr-1" />
															Accept
														</>
													)}
												</Button>
												<Button
													size="sm"
													variant="outline"
													onClick={() =>
														handleRejectRequest(
															request.request_id,
															request.sender_username
														)
													}
													disabled={processingRequest === request.request_id}
													className="text-red-600 border-red-200 hover:bg-red-50 dark:hover:bg-red-900/20">
													<X className="w-4 h-4 mr-1" />
													Reject
												</Button>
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
