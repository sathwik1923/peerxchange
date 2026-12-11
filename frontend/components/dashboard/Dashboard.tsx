"use client";

import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
	Users,
	MessageSquare,
	Files,
	Shield,
	Activity,
	Globe,
	UserPlus,
	Upload,
	Eye,
} from "lucide-react";
import { ConversationList } from "../messaging/ConversationList";
import { ChatWindow } from "../messaging/ChatWindow";
import { FileList } from "../files/FileList";
import { FileUpload } from "../files/FileUpload";
import { GroupList } from "../groups/GroupList";
import { GroupCreation } from "../groups/GroupCreation";
import { PeerSearch } from "../peers/PeerSearch";
import { ConnectionRequests } from "../peers/ConnectionRequests";
import { ConnectionStatus } from "./ConnectionStatus";

interface User {
	username: string;
	peer_id: string;
	status: string;
}

interface NetworkStats {
	blockchain_height?: number;
	total_users?: number;
	online_users?: number;
	network_health?: string;
	total_messages?: number;
}

interface DashboardProps {
	user?: User;
	networkStats?: NetworkStats;
	files?: {
		myFiles: any[];
		sharedFiles: any[];
	};
	peers?: any[];
	groups?: any[];
	messages?: { [peerId: string]: any[] };
	unreadCounts?: { [peerId: string]: number };
	connectionRequests?: any[];
	conversations?: any[];
	recentEvents?: any[];
}

export function Dashboard({
	user = { username: "User", peer_id: "unknown", status: "offline" },
	networkStats = {},
	files = { myFiles: [], sharedFiles: [] },
	peers = [],
	groups = [],
	messages = {},
	unreadCounts = {},
	connectionRequests = [],
	conversations = [],
	recentEvents = [],
}: DashboardProps) {
	const [activeTab, setActiveTab] = useState("overview");
	const [showFileUpload, setShowFileUpload] = useState(false);
	const [showGroupCreation, setShowGroupCreation] = useState(false);
	const [selectedContact, setSelectedContact] = useState(null);

	useEffect(() => {
		// Load initial data when dashboard mounts
		if (user) {
			console.log("Dashboard loaded for user:", user.username);
		}
	}, [user]);

	const formatFileSize = (bytes: number) => {
		if (bytes === 0) return "0 Bytes";
		const k = 1024;
		const sizes = ["Bytes", "KB", "MB", "GB"];
		const i = Math.floor(Math.log(bytes) / Math.log(k));
		return (
			Number.parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i]
		);
	};

	const totalFileSize = files.myFiles.reduce(
		(total, file) => total + (file.file_size || 0),
		0
	);

	const handleFileUpload = async (
		file: File,
		isPublic: boolean,
		sharedWith: string[]
	) => {
		console.log("Uploading file:", file.name, { isPublic, sharedWith });
		// Handle file upload logic here
	};

	const handleCreateGroup = async (groupData: {
		name: string;
		description: string;
		members: string[];
	}) => {
		console.log("Creating group:", groupData);
		// Handle group creation logic here
	};

	const handleSendMessage = (content: string, type = "text") => {
		console.log("Sending message:", content, type);
		// Handle message sending logic here
	};

	return (
		<div className="h-full flex flex-col">
			{/* Header with User Info */}
			<div className="p-6 border-b border-slate-200 dark:border-slate-700">
				<div className="flex items-center justify-between">
					<div className="flex items-center space-x-4">
						<div className="w-12 h-12 bg-gradient-to-r from-blue-500 to-purple-600 rounded-full flex items-center justify-center">
							<span className="text-white font-bold text-lg">
								{user?.username?.charAt(0).toUpperCase() || "U"}
							</span>
						</div>
						<div>
							<h1 className="text-2xl font-bold text-slate-900 dark:text-white">
								Welcome back, {user?.username || "User"}!
							</h1>
							<div className="flex items-center space-x-4 text-sm text-slate-600 dark:text-slate-400">
								<span>Peer ID: {user?.peer_id?.slice(0, 16)}...</span>
								<Badge
									variant={user?.status === "online" ? "default" : "secondary"}>
									{user?.status || "offline"}
								</Badge>
							</div>
						</div>
					</div>
					<ConnectionStatus />
				</div>
			</div>

			{/* Main Content */}
			<div className="flex-1 overflow-hidden">
				<Tabs
					value={activeTab}
					onValueChange={setActiveTab}
					className="h-full flex flex-col">
					<TabsList className="grid w-full grid-cols-7 mx-6 mt-4">
						<TabsTrigger value="overview">Overview</TabsTrigger>
						<TabsTrigger value="messaging">Messages</TabsTrigger>
						<TabsTrigger value="files">Files</TabsTrigger>
						<TabsTrigger value="groups">Groups</TabsTrigger>
						<TabsTrigger value="peers">Peers</TabsTrigger>
						<TabsTrigger value="blockchain">Blockchain</TabsTrigger>
						<TabsTrigger value="verification">Verification</TabsTrigger>
					</TabsList>

					<div className="flex-1 overflow-hidden">
						<TabsContent
							value="overview"
							className="h-full p-6 overflow-y-auto">
							<div className="space-y-6">
								{/* Quick Stats */}
								<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
									<Card>
										<CardContent className="p-6">
											<div className="flex items-center space-x-2">
												<Users className="w-8 h-8 text-blue-500" />
												<div>
													<p className="text-2xl font-bold">{peers.length}</p>
													<p className="text-sm text-slate-600 dark:text-slate-400">
														Connected Peers
													</p>
												</div>
											</div>
										</CardContent>
									</Card>

									<Card>
										<CardContent className="p-6">
											<div className="flex items-center space-x-2">
												<MessageSquare className="w-8 h-8 text-green-500" />
												<div>
													<p className="text-2xl font-bold">
														{conversations.length}
													</p>
													<p className="text-sm text-slate-600 dark:text-slate-400">
														Conversations
													</p>
												</div>
											</div>
										</CardContent>
									</Card>

									<Card>
										<CardContent className="p-6">
											<div className="flex items-center space-x-2">
												<Files className="w-8 h-8 text-purple-500" />
												<div>
													<p className="text-2xl font-bold">
														{files.myFiles.length}
													</p>
													<p className="text-sm text-slate-600 dark:text-slate-400">
														My Files
													</p>
												</div>
											</div>
										</CardContent>
									</Card>

									<Card>
										<CardContent className="p-6">
											<div className="flex items-center space-x-2">
												<Shield className="w-8 h-8 text-orange-500" />
												<div>
													<p className="text-2xl font-bold">
														{networkStats?.blockchain_height || 0}
													</p>
													<p className="text-sm text-slate-600 dark:text-slate-400">
														Block Height
													</p>
												</div>
											</div>
										</CardContent>
									</Card>
								</div>

								{/* Network Status */}
								<div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
									<Card>
										<CardHeader>
											<CardTitle className="flex items-center space-x-2">
												<Globe className="w-5 h-5" />
												<span>Network Status</span>
											</CardTitle>
										</CardHeader>
										<CardContent className="space-y-4">
											<div className="flex justify-between items-center">
												<span>Total Users</span>
												<Badge variant="outline">
													{networkStats?.total_users || 0}
												</Badge>
											</div>
											<div className="flex justify-between items-center">
												<span>Online Users</span>
												<Badge variant="default">
													{networkStats?.online_users || 0}
												</Badge>
											</div>
											<div className="flex justify-between items-center">
												<span>Network Health</span>
												<Badge
													variant={
														networkStats?.network_health === "excellent"
															? "default"
															: "secondary"
													}>
													{networkStats?.network_health || "unknown"}
												</Badge>
											</div>
											<div className="flex justify-between items-center">
												<span>Total Messages</span>
												<span className="font-semibold">
													{networkStats?.total_messages?.toLocaleString() || 0}
												</span>
											</div>
										</CardContent>
									</Card>

									<Card>
										<CardHeader>
											<CardTitle className="flex items-center space-x-2">
												<Activity className="w-5 h-5" />
												<span>My Activity</span>
											</CardTitle>
										</CardHeader>
										<CardContent className="space-y-4">
											<div className="flex justify-between items-center">
												<span>Files Uploaded</span>
												<span className="font-semibold">
													{files.myFiles.length}
												</span>
											</div>
											<div className="flex justify-between items-center">
												<span>Storage Used</span>
												<span className="font-semibold">
													{formatFileSize(totalFileSize)}
												</span>
											</div>
											<div className="flex justify-between items-center">
												<span>Groups Joined</span>
												<span className="font-semibold">{groups.length}</span>
											</div>
											<div className="flex justify-between items-center">
												<span>Pending Requests</span>
												<Badge variant="outline">
													{connectionRequests.length}
												</Badge>
											</div>
										</CardContent>
									</Card>
								</div>

								{/* Quick Actions */}
								<Card>
									<CardHeader>
										<CardTitle>Quick Actions</CardTitle>
									</CardHeader>
									<CardContent>
										<div className="grid grid-cols-2 md:grid-cols-4 gap-4">
											<Button
												variant="outline"
												className="h-20 flex flex-col space-y-2 bg-transparent"
												onClick={() => setShowFileUpload(true)}>
												<Upload className="w-6 h-6" />
												<span>Upload File</span>
											</Button>

											<Button
												variant="outline"
												className="h-20 flex flex-col space-y-2 bg-transparent"
												onClick={() => setActiveTab("peers")}>
												<UserPlus className="w-6 h-6" />
												<span>Find Peers</span>
											</Button>

											<Button
												variant="outline"
												className="h-20 flex flex-col space-y-2 bg-transparent"
												onClick={() => setShowGroupCreation(true)}>
												<Users className="w-6 h-6" />
												<span>Create Group</span>
											</Button>

											<Button
												variant="outline"
												className="h-20 flex flex-col space-y-2 bg-transparent"
												onClick={() => setActiveTab("blockchain")}>
												<Eye className="w-6 h-6" />
												<span>View Audit</span>
											</Button>
										</div>
									</CardContent>
								</Card>

								{/* Recent Activity */}
								<Card>
									<CardHeader>
										<CardTitle>Recent Blockchain Activity</CardTitle>
									</CardHeader>
									<CardContent>
										<div className="space-y-3">
											{recentEvents.slice(0, 5).map((event, index) => (
												<div
													key={event.id || index}
													className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-800 rounded">
													<div className="flex items-center space-x-3">
														<div className="w-2 h-2 bg-blue-500 rounded-full"></div>
														<div>
															<p className="font-medium">
																{event.action?.replace(/_/g, " ") ||
																	"Unknown action"}
															</p>
															<p className="text-sm text-slate-600 dark:text-slate-400">
																{new Date(
																	event.timestamp || Date.now()
																).toLocaleString()}
															</p>
														</div>
													</div>
													<Badge variant="outline">
														{event.peer_id?.slice(0, 8) || "unknown"}...
													</Badge>
												</div>
											))}
											{recentEvents.length === 0 && (
												<p className="text-center text-slate-500 py-4">
													No recent activity
												</p>
											)}
										</div>
									</CardContent>
								</Card>
							</div>
						</TabsContent>

						<TabsContent value="messaging" className="h-full">
							<div className="h-full flex">
								<div className="w-1/3 border-r border-slate-200 dark:border-slate-700">
									<ConversationList
										searchQuery=""
										selectedContact={selectedContact}
										onContactSelect={setSelectedContact}
										peers={peers}
										messages={messages}
										unreadCounts={unreadCounts}
									/>
								</div>
								<div className="flex-1">
									{selectedContact ? (
										<ChatWindow
											contact={selectedContact}
											messages={messages[selectedContact.peer_id] || []}
											onSendMessage={handleSendMessage}
											currentUser={user}
										/>
									) : (
										<div className="h-full flex items-center justify-center">
											<div className="text-center">
												<MessageSquare className="w-16 h-16 text-slate-400 mx-auto mb-4" />
												<p className="text-slate-600 dark:text-slate-400">
													Select a conversation to start chatting
												</p>
											</div>
										</div>
									)}
								</div>
							</div>
						</TabsContent>

						<TabsContent value="files" className="h-full p-6 overflow-y-auto">
							<div className="space-y-6">
								<div className="flex items-center justify-between">
									<h2 className="text-xl font-semibold">File Management</h2>
									<Button onClick={() => setShowFileUpload(true)}>
										<Upload className="w-4 h-4 mr-2" />
										Upload File
									</Button>
								</div>
								<FileList
									files={files}
									onDownload={(file) => console.log("Download file:", file)}
									onShare={(fileId, peerIds) =>
										console.log("Share file:", fileId, peerIds)
									}
									onDelete={(fileId) => console.log("Delete file:", fileId)}
								/>
							</div>
						</TabsContent>

						<TabsContent value="groups" className="h-full p-6 overflow-y-auto">
							<div className="space-y-6">
								<div className="flex items-center justify-between">
									<h2 className="text-xl font-semibold">Group Management</h2>
									<Button onClick={() => setShowGroupCreation(true)}>
										<Users className="w-4 h-4 mr-2" />
										Create Group
									</Button>
								</div>
								<GroupList
									searchQuery=""
									groups={groups}
									onGroupSelect={(group) => console.log("Select group:", group)}
								/>
							</div>
						</TabsContent>

						<TabsContent value="peers" className="h-full p-6 overflow-y-auto">
							<div className="space-y-6">
								<h2 className="text-xl font-semibold">Peer Discovery</h2>
								<div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
									<PeerSearch onClose={() => {}} />
									<ConnectionRequests
										onClose={() => {}}
										connectionRequests={connectionRequests}
									/>
								</div>
							</div>
						</TabsContent>

						<TabsContent
							value="blockchain"
							className="h-full p-6 overflow-y-auto">
							<div className="space-y-6">
								<h2 className="text-xl font-semibold">Blockchain Audit Log</h2>
								<Card>
									<CardContent className="p-6">
										<div className="space-y-4">
											{recentEvents.map((event, index) => (
												<div
													key={event.id || index}
													className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-800 rounded">
													<div className="flex items-center space-x-3">
														<div className="w-3 h-3 bg-blue-500 rounded-full"></div>
														<div>
															<p className="font-medium">
																{event.action?.replace(/_/g, " ") ||
																	"Unknown action"}
															</p>
															<p className="text-sm text-slate-600 dark:text-slate-400">
																{new Date(
																	event.timestamp || Date.now()
																).toLocaleString()}
															</p>
														</div>
													</div>
													<Badge variant="outline">
														Block #{event.block_number || 0}
													</Badge>
												</div>
											))}
											{recentEvents.length === 0 && (
												<div className="text-center py-12">
													<Shield className="w-16 h-16 text-slate-400 mx-auto mb-4" />
													<p className="text-slate-600 dark:text-slate-400">
														No blockchain events recorded
													</p>
												</div>
											)}
										</div>
									</CardContent>
								</Card>
							</div>
						</TabsContent>

						<TabsContent
							value="verification"
							className="h-full p-6 overflow-y-auto">
							<div className="space-y-6">
								<h2 className="text-xl font-semibold">
									Blockchain Verification
								</h2>
								<Card>
									<CardHeader>
										<CardTitle>Network Integrity</CardTitle>
									</CardHeader>
									<CardContent className="space-y-4">
										<div className="flex justify-between items-center">
											<span>Chain Status</span>
											<Badge variant="default">Valid</Badge>
										</div>
										<div className="flex justify-between items-center">
											<span>Last Verification</span>
											<span className="text-sm text-slate-600">
												{new Date().toLocaleString()}
											</span>
										</div>
										<div className="flex justify-between items-center">
											<span>Block Height</span>
											<span className="font-semibold">
												{networkStats?.blockchain_height || 0}
											</span>
										</div>
										<Button className="w-full mt-4">
											<Shield className="w-4 h-4 mr-2" />
											Verify Chain Integrity
										</Button>
									</CardContent>
								</Card>
							</div>
						</TabsContent>
					</div>
				</Tabs>
			</div>

			{/* Modals */}
			{showFileUpload && (
				<div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
					<FileUpload
						onClose={() => setShowFileUpload(false)}
						onUpload={handleFileUpload}
						peers={peers}
					/>
				</div>
			)}

			{showGroupCreation && (
				<div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
					<GroupCreation
						onClose={() => setShowGroupCreation(false)}
						onCreateGroup={handleCreateGroup}
						peers={peers}
					/>
				</div>
			)}
		</div>
	);
}
