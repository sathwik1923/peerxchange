"use client"

import { useState, useEffect, useRef } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { Button } from "@/components/ui/button"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Phone, Video, Info, MoreVertical, ArrowLeft } from "lucide-react"
import { useApp } from "../../context/AppContext"
import { MessageList } from "./MessageList"
import { MessageInput } from "./MessageInput"
import { TypingIndicator } from "./TypingIndicator"

export function ChatWindow() {
  const { state, dispatch, actions } = useApp()
  const [showInfo, setShowInfo] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const activeConversation = state.messaging.conversations.find((conv) => conv.id === state.messaging.activeChat)

  const messages = state.messaging.messages[state.messaging.activeChat || ""] || []

  useEffect(() => {
    // Scroll to bottom when new messages arrive
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  const handleBackToList = () => {
    dispatch({ type: "SET_ACTIVE_CHAT", payload: null })
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case "online":
        return "bg-green-500"
      case "busy":
        return "bg-yellow-500"
      case "offline":
        return "bg-gray-400"
      default:
        return "bg-gray-400"
    }
  }

  if (!activeConversation) {
    return null
  }

  const isGroup = activeConversation.type === "group"
  const peer = isGroup ? null : state.connections.peers.find((p) => p.peer_id === activeConversation.peer_id)

  return (
    <div className="flex-1 flex flex-col h-full">
      {/* Chat Header */}
      <motion.div
        initial={{ y: -50 }}
        animate={{ y: 0 }}
        className="bg-white dark:bg-slate-800 border-b border-slate-200 dark:border-slate-700 p-4 mt-12"
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            {/* Mobile Back Button */}
            <Button variant="ghost" size="sm" onClick={handleBackToList} className="md:hidden">
              <ArrowLeft className="w-5 h-5" />
            </Button>

            <div className="relative">
              <Avatar className="w-10 h-10">
                <AvatarImage src={activeConversation.avatar || "/placeholder.svg"} />
                <AvatarFallback>
                  {activeConversation.name
                    .split(" ")
                    .map((n) => n[0])
                    .join("")}
                </AvatarFallback>
              </Avatar>
              {!isGroup && peer && (
                <div
                  className={`absolute -bottom-1 -right-1 w-3 h-3 rounded-full border-2 border-white dark:border-slate-800 ${getStatusColor(
                    peer.status,
                  )}`}
                />
              )}
            </div>

            <div>
              <h2 className="font-semibold text-slate-900 dark:text-white">{activeConversation.name}</h2>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                {isGroup
                  ? `${state.connections.groups.find((g) => g.id === activeConversation.group_id)?.group_size || 0} members`
                  : peer?.status === "online"
                    ? "Online"
                    : `Last seen ${peer?.last_seen || "unknown"}`}
              </p>
            </div>
          </div>

          <div className="flex items-center space-x-2">
            {!isGroup && (
              <>
                <Button variant="ghost" size="sm">
                  <Phone className="w-5 h-5" />
                </Button>
                <Button variant="ghost" size="sm">
                  <Video className="w-5 h-5" />
                </Button>
              </>
            )}
            <Button variant="ghost" size="sm" onClick={() => setShowInfo(!showInfo)}>
              <Info className="w-5 h-5" />
            </Button>
            <Button variant="ghost" size="sm">
              <MoreVertical className="w-5 h-5" />
            </Button>
          </div>
        </div>
      </motion.div>

      {/* Messages Area */}
      <div className="flex-1 flex">
        <div className="flex-1 flex flex-col">
          <div className="flex-1 overflow-y-auto">
            <MessageList messages={messages} currentUserId={state.auth.user?.peer_id || ""} />
            <TypingIndicator conversationId={state.messaging.activeChat || ""} />
            <div ref={messagesEndRef} />
          </div>

          {/* Message Input */}
          <MessageInput
            onSendMessage={(content, type) => actions.sendMessage(state.messaging.activeChat || "", content, type)}
            conversationId={state.messaging.activeChat || ""}
          />
        </div>

        {/* Chat Info Sidebar */}
        <AnimatePresence>
          {showInfo && (
            <motion.div
              initial={{ x: 300, opacity: 0 }}
              animate={{ x: 0, opacity: 1 }}
              exit={{ x: 300, opacity: 0 }}
              className="w-80 bg-white dark:bg-slate-800 border-l border-slate-200 dark:border-slate-700 p-4 space-y-6"
            >
              {/* Contact/Group Profile */}
              <div className="text-center">
                <Avatar className="w-20 h-20 mx-auto mb-4">
                  <AvatarImage src={activeConversation.avatar || "/placeholder.svg"} />
                  <AvatarFallback className="text-lg">
                    {activeConversation.name
                      .split(" ")
                      .map((n) => n[0])
                      .join("")}
                  </AvatarFallback>
                </Avatar>
                <h3 className="text-lg font-semibold text-slate-900 dark:text-white">{activeConversation.name}</h3>
                {!isGroup && peer && (
                  <>
                    <p className="text-sm text-slate-600 dark:text-slate-400 mb-2">@{peer.username}</p>
                    <Badge className={`${getStatusColor(peer.status)} text-white`}>{peer.status}</Badge>
                  </>
                )}
              </div>

              {/* Additional info sections would go here */}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  )
}
