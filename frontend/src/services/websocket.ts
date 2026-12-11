import { io, type Socket } from "socket.io-client"
import type { Message } from "../types"

export interface WebSocketEvents {
  new_message: (data: Message) => void
  peer_online: (data: { peer_id: string; username: string; status: "online" }) => void
  peer_offline: (data: { peer_id: string; username: string; status: "offline" }) => void
  connection_request: (data: { request_id: string; sender_username: string; message: string }) => void
  group_update: (data: { group_id: string; action: string; details: any }) => void
  file_shared: (data: { file_id: string; filename: string; sender_username: string }) => void
  typing_start: (data: { peer_id: string; conversation_id: string }) => void
  typing_stop: (data: { peer_id: string; conversation_id: string }) => void
}

class WebSocketService {
  private socket: Socket | null = null
  private eventHandlers: Partial<WebSocketEvents> = {}

  connect(token: string) {
    if (this.socket?.connected) {
      return
    }

    this.socket = io(process.env.REACT_APP_WS_URL || "http://localhost:8000", {
      auth: { token },
      transports: ["websocket"],
    })

    this.setupEventListeners()
  }

  disconnect() {
    if (this.socket) {
      this.socket.disconnect()
      this.socket = null
    }
  }

  private setupEventListeners() {
    if (!this.socket) return

    this.socket.on("connect", () => {
      console.log("WebSocket connected")
    })

    this.socket.on("disconnect", () => {
      console.log("WebSocket disconnected")
    })

    this.socket.on("connect_error", (error) => {
      console.error("WebSocket connection error:", error)
    })

    // Set up event handlers
    Object.keys(this.eventHandlers).forEach((event) => {
      const handler = this.eventHandlers[event as keyof WebSocketEvents]
      if (handler && this.socket) {
        this.socket.on(event, handler)
      }
    })
  }

  on<K extends keyof WebSocketEvents>(event: K, handler: WebSocketEvents[K]) {
    this.eventHandlers[event] = handler
    if (this.socket) {
      this.socket.on(event, handler)
    }
  }

  off<K extends keyof WebSocketEvents>(event: K) {
    delete this.eventHandlers[event]
    if (this.socket) {
      this.socket.off(event)
    }
  }

  emit(event: string, data?: any) {
    if (this.socket?.connected) {
      this.socket.emit(event, data)
    }
  }

  // Typing indicators
  startTyping(conversationId: string) {
    this.emit("typing_start", { conversation_id: conversationId })
  }

  stopTyping(conversationId: string) {
    this.emit("typing_stop", { conversation_id: conversationId })
  }

  // Join/leave rooms
  joinRoom(roomId: string) {
    this.emit("join_room", { room_id: roomId })
  }

  leaveRoom(roomId: string) {
    this.emit("leave_room", { room_id: roomId })
  }

  get isConnected() {
    return this.socket?.connected || false
  }
}

export const websocketService = new WebSocketService()
