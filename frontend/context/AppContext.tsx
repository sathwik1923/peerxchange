"use client";

import type React from "react";
import { createContext, useContext, useReducer, useEffect } from "react";
import type {
	AppState,
	User,
	Peer,
	Group,
	Message,
	FileItem,
	BlockchainEvent,
	Notification,
} from "@/types";
import { apiService } from "@/services/api";
import { websocketService } from "@/services/websocket";

// Initial state
const initialState: AppState = {
	auth: {
		user: null,
		token:
			typeof window !== "undefined" ? localStorage.getItem("authToken") : null,
		isAuthenticated: false,
		isLoading: true,
	},
	connections: {
		peers: [],
		groups: [],
		connectionRequests: [],
		onlineUsers: [],
	},
	messaging: {
		conversations: [],
		activeChat: null,
		messages: {},
		unreadCounts: {},
	},
	files: {
		myFiles: [],
		sharedFiles: [],
		uploadProgress: {},
	},
	blockchain: {
		recentEvents: [],
		networkStats: {
			total_users: 0,
			online_users: 0,
			total_messages: 0,
			total_files: 0,
			blockchain_height: 0,
			network_health: "good",
		},
	},
	ui: {
		sidebarOpen: true,
		theme:
			((typeof window !== "undefined"
				? localStorage.getItem("theme")
				: null) as "light" | "dark") || "light",
		notifications: [],
		wsConnectionStatus: "disconnected",
	},
	websocket: {
		reconnectAttempts: 0,
		maxReconnectAttempts: 5,
	},
};

// Action types
type AppAction =
	| {
			type: "SET_AUTH";
			payload: {
				user: User | null;
				token: string | null;
				isAuthenticated: boolean;
			};
	  }
	| { type: "SET_LOADING"; payload: boolean }
	| { type: "SET_PEERS"; payload: Peer[] }
	| { type: "SET_GROUPS"; payload: Group[] }
	| { type: "SET_CONNECTION_REQUESTS"; payload: any[] }
	| { type: "SET_ONLINE_USERS"; payload: string[] }
	| { type: "SET_CONVERSATIONS"; payload: any[] }
	| { type: "SET_ACTIVE_CHAT"; payload: string | null }
	| {
			type: "ADD_MESSAGE";
			payload: { conversationId: string; message: Message };
	  }
	| {
			type: "SET_MESSAGES";
			payload: { conversationId: string; messages: Message[] };
	  }
	| { type: "SET_MY_FILES"; payload: FileItem[] }
	| { type: "SET_SHARED_FILES"; payload: FileItem[] }
	| {
			type: "SET_UPLOAD_PROGRESS";
			payload: { fileId: string; progress: number };
	  }
	| { type: "SET_BLOCKCHAIN_EVENTS"; payload: BlockchainEvent[] }
	| { type: "SET_NETWORK_STATS"; payload: any }
	| { type: "TOGGLE_SIDEBAR" }
	| { type: "SET_THEME"; payload: "light" | "dark" }
	| { type: "ADD_NOTIFICATION"; payload: Notification }
	| { type: "REMOVE_NOTIFICATION"; payload: string }
	| { type: "PEER_STATUS_UPDATE"; payload: { peerId: string; status: string } }
	| {
			type: "SET_WS_CONNECTION_STATUS";
			payload: "connecting" | "connected" | "disconnected" | "error";
	  }
	| { type: "INCREMENT_RECONNECT_ATTEMPTS" }
	| { type: "RESET_RECONNECT_ATTEMPTS" }
	| {
			type: "SET_TYPING_STATUS";
			payload: { peerId: string; isTyping: boolean };
	  };

// Reducer
function appReducer(state: AppState, action: AppAction): AppState {
	switch (action.type) {
		case "SET_AUTH":
			return {
				...state,
				auth: {
					...state.auth,
					...action.payload,
					isLoading: false,
				},
			};
		case "SET_LOADING":
			return {
				...state,
				auth: {
					...state.auth,
					isLoading: action.payload,
				},
			};
		case "SET_PEERS":
			return {
				...state,
				connections: {
					...state.connections,
					peers: Array.isArray(action.payload) ? action.payload : [],
				},
			};
		case "SET_GROUPS":
			return {
				...state,
				connections: {
					...state.connections,
					groups: action.payload,
				},
			};
		case "SET_CONNECTION_REQUESTS":
			return {
				...state,
				connections: {
					...state.connections,
					connectionRequests: action.payload,
				},
			};
		case "SET_ONLINE_USERS":
			return {
				...state,
				connections: {
					...state.connections,
					onlineUsers: action.payload,
				},
			};
		case "SET_CONVERSATIONS":
			return {
				...state,
				messaging: {
					...state.messaging,
					conversations: action.payload,
				},
			};
		case "SET_ACTIVE_CHAT":
			return {
				...state,
				messaging: {
					...state.messaging,
					activeChat: action.payload,
				},
			};
		case "ADD_MESSAGE":
			return {
				...state,
				messaging: {
					...state.messaging,
					messages: {
						...state.messaging.messages,
						[action.payload.conversationId]: [
							...(state.messaging.messages[action.payload.conversationId] ||
								[]),
							action.payload.message,
						],
					},
				},
			};
		case "SET_MESSAGES":
			return {
				...state,
				messaging: {
					...state.messaging,
					messages: {
						...state.messaging.messages,
						[action.payload.conversationId]: action.payload.messages,
					},
				},
			};
		case "SET_MY_FILES":
			return {
				...state,
				files: {
					...state.files,
					myFiles: Array.isArray(action.payload) ? action.payload : [],
				},
			};
		case "SET_SHARED_FILES":
			return {
				...state,
				files: {
					...state.files,
					sharedFiles: action.payload,
				},
			};
		case "SET_UPLOAD_PROGRESS":
			return {
				...state,
				files: {
					...state.files,
					uploadProgress: {
						...state.files.uploadProgress,
						[action.payload.fileId]: action.payload.progress,
					},
				},
			};
		case "SET_BLOCKCHAIN_EVENTS":
			return {
				...state,
				blockchain: {
					...state.blockchain,
					recentEvents: Array.isArray(action.payload) ? action.payload : [],
				},
			};

		case "SET_NETWORK_STATS":
			return {
				...state,
				blockchain: {
					...state.blockchain,
					networkStats: action.payload,
				},
			};
		case "TOGGLE_SIDEBAR":
			return {
				...state,
				ui: {
					...state.ui,
					sidebarOpen: !state.ui.sidebarOpen,
				},
			};
		case "SET_THEME":
			if (typeof window !== "undefined") {
				localStorage.setItem("theme", action.payload);
			}
			return {
				...state,
				ui: {
					...state.ui,
					theme: action.payload,
				},
			};
		case "ADD_NOTIFICATION":
			return {
				...state,
				ui: {
					...state.ui,
					notifications: [...state.ui.notifications, action.payload],
				},
			};
		case "REMOVE_NOTIFICATION":
			return {
				...state,
				ui: {
					...state.ui,
					notifications: state.ui.notifications.filter(
						(n) => n.id !== action.payload
					),
				},
			};
		case "PEER_STATUS_UPDATE":
			return {
				...state,
				connections: {
					...state.connections,
					peers: state.connections.peers.map((peer) =>
						peer.peer_id === action.payload.peerId
							? { ...peer, status: action.payload.status as any }
							: peer
					),
				},
			};
		case "SET_WS_CONNECTION_STATUS":
			return {
				...state,
				ui: {
					...state.ui,
					wsConnectionStatus: action.payload,
				},
			};
		case "INCREMENT_RECONNECT_ATTEMPTS":
			return {
				...state,
				websocket: {
					...state.websocket,
					reconnectAttempts: state.websocket.reconnectAttempts + 1,
				},
			};
		case "RESET_RECONNECT_ATTEMPTS":
			return {
				...state,
				websocket: {
					...state.websocket,
					reconnectAttempts: 0,
				},
			};
		case "SET_TYPING_STATUS":
			return {
				...state,
				messaging: {
					...state.messaging,
					typingUsers: {
						...state.messaging.typingUsers,
						[action.payload.peerId]: action.payload.isTyping,
					},
				},
			};
		default:
			return state;
	}
}

// Context
const AppContext = createContext<{
	state: AppState;
	dispatch: React.Dispatch<AppAction>;
	actions: {
		login: (username: string, password: string) => Promise<void>;
		register: (
			username: string,
			email: string,
			password: string
		) => Promise<void>;
		logout: () => void;
		loadUserData: () => Promise<void>;
		sendMessage: (
			conversationId: string,
			content: string,
			type?: "text" | "file"
		) => Promise<void>;
		addNotification: (
			notification: Omit<Notification, "id" | "timestamp">
		) => void;
		refreshAuth: () => Promise<void>;
		reconnectWebSocket: () => Promise<void>;
	};
} | null>(null);

// Enhanced JWT validation with better error logging
const isValidJWT = (token: string): boolean => {
	try {
		const parts = token.split(".");
		if (parts.length !== 3) {
			console.warn("🔐 Invalid JWT: Wrong number of parts");
			return false;
		}

		// Try to parse the payload
		const payload = JSON.parse(atob(parts[1]));

		// Check required fields
		if (!payload.sub || !payload.peer_id) {
			console.warn("🔐 Invalid JWT: Missing required claims");
			return false;
		}

		// Check if token is expired
		const now = Math.floor(Date.now() / 1000);
		if (payload.exp && payload.exp < now) {
			console.log("⏰ Token is expired");
			return false;
		}

		console.log("✅ Token validation passed", {
			user: payload.sub,
			peer_id: payload.peer_id,
			expires: new Date(payload.exp * 1000).toLocaleString(),
		});
		return true;
	} catch (error) {
		console.error("❌ Invalid JWT format:", error);
		return false;
	}
};

// Provider component
export function AppProvider({ children }: { children: React.ReactNode }) {
	const [state, dispatch] = useReducer(appReducer, initialState);

	// Initialize app
	useEffect(() => {
		const initializeApp = async () => {
			console.log("🚀 Initializing PeerXchange app...");

			const token =
				typeof window !== "undefined"
					? localStorage.getItem("authToken")
					: null;

			if (token && isValidJWT(token)) {
				try {
					console.log("🔍 Initializing app with valid token");

					// Set API token before making requests
					apiService.setAuthToken(token);

					// Verify token with backend
					console.log("🔍 Verifying token with backend...");
					const user = await apiService.getCurrentUser();

					console.log("✅ Token verified, user:", user);

					dispatch({
						type: "SET_AUTH",
						payload: { user, token, isAuthenticated: true },
					});

					// Connect WebSocket immediately after auth is set
					console.log("🔌 Connecting WebSocket...");
					await connectWebSocket(user.peer_id, token);

					(async () => {
						const loadUserData = async () => {
							try {
								console.log("📊 Loading user data...");

								const currentUser = await apiService.getCurrentUser();
								if (currentUser) {
									dispatch({
										type: "SET_AUTH",
										payload: {
											user: currentUser,
											token: state.auth.token,
											isAuthenticated: true,
										},
									});
								}
							} catch (error) {
								console.error("❌ Failed to load user data:", error);
							}
						};

						await loadUserData();
					})();
				} catch (error) {
					console.error("❌ Auth verification failed:", error);
					await cleanupAndLogout();
				}
			} else {
				console.log("🔓 No valid token found, showing login");
				await cleanupAndLogout();
			}
		};

		initializeApp();
	}, []);

	// Cleanup function - Fixed to handle missing clearAuthToken
	const cleanupAndLogout = async () => {
		console.log("🧹 Cleaning up and logging out...");

		if (typeof window !== "undefined") {
			localStorage.removeItem("authToken");
		}

		websocketService.disconnect();

		// Clear API auth token by setting it to null
		// Since clearAuthToken doesn't exist, we'll use setAuthToken(null)
		try {
			if (typeof apiService.clearAuthToken === "function") {
				apiService.clearAuthToken();
			} else {
				// Fallback: set token to null
				apiService.setAuthToken(null);
			}
		} catch (error) {
			console.warn("⚠️ Could not clear API auth token:", error);
		}

		dispatch({
			type: "SET_AUTH",
			payload: { user: null, token: null, isAuthenticated: false },
		});

		dispatch({ type: "SET_WS_CONNECTION_STATUS", payload: "disconnected" });
	};

	// Enhanced WebSocket connection with better retry logic
	const connectWebSocket = async (
		peerId: string,
		token: string
	): Promise<void> => {
		try {
			console.log("🔌 Connecting WebSocket for peer:", peerId);
			dispatch({ type: "SET_WS_CONNECTION_STATUS", payload: "connecting" });

			// Ensure token is valid before connecting
			if (!isValidJWT(token)) {
				throw new Error("Invalid token for WebSocket connection");
			}

			// Connect WebSocket
			await websocketService.connect(peerId, token);
			setupWebSocketHandlers();

			console.log("✅ WebSocket connection initiated");
		} catch (error) {
			console.error("❌ Failed to connect WebSocket:", error);
			dispatch({ type: "SET_WS_CONNECTION_STATUS", payload: "error" });

			addNotification({
				type: "error",
				title: "Connection Error",
				message: "Failed to establish real-time connection. Retrying...",
				read: false,
			});

			// Retry logic with exponential backoff
			const currentAttempts = state.websocket.reconnectAttempts;
			if (currentAttempts < state.websocket.maxReconnectAttempts) {
				const delay = Math.min(1000 * Math.pow(2, currentAttempts), 30000); // Max 30 seconds
				console.log(
					`🔄 Retrying WebSocket connection in ${delay}ms (attempt ${
						currentAttempts + 1
					})`
				);

				dispatch({ type: "INCREMENT_RECONNECT_ATTEMPTS" });

				setTimeout(() => {
					if (
						state.auth.isAuthenticated &&
						state.auth.user &&
						state.auth.token
					) {
						connectWebSocket(state.auth.user.peer_id, state.auth.token);
					}
				}, delay);
			} else {
				console.error("❌ Max WebSocket reconnection attempts reached");
				addNotification({
					type: "error",
					title: "Connection Failed",
					message:
						"Unable to establish real-time connection. Please refresh the page.",
					read: false,
				});
			}
		}
	};

	// Reset reconnection attempts and reconnect
	const reconnectWebSocket = async () => {
		if (state.auth.isAuthenticated && state.auth.user && state.auth.token) {
			dispatch({ type: "RESET_RECONNECT_ATTEMPTS" });
			await connectWebSocket(state.auth.user.peer_id, state.auth.token);
		}
	};

	// Enhanced WebSocket event handlers
	const setupWebSocketHandlers = () => {
		console.log("🔧 Setting up WebSocket event handlers");

		// Connection successful
		websocketService.on("connected", (data) => {
			console.log("✅ WebSocket connected successfully:", data);
			dispatch({ type: "SET_WS_CONNECTION_STATUS", payload: "connected" });
			dispatch({ type: "RESET_RECONNECT_ATTEMPTS" });

			addNotification({
				type: "success",
				title: "Connected",
				message: "Real-time connection established",
				read: false,
			});
		});

		// Connection/Auth errors
		websocketService.on("error", (data) => {
			console.error("❌ WebSocket error:", data);
			dispatch({ type: "SET_WS_CONNECTION_STATUS", payload: "error" });

			if (
				data.message?.includes("Authentication failed") ||
				data.message?.includes("Invalid token") ||
				data.message?.includes("Token expired")
			) {
				console.warn("🔐 WebSocket authentication failed - forcing logout");

				addNotification({
					type: "error",
					title: "Authentication Error",
					message: "Session expired. Please log in again.",
					read: false,
				});

				// Force logout on auth failure
				setTimeout(() => {
					logout();
				}, 2000);
			} else {
				addNotification({
					type: "error",
					title: "Connection Error",
					message: data.message || "WebSocket connection failed",
					read: false,
				});

				// Attempt to reconnect after delay
				setTimeout(() => {
					if (
						state.auth.isAuthenticated &&
						state.auth.user &&
						state.auth.token
					) {
						reconnectWebSocket();
					}
				}, 5000);
			}
		});

		websocketService.on("disconnect", (data) => {
			console.log("🔌 WebSocket disconnected:", data);
			dispatch({ type: "SET_WS_CONNECTION_STATUS", payload: "disconnected" });
		});

		// Echo messages (for testing)
		websocketService.on("echo", (data) => {
			console.log("🔄 WebSocket echo received:", data);
			addNotification({
				type: "info",
				title: "Message Echo",
				message: "WebSocket is working correctly",
				read: false,
			});
		});

		// Message handling
		websocketService.on("new_message", (message) => {
			console.log("💬 New message received:", message);
			const conversationId = message.group_id || message.sender_id;
			dispatch({
				type: "ADD_MESSAGE",
				payload: { conversationId, message },
			});
		});

		// Peer status updates
		websocketService.on("peer_online", (data) => {
			console.log("🟢 Peer came online:", data);
			dispatch({
				type: "PEER_STATUS_UPDATE",
				payload: { peerId: data.peer_id, status: "online" },
			});
		});

		websocketService.on("peer_offline", (data) => {
			console.log("🔴 Peer went offline:", data);
			dispatch({
				type: "PEER_STATUS_UPDATE",
				payload: { peerId: data.peer_id, status: "offline" },
			});
		});

		// Connection requests
		websocketService.on("connection_request", (data) => {
			console.log("🔗 New connection request:", data);
			addNotification({
				type: "info",
				title: "New Connection Request",
				message: `${data.sender_username} wants to connect with you`,
				read: false,
			});
		});

		// File sharing
		websocketService.on("file_shared", (data) => {
			console.log("📁 File shared:", data);
			addNotification({
				type: "info",
				title: "File Shared",
				message: `${data.sender_username} shared ${data.filename} with you`,
				read: false,
			});
		});

		// Typing indicators
		websocketService.on("typing_start", (data) => {
			console.log("⌨️ Typing started:", data);
			dispatch({
				type: "SET_TYPING_STATUS",
				payload: { peerId: data.peer_id, isTyping: true },
			});
		});

		websocketService.on("typing_stop", (data) => {
			console.log("⌨️ Typing stopped:", data);
			dispatch({
				type: "SET_TYPING_STATUS",
				payload: { peerId: data.peer_id, isTyping: false },
			});
		});
	};

	// Enhanced login with better error handling
	const login = async (username: string, password: string) => {
		try {
			console.log("🔐 Attempting login for:", username);
			dispatch({ type: "SET_LOADING", payload: true });

			const response = await apiService.login(username, password);
			const { access_token, user } = response;

			// Validate token before storing
			if (!access_token || !isValidJWT(access_token)) {
				throw new Error("Invalid token received from server");
			}

			console.log("✅ Login successful, user:", user);

			// Store token and set in API service
			if (typeof window !== "undefined") {
				localStorage.setItem("authToken", access_token);
			}
			apiService.setAuthToken(access_token);

			dispatch({
				type: "SET_AUTH",
				payload: { user, token: access_token, isAuthenticated: true },
			});

			// Connect WebSocket and load data
			await connectWebSocket(user.peer_id, access_token);
			await loadUserData();

			dispatch({ type: "SET_LOADING", payload: false });
		} catch (error) {
			dispatch({ type: "SET_LOADING", payload: false });
			console.error("❌ Login failed:", error);
			throw error;
		}
	};

	// Enhanced registration
	const register = async (
		username: string,
		email: string,
		password: string
	) => {
		try {
			console.log("📝 Attempting registration for:", username);
			dispatch({ type: "SET_LOADING", payload: true });

			const response = await apiService.register(username, email, password);
			const { access_token, user } = response;

			// Validate token before storing
			if (!access_token || !isValidJWT(access_token)) {
				throw new Error("Invalid token received from server");
			}

			console.log("✅ Registration successful, user:", user);

			// Store token and set in API service
			if (typeof window !== "undefined") {
				localStorage.setItem("authToken", access_token);
			}
			apiService.setAuthToken(access_token);

			dispatch({
				type: "SET_AUTH",
				payload: { user, token: access_token, isAuthenticated: true },
			});

			// Connect WebSocket and load data
			await connectWebSocket(user.peer_id, access_token);
			await loadUserData();

			dispatch({ type: "SET_LOADING", payload: false });
		} catch (error) {
			dispatch({ type: "SET_LOADING", payload: false });
			console.error("❌ Registration failed:", error);
			throw error;
		}
	};

	const logout = () => {
		console.log("👋 Logging out...");
		cleanupAndLogout();
	};

	// Enhanced auth refresh
	const refreshAuth = async () => {
		try {
			console.log("🔄 Refreshing authentication...");
			const response = await apiService.refreshToken();

			if (!response.access_token || !isValidJWT(response.access_token)) {
				throw new Error("Invalid refresh token received");
			}

			const { access_token, user } = response;
			console.log("✅ Auth refreshed successfully");

			if (typeof window !== "undefined") {
				localStorage.setItem("authToken", access_token);
			}
			apiService.setAuthToken(access_token);

			dispatch({
				type: "SET_AUTH",
				payload: { user, token: access_token, isAuthenticated: true },
			});

			// Update WebSocket token or reconnect
			if (websocketService.isConnected()) {
				websocketService.updateToken(access_token);
			} else {
				await connectWebSocket(user.peer_id, access_token);
			}
		} catch (error) {
			console.error("❌ Auth refresh failed:", error);
			logout();
			throw error;
		}
	};

	// Enhanced user data loading with better error handling
	const loadUserData = async () => {
		try {
			console.log("📊 Loading user data...");

			// Load each data type independently to prevent one failure from blocking others
			const dataLoaders = [
				{
					name: "conversations",
					loader: async () => {
						const conversations = await apiService.getConversations();
						dispatch({
							type: "SET_CONVERSATIONS",
							payload: conversations.conversations || [],
						});
					},
				},
				{
					name: "connection requests",
					loader: async () => {
						const requests = await apiService.getPendingRequests();
						dispatch({
							type: "SET_CONNECTION_REQUESTS",
							payload: requests.pending_requests || [],
						});
					},
				},
				{
					name: "online users",
					loader: async () => {
						const onlineUsers = await apiService.getOnlineUsers();
						dispatch({ type: "SET_PEERS", payload: onlineUsers || [] });
					},
				},
				{
					name: "my files",
					loader: async () => {
						const myFiles = await apiService.getMyFiles();
						dispatch({ type: "SET_MY_FILES", payload: myFiles || [] });
					},
				},
				{
					name: "shared files",
					loader: async () => {
						const sharedFiles = await apiService.getSharedFiles();
						dispatch({ type: "SET_SHARED_FILES", payload: sharedFiles || [] });
					},
				},
				{
					name: "blockchain events",
					loader: async () => {
						const events = await apiService.getRecentEvents();
						dispatch({ type: "SET_BLOCKCHAIN_EVENTS", payload: events || [] });
					},
				},
				{
					name: "network stats",
					loader: async () => {
						const stats = await apiService.getNetworkStats();
						dispatch({ type: "SET_NETWORK_STATS", payload: stats });
					},
				},
			];

			// Load all data concurrently
			await Promise.allSettled(
				dataLoaders.map(async ({ name, loader }) => {
					try {
						await loader();
						console.log(`✅ Loaded ${name}`);
					} catch (error) {
						console.error(`❌ Failed to load ${name}:`, error);
					}
				})
			);

			console.log("✅ User data loading completed");
		} catch (error) {
			console.error("❌ Failed to load user data:", error);
		}
	};

	// Enhanced message sending
	const sendMessage = async (
		conversationId: string,
		content: string,
		type: "text" | "file" = "text"
	) => {
		try {
			console.log("💬 Sending message to:", conversationId);

			// Determine if it's a group or direct message
			const isGroup = conversationId.startsWith("group_");
			const response = await apiService.sendMessage(
				isGroup ? undefined : conversationId,
				isGroup ? conversationId.replace("group_", "") : undefined,
				content,
				type
			);

			console.log("✅ Message sent successfully");
			// Message will be added via WebSocket event
		} catch (error) {
			console.error("❌ Failed to send message:", error);
			addNotification({
				type: "error",
				title: "Message Failed",
				message: "Failed to send message. Please try again.",
				read: false,
			});
			throw error;
		}
	};

	// Enhanced notification system
	const addNotification = (
		notification: Omit<Notification, "id" | "timestamp">
	) => {
		const newNotification: Notification = {
			...notification,
			id: Date.now().toString(),
			timestamp: new Date().toISOString(),
		};

		dispatch({ type: "ADD_NOTIFICATION", payload: newNotification });

		// Auto-remove after specified time based on type
		const autoRemoveDelay =
			notification.type === "error"
				? 10000
				: notification.type === "success"
				? 3000
				: 5000;

		setTimeout(() => {
			dispatch({ type: "REMOVE_NOTIFICATION", payload: newNotification.id });
		}, autoRemoveDelay);
	};

	const actions = {
		login,
		register,
		logout,
		loadUserData,
		sendMessage,
		addNotification,
		refreshAuth,
		reconnectWebSocket,
	};

	return (
		<AppContext.Provider value={{ state, dispatch, actions }}>
			{children}
		</AppContext.Provider>
	);
}

// Hook to use the context
export function useApp() {
	const context = useContext(AppContext);
	if (!context) {
		throw new Error("useApp must be used within an AppProvider");
	}
	return context;
}
