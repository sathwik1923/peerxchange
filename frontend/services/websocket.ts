import type { Message } from "../types";

export interface WebSocketEvents {
	new_message: (data: Message) => void;
	peer_online: (data: {
		peer_id: string;
		username: string;
		status: "online";
	}) => void;
	peer_offline: (data: {
		peer_id: string;
		username: string;
		status: "offline";
	}) => void;
	connection_request: (data: {
		request_id: string;
		sender_username: string;
		message: string;
	}) => void;
	group_update: (data: {
		group_id: string;
		action: string;
		details: any;
	}) => void;
	file_shared: (data: {
		file_id: string;
		filename: string;
		sender_username: string;
	}) => void;
	typing_start: (data: { peer_id: string; conversation_id: string }) => void;
	typing_stop: (data: { peer_id: string; conversation_id: string }) => void;
	connected: (data: { message: string; user: any }) => void;
	error: (data: { message: string }) => void;
	disconnect: (data: { code: number; reason: string }) => void;
}

class WebSocketService {
	private socket: WebSocket | null = null;
	private eventHandlers: Partial<WebSocketEvents> = {};
	private reconnectAttempts = 0;
	private maxReconnectAttempts = 5;
	private reconnectDelay = 1000;
	private peerId: string | null = null;
	private token: string | null = null;
	private isConnecting = false;
	private pingInterval: NodeJS.Timeout | null = null;
	private connectionTimeout: NodeJS.Timeout | null = null;
	private manualDisconnect = false;

	// Validate JWT token format
	private isValidJWT(token: string): boolean {
		try {
			const parts = token.split(".");
			if (parts.length !== 3) {
				console.error("❌ JWT: Invalid format - not 3 parts");
				return false;
			}

			// Decode and validate payload
			const payload = JSON.parse(atob(parts[1]));

			// Check expiration
			const now = Math.floor(Date.now() / 1000);
			if (payload.exp && payload.exp < now) {
				console.error("❌ JWT: Token expired", new Date(payload.exp * 1000));
				return false;
			}

			// Check required fields
			if (!payload.peer_id || !payload.user_id) {
				console.error("❌ JWT: Missing required fields", payload);
				return false;
			}

			console.log("✅ JWT: Valid token", {
				peer_id: payload.peer_id,
				user_id: payload.user_id,
				expires: new Date(payload.exp * 1000),
			});

			return true;
		} catch (error) {
			console.error("❌ JWT: Validation error", error);
			return false;
		}
	}

	connect(peerId: string, token: string) {
		// Reset manual disconnect flag
		this.manualDisconnect = false;

		if (this.socket?.readyState === WebSocket.OPEN || this.isConnecting) {
			console.log("🔄 WebSocket already connected or connecting, skipping...");
			return;
		}

		// Clear any existing connection timeout
		if (this.connectionTimeout) {
			clearTimeout(this.connectionTimeout);
		}

		this.peerId = peerId;
		this.token = token;
		this.isConnecting = true;

		// Validate inputs
		if (!peerId || !token) {
			console.error("❌ WebSocket connect: peerId and token are required");
			this.isConnecting = false;
			this.emitError("Missing peer ID or token");
			return;
		}

		// Validate token format
		if (!this.isValidJWT(token)) {
			console.error("❌ WebSocket connect: Invalid JWT token");
			this.isConnecting = false;
			this.emitError("Invalid JWT token format");
			return;
		}

		// Build WebSocket URL
		const apiUrl = process.env.REACT_APP_API_URL || "http://localhost:8000";
		const wsUrl = apiUrl.replace(/^https?/, "ws");

		// Clean token (remove any extra characters)
		const cleanToken = token.trim();

		// Use proper URL encoding for the token
		const encodedToken = encodeURIComponent(cleanToken);
		const url = `${wsUrl}/api/ws/${peerId}?token=${encodedToken}`;

		console.log("🔌 Connecting to WebSocket...");
		console.log("📍 Peer ID:", peerId);
		console.log("🎫 Token length:", cleanToken.length);
		console.log("🌐 URL:", url.replace(encodedToken, "***TOKEN***"));

		try {
			this.socket = new WebSocket(url);
			this.setupEventListeners();

			// Set connection timeout
			this.connectionTimeout = setTimeout(() => {
				if (this.isConnecting) {
					console.error("❌ WebSocket connection timeout");
					this.isConnecting = false;
					if (this.socket) {
						this.socket.close();
					}
					this.emitError("Connection timeout");
					this.scheduleReconnect();
				}
			}, 10000); // 10 second timeout
		} catch (error) {
			console.error("❌ WebSocket connection error:", error);
			this.isConnecting = false;
			this.emitError(`Connection failed: ${error}`);
			this.scheduleReconnect();
		}
	}

	private setupEventListeners() {
		if (!this.socket) return;

		this.socket.onopen = () => {
			console.log("✅ WebSocket connected successfully");
			this.isConnecting = false;
			this.reconnectAttempts = 0;

			// Clear connection timeout
			if (this.connectionTimeout) {
				clearTimeout(this.connectionTimeout);
				this.connectionTimeout = null;
			}

			// Start ping interval to keep connection alive
			this.startPingInterval();

			// Send initial authentication message
			this.send({
				type: "auth",
				token: this.token,
				timestamp: new Date().toISOString(),
			});
		};

		this.socket.onclose = (event) => {
			console.log(`🔌 WebSocket disconnected: ${event.code} ${event.reason}`);
			this.isConnecting = false;
			this.stopPingInterval();

			// Clear connection timeout
			if (this.connectionTimeout) {
				clearTimeout(this.connectionTimeout);
				this.connectionTimeout = null;
			}

			// Emit disconnect event
			const disconnectHandler = this.eventHandlers.disconnect;
			if (disconnectHandler) {
				disconnectHandler({ code: event.code, reason: event.reason });
			}

			// Handle specific close codes
			if (event.code === 1008) {
				console.error("❌ WebSocket authentication failed:", event.reason);
				this.emitError(`Authentication failed: ${event.reason}`);
				// Don't retry for auth failures - need new token
				return;
			}

			if (event.code === 1006) {
				console.warn("⚠️ WebSocket connection lost unexpectedly");
			}

			if (event.code === 1002) {
				console.error("❌ WebSocket protocol error");
				this.emitError("WebSocket protocol error");
				return;
			}

			// Only attempt reconnection if not manually disconnected and not an auth failure
			if (
				!this.manualDisconnect &&
				event.code !== 1000 &&
				event.code !== 1008
			) {
				this.scheduleReconnect();
			}
		};

		this.socket.onerror = (error) => {
			console.error("❌ WebSocket error:", error);
			this.isConnecting = false;

			// Clear connection timeout
			if (this.connectionTimeout) {
				clearTimeout(this.connectionTimeout);
				this.connectionTimeout = null;
			}
		};

		this.socket.onmessage = (event) => {
			try {
				const data = JSON.parse(event.data);
				this.handleMessage(data);
			} catch (error) {
				console.error(
					"❌ Failed to parse WebSocket message:",
					error,
					"Raw data:",
					event.data
				);
			}
		};
	}

	private handleMessage(data: any) {
		const { type, ...payload } = data;

		console.log("📨 WebSocket message received:", { type, payload });

		switch (type) {
			case "connected":
				console.log("🎉 WebSocket connection established:", payload);
				const connectedHandler = this.eventHandlers.connected;
				if (connectedHandler) {
					connectedHandler(payload);
				}
				break;

			case "pong":
				console.log("🏓 Received pong from server");
				break;

			case "error":
				console.error("❌ WebSocket error from server:", payload.message);
				this.emitError(payload.message);
				break;

			case "auth_success":
				console.log("🔐 Authentication successful");
				break;

			case "auth_failed":
				console.error("🚫 Authentication failed:", payload.message);
				this.emitError(`Authentication failed: ${payload.message}`);
				break;

			case "new_message":
				const messageHandler = this.eventHandlers.new_message;
				if (messageHandler) {
					messageHandler(payload as Message);
				}
				break;

			case "peer_online":
				const onlineHandler = this.eventHandlers.peer_online;
				if (onlineHandler) {
					onlineHandler(payload);
				}
				break;

			case "peer_offline":
				const offlineHandler = this.eventHandlers.peer_offline;
				if (offlineHandler) {
					offlineHandler(payload);
				}
				break;

			case "connection_request":
				const requestHandler = this.eventHandlers.connection_request;
				if (requestHandler) {
					requestHandler(payload);
				}
				break;

			case "group_update":
				const groupHandler = this.eventHandlers.group_update;
				if (groupHandler) {
					groupHandler(payload);
				}
				break;

			case "file_shared":
				const fileHandler = this.eventHandlers.file_shared;
				if (fileHandler) {
					fileHandler(payload);
				}
				break;

			case "typing_start":
				const typingStartHandler = this.eventHandlers.typing_start;
				if (typingStartHandler) {
					typingStartHandler(payload);
				}
				break;

			case "typing_stop":
				const typingStopHandler = this.eventHandlers.typing_stop;
				if (typingStopHandler) {
					typingStopHandler(payload);
				}
				break;

			default:
				console.log("❓ Unknown WebSocket message type:", type, payload);
		}
	}

	private emitError(message: string) {
		const errorHandler = this.eventHandlers.error;
		if (errorHandler) {
			errorHandler({ message });
		}
	}

	private startPingInterval() {
		this.stopPingInterval();
		this.pingInterval = setInterval(() => {
			if (this.socket?.readyState === WebSocket.OPEN) {
				this.send({
					type: "ping",
					timestamp: new Date().toISOString(),
				});
			}
		}, 30000); // Ping every 30 seconds
	}

	private stopPingInterval() {
		if (this.pingInterval) {
			clearInterval(this.pingInterval);
			this.pingInterval = null;
		}
	}

	private scheduleReconnect() {
		// Don't reconnect if manually disconnected
		if (this.manualDisconnect) {
			return;
		}

		if (this.reconnectAttempts >= this.maxReconnectAttempts) {
			console.error("❌ Max reconnection attempts reached");
			this.emitError("Failed to reconnect after maximum attempts");
			return;
		}

		const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts);
		this.reconnectAttempts++;

		console.log(
			`🔄 Scheduling reconnection in ${delay}ms (attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts})`
		);

		setTimeout(() => {
			if (this.peerId && this.token && !this.manualDisconnect) {
				console.log("🔄 Attempting to reconnect...");
				this.connect(this.peerId, this.token);
			}
		}, delay);
	}

	on<K extends keyof WebSocketEvents>(event: K, handler: WebSocketEvents[K]) {
		this.eventHandlers[event] = handler;
	}

	off<K extends keyof WebSocketEvents>(event: K) {
		delete this.eventHandlers[event];
	}

	send(data: any) {
		if (this.socket?.readyState === WebSocket.OPEN) {
			try {
				const message = JSON.stringify(data);
				this.socket.send(message);
				console.log("📤 Sent WebSocket message:", data.type || "unknown");
			} catch (error) {
				console.error("❌ Failed to send WebSocket message:", error);
			}
		} else {
			console.warn(
				"⚠️ WebSocket not connected, cannot send message:",
				data.type || "unknown"
			);
		}
	}

	// Typing indicators
	startTyping(conversationId: string) {
		this.send({
			type: "typing_start",
			conversation_id: conversationId,
			timestamp: new Date().toISOString(),
		});
	}

	stopTyping(conversationId: string) {
		this.send({
			type: "typing_stop",
			conversation_id: conversationId,
			timestamp: new Date().toISOString(),
		});
	}

	// Join/leave rooms
	joinRoom(roomId: string) {
		this.send({
			type: "join_room",
			room_id: roomId,
			timestamp: new Date().toISOString(),
		});
	}

	leaveRoom(roomId: string) {
		this.send({
			type: "leave_room",
			room_id: roomId,
			timestamp: new Date().toISOString(),
		});
	}

	// Update token for existing connection
	updateToken(newToken: string) {
		if (!this.isValidJWT(newToken)) {
			console.error("❌ Cannot update with invalid JWT token");
			return;
		}

		this.token = newToken;

		// Send token update message if connected
		if (this.socket?.readyState === WebSocket.OPEN) {
			this.send({
				type: "update_token",
				token: newToken,
				timestamp: new Date().toISOString(),
			});
		}
	}

	// Force reconnect with new token
	reconnectWithNewToken(newToken: string) {
		if (!this.peerId) {
			console.error("❌ Cannot reconnect: no peer ID");
			return;
		}

		if (!this.isValidJWT(newToken)) {
			console.error("❌ Cannot reconnect with invalid JWT token");
			return;
		}

		console.log("🔄 Reconnecting with new token...");
		this.disconnect();

		// Small delay before reconnecting
		setTimeout(() => {
			this.connect(this.peerId!, newToken);
		}, 1000);
	}

	// Disconnect method
	disconnect() {
		console.log("👋 Disconnecting WebSocket...");
		this.manualDisconnect = true;

		this.stopPingInterval();

		// Clear connection timeout
		if (this.connectionTimeout) {
			clearTimeout(this.connectionTimeout);
			this.connectionTimeout = null;
		}

		if (this.socket) {
			// Clear event handlers to prevent reconnection attempts
			const currentHandlers = { ...this.eventHandlers };
			this.eventHandlers = {};

			if (this.socket.readyState === WebSocket.OPEN) {
				this.socket.close(1000, "User disconnected");
			} else if (this.socket.readyState === WebSocket.CONNECTING) {
				this.socket.close();
			}

			this.socket = null;

			// Restore handlers but clear the disconnect handler to prevent reconnection
			this.eventHandlers = currentHandlers;
		}

		this.peerId = null;
		this.token = null;
		this.isConnecting = false;
		this.reconnectAttempts = 0;

		console.log("✅ WebSocket disconnected by user");
	}

	// Getters
	get isConnected() {
		return this.socket?.readyState === WebSocket.OPEN;
	}

	get connectionState() {
		if (!this.socket) return "DISCONNECTED";

		switch (this.socket.readyState) {
			case WebSocket.CONNECTING:
				return "CONNECTING";
			case WebSocket.OPEN:
				return "CONNECTED";
			case WebSocket.CLOSING:
				return "CLOSING";
			case WebSocket.CLOSED:
				return "CLOSED";
			default:
				return "UNKNOWN";
		}
	}

	// Reset connection state (useful for debugging)
	reset() {
		this.disconnect();
		this.reconnectAttempts = 0;
		this.manualDisconnect = false;
	}
}

export const websocketService = new WebSocketService();
