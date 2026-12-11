import axios, { type AxiosInstance } from "axios";
import type {
	User,
	Peer,
	Group,
	Message,
	FileItem,
	BlockchainEvent,
	NetworkStats,
} from "../types";

class ApiService {
	private client: AxiosInstance;
	private authToken: string | null = null;

	constructor() {
		this.client = axios.create({
			baseURL: process.env.REACT_APP_API_URL || "http://localhost:8000",
			timeout: 10000,
			headers: {
				"Content-Type": "application/json",
			},
		});
		this.setupInterceptors();
	}

	setAuthToken(token: string | null) {
		this.authToken = token;
		if (token) {
			this.client.defaults.headers.common["Authorization"] = `Bearer ${token}`;
		} else {
			delete this.client.defaults.headers.common["Authorization"];
		}
	}

	clearAuthToken() {
		this.authToken = null;
		delete this.client.defaults.headers.common["Authorization"];
	}

	private setupInterceptors() {
		// Request interceptor for auth token
		this.client.interceptors.request.use(
			(config) => {
				const token = localStorage.getItem("authToken");
				if (token) {
					config.headers.Authorization = `Bearer ${token}`;
				}
				return config;
			},
			(error) => Promise.reject(error)
		);

		// Response interceptor for error handling
		this.client.interceptors.response.use(
			(response) => response,
			(error) => {
				if (error.response?.status === 401) {
					localStorage.removeItem("authToken");
					window.location.href = "/auth/login";
				}
				return Promise.reject(error);
			}
		);
	}

	// Authentication endpoints
	async register(username: string, email: string, password: string) {
		const response = await this.client.post("/api/auth/register", {
			username,
			email,
			password,
		});
		return response.data;
	}

	async login(username: string, password: string) {
		const response = await this.client.post("/api/auth/login", {
			username,
			password,
		});
		return response.data;
	}

	async logout() {
		await this.client.post("/api/auth/logout");
	}

	async verifyToken() {
		const response = await this.client.get("/api/auth/verify");
		return response.data;
	}

	async refreshToken() {
		const response = await this.client.post("/api/auth/refresh");
		return response.data;
	}

	// User management endpoints
	async getCurrentUser(): Promise<User> {
		const response = await this.client.get("/api/users/me");
		return response.data;
	}

	async searchUsers(username: string): Promise<Peer[]> {
		const response = await this.client.get("/api/users/search", {
			params: { username },
		});
		return response.data;
	}

	async getOnlineUsers(): Promise<Peer[]> {
		const response = await this.client.get("/api/users/online");
		return response.data;
	}

	async updateUserStatus(status: string) {
		const response = await this.client.put("/api/users/update-status", {
			status,
		});
		return response.data;
	}

	async getUserList(): Promise<Peer[]> {
		const response = await this.client.get("/api/users/list");
		return response.data;
	}

	// Connection management endpoints
	async sendConnectionRequest(receiverUsername: string, message: string) {
		const response = await this.client.post("/api/connections/request", {
			receiver_username: receiverUsername,
			connection_type: "peer",
			message,
		});
		return response.data;
	}

	async getPendingRequests() {
		const response = await this.client.get("/api/connections/pending");
		return response.data;
	}

	async respondToConnectionRequest(
		requestId: string,
		action: "accept" | "reject"
	) {
		const response = await this.client.post("/api/connections/respond", {
			request_id: requestId,
			action,
		});
		return response.data;
	}

	// Group management endpoints
	async createGroup(groupName: string, description: string) {
		const response = await this.client.post("/api/groups/create", {
			group_name: groupName,
			description,
		});
		return response.data;
	}

	async getMyGroupMembers() {
		const response = await this.client.get("/api/groups/my/members");
		return response.data;
	}

	async getGroupDetails(groupId: string): Promise<Group> {
		const response = await this.client.get(`/api/groups/details/${groupId}`);
		return response.data;
	}

	async requestJoinGroup(groupId: string, message: string) {
		const response = await this.client.post(`/api/groups/join/${groupId}`, {
			message,
		});
		return response.data;
	}

	async getPendingJoinRequests() {
		const response = await this.client.get("/api/groups/pending-requests");
		return response.data;
	}

	async respondToJoinRequest(
		requestId: string,
		action: "accept" | "reject",
		reason?: string
	) {
		const response = await this.client.post(
			`/api/groups/requests/${requestId}/respond`,
			{
				action,
				reason,
			}
		);
		return response.data;
	}

	async leaveGroup() {
		const response = await this.client.post("/api/groups/leave");
		return response.data;
	}

	async getOnlineGroupMembers() {
		const response = await this.client.get("/api/groups/online-members");
		return response.data;
	}

	async broadcastMessage(message: string) {
		const response = await this.client.post(
			"/api/groups/broadcast-message",
			message,
			{
				headers: { "Content-Type": "text/plain" },
			}
		);
		return response.data;
	}

	async getGroupStats() {
		const response = await this.client.get("/api/groups/stats");
		return response.data;
	}

	// File management endpoints
	async uploadFile(file: File, isPublic = false, sharedWith: string[] = []) {
		const formData = new FormData();
		formData.append("file", file);
		formData.append("is_public", isPublic.toString());
		formData.append("shared_with", JSON.stringify(sharedWith));

		const response = await this.client.post("/api/files/upload", formData, {
			headers: { "Content-Type": "multipart/form-data" },
		});
		return response.data;
	}

	async getMyFiles(
		limit = 20,
		offset = 0,
		category?: string
	): Promise<FileItem[]> {
		const response = await this.client.get("/api/files/my/list", {
			params: { limit, offset, category },
		});
		return response.data.files;
	}

	async getSharedFiles(limit = 20, offset = 0): Promise<FileItem[]> {
		const response = await this.client.get("/api/files/shared/list", {
			params: { limit, offset },
		});
		return response.data.files;
	}

	async getFileInfo(fileId: string): Promise<FileItem> {
		const response = await this.client.get(`/api/files/${fileId}/info`);
		return response.data;
	}

	async downloadFile(fileId: string): Promise<Blob> {
		const response = await this.client.get(`/api/files/${fileId}/download`, {
			responseType: "blob",
		});
		return response.data;
	}

	async shareFile(fileId: string, targetPeerIds: string[]) {
		const response = await this.client.post("/api/files/share", {
			file_id: fileId,
			target_peer_ids: targetPeerIds,
		});
		return response.data;
	}

	async searchFiles(query: string, limit = 10, includeShared = true) {
		const response = await this.client.get("/api/files/search", {
			params: { query, limit, include_shared: includeShared },
		});
		return response.data;
	}

	async getFileStats() {
		const response = await this.client.get("/api/files/stats");
		return response.data;
	}

	async deleteFile(fileId: string) {
		const response = await this.client.delete(`/api/files/${fileId}`);
		return response.data;
	}

	// Messaging endpoints
	async sendMessage(
		receiverId?: string,
		groupId?: string,
		content: string,
		messageType: "text" | "file" = "text",
		fileId?: string
	) {
		const response = await this.client.post("/api/messages/send", {
			receiver_id: receiverId,
			group_id: groupId,
			message_type: messageType,
			content,
			file_id: fileId,
		});
		return response.data;
	}

	async getMessageHistory(
		peerId: string,
		limit = 20,
		offset = 0
	): Promise<Message[]> {
		const response = await this.client.get(`/api/messages/history/${peerId}`, {
			params: { limit, offset },
		});
		return response.data.messages;
	}

	async getGroupMessageHistory(limit = 20, offset = 0): Promise<Message[]> {
		const response = await this.client.get("/api/messages/group-history", {
			params: { limit, offset },
		});
		return response.data.messages;
	}

	async getConversations() {
		const response = await this.client.get("/api/messages/conversations");
		return response.data;
	}

	async getMessageStats(days = 7) {
		const response = await this.client.get("/api/messages/stats", {
			params: { days },
		});
		return response.data;
	}

	async deleteMessage(messageId: string) {
		const response = await this.client.delete(`/api/messages/${messageId}`);
		return response.data;
	}

	// Blockchain endpoints
	async getBlockchainLogs(
		limit?: number,
		actionFilter?: string
	): Promise<BlockchainEvent[]> {
		const response = await this.client.get("/api/blockchain/logs", {
			params: { limit, action_filter: actionFilter },
		});
		return response.data;
	}

	async getBlockchainStats(days = 7) {
		const response = await this.client.get("/api/blockchain/stats", {
			params: { days },
		});
		return response.data;
	}

	async verifyBlockchain() {
		const response = await this.client.get("/api/blockchain/verify");
		return response.data;
	}

	async getRecentEvents(hours = 24): Promise<BlockchainEvent[]> {
		const response = await this.client.get("/api/blockchain/recent-events", {
			params: { hours },
		});
		return response.data;
	}

	async getNetworkStats(): Promise<NetworkStats> {
		const response = await this.client.get("/api/blockchain/network-stats");
		return response.data;
	}

	// NEW: Advanced Blockchain Verification Endpoints
	async verifyMerkleTree(blockHash: string) {
		const response = await this.client.post("/api/blockchain/verify-merkle", {
			block_hash: blockHash,
		});
		return response.data;
	}

	async getBlockDetails(blockHash: string) {
		const response = await this.client.get(
			`/api/blockchain/block/${blockHash}`
		);
		return response.data;
	}

	async validateChainIntegrity(fromBlock?: string, toBlock?: string) {
		const response = await this.client.post("/api/blockchain/validate-chain", {
			from_block: fromBlock,
			to_block: toBlock,
		});
		return response.data;
	}

	async getMerkleProof(transactionId: string, blockHash: string) {
		const response = await this.client.get("/api/blockchain/merkle-proof", {
			params: { transaction_id: transactionId, block_hash: blockHash },
		});
		return response.data;
	}

	async verifyTransaction(transactionId: string, merkleProof: string[]) {
		const response = await this.client.post(
			"/api/blockchain/verify-transaction",
			{
				transaction_id: transactionId,
				merkle_proof: merkleProof,
			}
		);
		return response.data;
	}

	async getChainMetrics() {
		const response = await this.client.get("/api/blockchain/metrics");
		return response.data;
	}

	async auditBlockchain(startDate?: string, endDate?: string) {
		const response = await this.client.post("/api/blockchain/audit", {
			start_date: startDate,
			end_date: endDate,
		});
		return response.data;
	}

	// WebRTC endpoints
	async initiateWebRTCCall(peerId: string, callType: "audio" | "video") {
		const response = await this.client.post("/api/webrtc/initiate", {
			peer_id: peerId,
			call_type: callType,
		});
		return response.data;
	}

	async respondToWebRTCCall(callId: string, action: "accept" | "reject") {
		const response = await this.client.post("/api/webrtc/respond", {
			call_id: callId,
			action,
		});
		return response.data;
	}

	async getWebRTCStats() {
		const response = await this.client.get("/api/webrtc/stats");
		return response.data;
	}

	// P2P Discovery endpoints
	async discoverPeers(radius?: number, interests?: string[]) {
		const response = await this.client.post("/api/p2p/discover", {
			radius,
			interests,
		});
		return response.data;
	}

	async announcePresence(location?: { lat: number; lng: number }) {
		const response = await this.client.post("/api/p2p/announce", {
			location,
		});
		return response.data;
	}

	async getPeerMetrics() {
		const response = await this.client.get("/api/p2p/metrics");
		return response.data;
	}

	// Health check
	async healthCheck() {
		const response = await this.client.get("/health");
		return response.data;
	}
}

export const apiService = new ApiService();
