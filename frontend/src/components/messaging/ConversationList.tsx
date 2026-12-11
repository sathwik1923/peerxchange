"use client"
import { motion } from "framer-motion"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { useApp } from "../../context/AppContext"

interface ConversationListProps {
  searchQuery: string
}

export function ConversationList({ searchQuery }: ConversationListProps) {
  const { state, dispatch } = useApp()

  const filteredConversations = state.messaging.conversations.filter((conversation) =>
    conversation.name.toLowerCase().includes(searchQuery.toLowerCase()),
  )

  const handleSelectConversation = (conversationId: string) => {
    dispatch({ type: "SET_ACTIVE_CHAT", payload: conversationId })
  }

  const formatTime = (timestamp: string) => {
    const date = new Date(timestamp)
    const now = new Date()
    const diffInHours = (now.getTime() - date.getTime()) / (1000 * 60 * 60)

    if (diffInHours < 24) {
      return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
    } else {
      return date.toLocaleDateString([], { month: "short", day: "numeric" })
    }
  }

  return (
    <div className="p-4 space-y-2 h-full overflow-y-auto">
      {filteredConversations.length === 0 ? (
        <div className="text-center py-8">
          <p className="text-slate-500 dark:text-slate-400">
            {searchQuery ? "No conversations found" : "No conversations yet"}
          </p>
        </div>
      ) : (
        filteredConversations.map((conversation, index) => (
          <motion.div
            key={conversation.id}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.05 }}
            onClick={() => handleSelectConversation(conversation.id)}
            className={`p-3 rounded-lg cursor-pointer transition-all duration-200 ${
              state.messaging.activeChat === conversation.id
                ? "bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800"
                : "hover:bg-slate-50 dark:hover:bg-slate-700"
            }`}
          >
            <div className="flex items-center space-x-3">
              <div className="relative">
                <Avatar className="w-12 h-12">
                  <AvatarImage src={conversation.avatar || "/placeholder.svg"} />
                  <AvatarFallback>
                    {conversation.name
                      .split(" ")
                      .map((n) => n[0])
                      .join("")}
                  </AvatarFallback>
                </Avatar>
                {conversation.type === "direct" && (
                  <div className="absolute -bottom-1 -right-1 w-4 h-4 bg-green-500 rounded-full border-2 border-white dark:border-slate-800" />
                )}
              </div>

              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between mb-1">
                  <h3 className="font-semibold text-slate-900 dark:text-white truncate">{conversation.name}</h3>
                  <div className="flex items-center space-x-2">
                    <span className="text-xs text-slate-500">{formatTime(conversation.last_message_time)}</span>
                    {conversation.unread_count > 0 && (
                      <Badge variant="destructive" className="w-5 h-5 p-0 text-xs flex items-center justify-center">
                        {conversation.unread_count > 99 ? "99+" : conversation.unread_count}
                      </Badge>
                    )}
                  </div>
                </div>
                <p className="text-sm text-slate-600 dark:text-slate-400 truncate">{conversation.last_message}</p>
              </div>
            </div>
          </motion.div>
        ))
      )}
    </div>
  )
}
