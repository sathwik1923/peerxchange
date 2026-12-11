// Core type definitions for the application
export interface User {
  id: number
  username: string
  email: string
  peer_id: string
  status: "online" | "offline" | "busy"
  created_at: string
  last_seen?: string
}

export interface AuthState {
  user: User | null
  token: string | null
  isAuthenticated: boolean
  isLoading: boolean
}

export interface Peer {
  id: number
  username: string
  peer_id: string
  status: "online" | "offline" | "busy"
  last_seen: string
  avatar?: string
}

export interface ConnectionRequest {
  id: string
  sender_id: string
  receiver_id: string
  sender_username: string
  receiver_username: string
  message: string
  status: "pending" | "accepted" | "rejected"
  created_at: string
}

export interface Group {
  id: string
  group_id: string
  name: string
  description: string
  leader_id: string
  leader_username: string
  group_size: number
  created_at: string
  members?: GroupMember[]
}

export interface GroupMember {
  peer_id: string
  username: string
  status: "online" | "offline" | "busy"
  joined_at: string
  role: "leader" | "member"
}

export interface Message {
  id: string
  sender_id: string
  receiver_id?: string
  group_id?: string
  content: string
  message_type: "text" | "file"
  file_id?: string
  timestamp: string
  status: "sent" | "delivered" | "read"
  sender_username: string
}

export interface Conversation {
  id: string
  peer_id?: string
  group_id?: string
  name: string
  last_message: string
  last_message_time: string
  unread_count: number
  type: "direct" | "group"
  avatar?: string
}

export interface FileItem {
  id: string
  file_id: string
  filename: string
  file_size: number
  mime_type: string
  is_public: boolean
  uploaded_at: string
  shared_with: string[]
  ipfs_hash: string
  category: string
}

export interface BlockchainEvent {
  id: number
  peer_id: string
  action: string
  details: Record<string, any>
  timestamp: string
  block_hash: string
  prev_hash: string
}

export interface NetworkStats {
  total_users: number
  online_users: number
  total_messages: number
  total_files: number
  blockchain_height: number
  network_health: "excellent" | "good" | "poor"
}

export interface AppState {
  auth: AuthState
  connections: {
    peers: Peer[]
    groups: Group[]
    connectionRequests: ConnectionRequest[]
    onlineUsers: string[]
  }
  messaging: {
    conversations: Conversation[]
    activeChat: string | null
    messages: Record<string, Message[]>
    unreadCounts: Record<string, number>
  }
  files: {
    myFiles: FileItem[]
    sharedFiles: FileItem[]
    uploadProgress: Record<string, number>
  }
  blockchain: {
    recentEvents: BlockchainEvent[]
    networkStats: NetworkStats
  }
  ui: {
    sidebarOpen: boolean
    theme: "light" | "dark"
    notifications: Notification[]
  }
}

export interface Notification {
  id: string
  type: "info" | "success" | "warning" | "error"
  title: string
  message: string
  timestamp: string
  read: boolean
}
