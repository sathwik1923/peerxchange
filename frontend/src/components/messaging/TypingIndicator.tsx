"use client"

import { useState, useEffect } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { websocketService } from "../../services/websocket"

interface TypingIndicatorProps {
  conversationId: string
}

export function TypingIndicator({ conversationId }: TypingIndicatorProps) {
  const [typingUsers, setTypingUsers] = useState<string[]>([])

  useEffect(() => {
    const handleTypingStart = (data: { peer_id: string; conversation_id: string }) => {
      if (data.conversation_id === conversationId) {
        setTypingUsers((prev) => [...prev.filter((id) => id !== data.peer_id), data.peer_id])
      }
    }

    const handleTypingStop = (data: { peer_id: string; conversation_id: string }) => {
      if (data.conversation_id === conversationId) {
        setTypingUsers((prev) => prev.filter((id) => id !== data.peer_id))
      }
    }

    websocketService.on("typing_start", handleTypingStart)
    websocketService.on("typing_stop", handleTypingStop)

    return () => {
      websocketService.off("typing_start")
      websocketService.off("typing_stop")
    }
  }, [conversationId])

  if (typingUsers.length === 0) {
    return null
  }

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -20 }}
        className="px-4 pb-2"
      >
        <div className="flex items-center space-x-2">
          <Avatar className="w-6 h-6">
            <AvatarImage src="/placeholder.svg" />
            <AvatarFallback className="text-xs">{typingUsers[0]?.charAt(0).toUpperCase()}</AvatarFallback>
          </Avatar>
          <div className="bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 rounded-2xl px-4 py-2">
            <div className="flex space-x-1">
              <motion.div
                animate={{ scale: [1, 1.2, 1] }}
                transition={{ duration: 1, repeat: Number.POSITIVE_INFINITY, delay: 0 }}
                className="w-2 h-2 bg-slate-400 rounded-full"
              />
              <motion.div
                animate={{ scale: [1, 1.2, 1] }}
                transition={{ duration: 1, repeat: Number.POSITIVE_INFINITY, delay: 0.2 }}
                className="w-2 h-2 bg-slate-400 rounded-full"
              />
              <motion.div
                animate={{ scale: [1, 1.2, 1] }}
                transition={{ duration: 1, repeat: Number.POSITIVE_INFINITY, delay: 0.4 }}
                className="w-2 h-2 bg-slate-400 rounded-full"
              />
            </div>
          </div>
        </div>
        <p className="text-xs text-slate-500 ml-8 mt-1">
          {typingUsers.length === 1 ? `${typingUsers[0]} is typing...` : `${typingUsers.length} people are typing...`}
        </p>
      </motion.div>
    </AnimatePresence>
  )
}
