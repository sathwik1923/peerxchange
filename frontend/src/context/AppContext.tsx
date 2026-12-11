"use client"

import type React from "react"
import { createContext, useContext, useReducer, useEffect } from "react"
import type { AppState, User, Peer, Group, Message, FileItem, BlockchainEvent, Notification } from "../types"
import { apiService } from "../services/api"
import { websocketService } from "../services/websocket"

// Initial state
const initialState: AppState = {
  auth: {
    user: null,
    token: localStorage.getItem("authToken"),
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
    theme: (localStorage.getItem("theme") as "light" | "dark") || "light",
    notifications: [],
  },
}

// Action types
type AppAction =
  | { type: "SET_AUTH"; payload: { user: User | null; token: string | null; isAuthenticated: boolean } }
  | { type: "SET_LOADING"; payload: boolean }
  | { type: "SET_PEERS"; payload: Peer[] }
  | { type: "SET_GROUPS"; payload: Group[] }
  | { type: "SET_CONNECTION_REQUESTS"; payload: any[] }
  | { type: "SET_ONLINE_USERS"; payload: string[] }
  | { type: "SET_CONVERSATIONS"; payload: any[] }
  | { type: "SET_ACTIVE_CHAT"; payload: string | null }
  | { type: "ADD_MESSAGE"; payload: { conversationId: string; message: Message } }
  | { type: "SET_MESSAGES"; payload: { conversationId: string; messages: Message[] } }
  | { type: "SET_MY_FILES"; payload: FileItem[] }
  | { type: "SET_SHARED_FILES"; payload: FileItem[] }
  | { type: "SET_UPLOAD_PROGRESS"; payload: { fileId: string; progress: number } }
  | { type: "SET_BLOCKCHAIN_EVENTS"; payload: BlockchainEvent[] }
  | { type: "SET_NETWORK_STATS"; payload: any }
  | { type: "TOGGLE_SIDEBAR" }
  | { type: "SET_THEME"; payload: "light" | "dark" }
  | { type: "ADD_NOTIFICATION"; payload: Notification }
  | { type: "REMOVE_NOTIFICATION"; payload: string }
  | { type: "PEER_STATUS_UPDATE"; payload: { peerId: string; status: string } }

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
      }
    case "SET_LOADING":
      return {
        ...state,
        auth: {
          ...state.auth,
          isLoading: action.payload,
        },
      }
    case "SET_PEERS":
      return {
        ...state,
        connections: {
          ...state.connections,
          peers: action.payload,
        },
      }
    case "SET_GROUPS":
      return {
        ...state,
        connections: {
          ...state.connections,
          groups: action.payload,
        },
      }
    case "SET_CONNECTION_REQUESTS":
      return {
        ...state,
        connections: {
          ...state.connections,
          connectionRequests: action.payload,
        },
      }
    case "SET_ONLINE_USERS":
      return {
        ...state,
        connections: {
          ...state.connections,
          onlineUsers: action.payload,
        },
      }
    case "SET_CONVERSATIONS":
      return {
        ...state,
        messaging: {
          ...state.messaging,
          conversations: action.payload,
        },
      }
    case "SET_ACTIVE_CHAT":
      return {
        ...state,
        messaging: {
          ...state.messaging,
          activeChat: action.payload,
        },
      }
    case "ADD_MESSAGE":
      return {
        ...state,
        messaging: {
          ...state.messaging,
          messages: {
            ...state.messaging.messages,
            [action.payload.conversationId]: [
              ...(state.messaging.messages[action.payload.conversationId] || []),
              action.payload.message,
            ],
          },
        },
      }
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
      }
    case "SET_MY_FILES":
      return {
        ...state,
        files: {
          ...state.files,
          myFiles: action.payload,
        },
      }
    case "SET_SHARED_FILES":
      return {
        ...state,
        files: {
          ...state.files,
          sharedFiles: action.payload,
        },
      }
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
      }
    case "SET_BLOCKCHAIN_EVENTS":
      return {
        ...state,
        blockchain: {
          ...state.blockchain,
          recentEvents: action.payload,
        },
      }
    case "SET_NETWORK_STATS":
      return {
        ...state,
        blockchain: {
          ...state.blockchain,
          networkStats: action.payload,
        },
      }
    case "TOGGLE_SIDEBAR":
      return {
        ...state,
        ui: {
          ...state.ui,
          sidebarOpen: !state.ui.sidebarOpen,
        },
      }
    case "SET_THEME":
      localStorage.setItem("theme", action.payload)
      return {
        ...state,
        ui: {
          ...state.ui,
          theme: action.payload,
        },
      }
    case "ADD_NOTIFICATION":
      return {
        ...state,
        ui: {
          ...state.ui,
          notifications: [...state.ui.notifications, action.payload],
        },
      }
    case "REMOVE_NOTIFICATION":
      return {
        ...state,
        ui: {
          ...state.ui,
          notifications: state.ui.notifications.filter((n) => n.id !== action.payload),
        },
      }
    case "PEER_STATUS_UPDATE":
      return {
        ...state,
        connections: {
          ...state.connections,
          peers: state.connections.peers.map((peer) =>
            peer.peer_id === action.payload.peerId ? { ...peer, status: action.payload.status as any } : peer,
          ),
        },
      }
    default:
      return state
  }
}

// Context
const AppContext = createContext<{
  state: AppState
  dispatch: React.Dispatch<AppAction>
  actions: {
    login: (username: string, password: string) => Promise<void>
    register: (username: string, email: string, password: string) => Promise<void>
    logout: () => void
    loadUserData: () => Promise<void>
    sendMessage: (conversationId: string, content: string, type?: "text" | "file") => Promise<void>
    addNotification: (notification: Omit<Notification, "id" | "timestamp">) => void
  }
} | null>(null)

// Provider component
export function AppProvider({ children }: { children: React.ReactNode }) {
  const [state, dispatch] = useReducer(appReducer, initialState)

  // Initialize app
  useEffect(() => {
    const initializeApp = async () => {
      const token = localStorage.getItem("authToken")
      if (token) {
        try {
          const user = await apiService.getCurrentUser()
          dispatch({
            type: "SET_AUTH",
            payload: { user, token, isAuthenticated: true },
          })

          // Connect WebSocket
          websocketService.connect(token)
          setupWebSocketHandlers()

          // Load initial data
          await loadUserData()
        } catch (error) {
          localStorage.removeItem("authToken")
          dispatch({
            type: "SET_AUTH",
            payload: { user: null, token: null, isAuthenticated: false },
          })
        }
      } else {
        dispatch({ type: "SET_LOADING", payload: false })
      }
    }

    initializeApp()
  }, [])

  // WebSocket event handlers
  const setupWebSocketHandlers = () => {
    websocketService.on("new_message", (message) => {
      const conversationId = message.group_id || message.sender_id
      dispatch({
        type: "ADD_MESSAGE",
        payload: { conversationId, message },
      })
    })

    websocketService.on("peer_online", (data) => {
      dispatch({
        type: "PEER_STATUS_UPDATE",
        payload: { peerId: data.peer_id, status: "online" },
      })
    })

    websocketService.on("peer_offline", (data) => {
      dispatch({
        type: "PEER_STATUS_UPDATE",
        payload: { peerId: data.peer_id, status: "offline" },
      })
    })

    websocketService.on("connection_request", (data) => {
      addNotification({
        type: "info",
        title: "New Connection Request",
        message: `${data.sender_username} wants to connect with you`,
        read: false,
      })
    })

    websocketService.on("file_shared", (data) => {
      addNotification({
        type: "info",
        title: "File Shared",
        message: `${data.sender_username} shared ${data.filename} with you`,
        read: false,
      })
    })
  }

  // Actions
  const login = async (username: string, password: string) => {
    try {
      const response = await apiService.login(username, password)
      const { access_token, user } = response

      localStorage.setItem("authToken", access_token)
      dispatch({
        type: "SET_AUTH",
        payload: { user, token: access_token, isAuthenticated: true },
      })

      // Connect WebSocket
      websocketService.connect(access_token)
      setupWebSocketHandlers()

      await loadUserData()
    } catch (error) {
      throw error
    }
  }

  const register = async (username: string, email: string, password: string) => {
    try {
      const response = await apiService.register(username, email, password)
      const { access_token, user } = response

      localStorage.setItem("authToken", access_token)
      dispatch({
        type: "SET_AUTH",
        payload: { user, token: access_token, isAuthenticated: true },
      })

      // Connect WebSocket
      websocketService.connect(access_token)
      setupWebSocketHandlers()

      await loadUserData()
    } catch (error) {
      throw error
    }
  }

  const logout = () => {
    localStorage.removeItem("authToken")
    websocketService.disconnect()
    dispatch({
      type: "SET_AUTH",
      payload: { user: null, token: null, isAuthenticated: false },
    })
  }

  const loadUserData = async () => {
    try {
      // Load conversations
      const conversations = await apiService.getConversations()
      dispatch({ type: "SET_CONVERSATIONS", payload: conversations.conversations || [] })

      // Load connection requests
      const requests = await apiService.getPendingRequests()
      dispatch({ type: "SET_CONNECTION_REQUESTS", payload: requests.pending_requests || [] })

      // Load files
      const myFiles = await apiService.getMyFiles()
      dispatch({ type: "SET_MY_FILES", payload: myFiles })

      const sharedFiles = await apiService.getSharedFiles()
      dispatch({ type: "SET_SHARED_FILES", payload: sharedFiles })

      // Load blockchain events
      const events = await apiService.getRecentEvents()
      dispatch({ type: "SET_BLOCKCHAIN_EVENTS", payload: events })

      // Load network stats
      const stats = await apiService.getNetworkStats()
      dispatch({ type: "SET_NETWORK_STATS", payload: stats })
    } catch (error) {
      console.error("Failed to load user data:", error)
    }
  }

  const sendMessage = async (conversationId: string, content: string, type: "text" | "file" = "text") => {
    try {
      // Determine if it's a group or direct message
      const isGroup = conversationId.startsWith("group_")
      const response = await apiService.sendMessage(
        isGroup ? undefined : conversationId,
        isGroup ? conversationId.replace("group_", "") : undefined,
        content,
        type,
      )

      // Message will be added via WebSocket event
    } catch (error) {
      console.error("Failed to send message:", error)
      throw error
    }
  }

  const addNotification = (notification: Omit<Notification, "id" | "timestamp">) => {
    const newNotification: Notification = {
      ...notification,
      id: Date.now().toString(),
      timestamp: new Date().toISOString(),
    }
    dispatch({ type: "ADD_NOTIFICATION", payload: newNotification })

    // Auto-remove after 5 seconds
    setTimeout(() => {
      dispatch({ type: "REMOVE_NOTIFICATION", payload: newNotification.id })
    }, 5000)
  }

  const actions = {
    login,
    register,
    logout,
    loadUserData,
    sendMessage,
    addNotification,
  }

  return <AppContext.Provider value={{ state, dispatch, actions }}>{children}</AppContext.Provider>
}

// Hook to use the context
export function useApp() {
  const context = useContext(AppContext)
  if (!context) {
    throw new Error("useApp must be used within an AppProvider")
  }
  return context
}
